"""Point-in-time release evaluation. Findings are ordered and contain only public, fixed text."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

from . import gate, policy, release, review, store, trust


# Only codes in this vocabulary can cross the CLI boundary, never exception text.
ACTIONS = {
    "invalid_arguments": "Supply one --base, --target and --policy. See aibb check --help.",
    "policy_unavailable": "Provide a readable regular policy file.",
    "policy_invalid": "Use the complete version 1 policy with every mandatory rule enabled.",
    "unsupported_policy_version": "Select a supported version 1 policy.",
    "invalid_worktree": "Select the root of a trusted Git worktree.",
    "git_environment_override": "Run from the intended checkout without Git directory or index overrides.",
    "head_unavailable": "Select a checkout with a resolvable HEAD commit.",
    "full_commit_id_required": "Use a full base ID and a full target ID or explicit HEAD.",
    "invalid_commit": "Select two existing commit objects.",
    "identical_revisions": "Select distinct base and target commits.",
    "target_not_head": "Check out the intended target and check that exact pair again.",
    "head_changed": "HEAD moved during inspection. Reselect the candidate and retry.",
    "index_changed": "The index changed during inspection. Retry after Git finishes.",
    "index_unavailable": "Use a checkout with a regular, readable Git index.",
    "index_locked": "Wait for the active index operation to finish.",
    "operation_in_progress": "Finish the pending Git operation before checking this candidate.",
    "unmerged_index": "Resolve the index conflicts first.",
    "unsupported_index_flags": "Inspect assume-unchanged and skip-worktree entries in a full checkout.",
    "unsupported_sparse_checkout": "Use a full checkout.",
    "unsupported_submodule": "Use a supported checkout without submodules.",
    "unsupported_git_status": "Inspect the checkout for unsupported Git status entries.",
    "invalid_git_output": "Check the installed Git version and repository integrity.",
    "invalid_git_directory": "Select a worktree with a resolvable Git directory.",
    "git_inspection_failed": "Check repository integrity and access, then retry.",
    "staged_changes": "Review staged changes and commit or set them aside.",
    "unstaged_changes": "Review modified files and commit or set the changes aside.",
    "untracked_files": "Review non-ignored untracked files before checking again.",
    "store_missing": "Select an existing recorder state directory with --state-dir before check.",
    "store_unsafe": "Select a private owner-only state directory and regular database.",
    "store_unsupported": "Use a supported version 7 recorder store in rollback-journal mode.",
    "store_invalid": "Inspect the recorder database and its evidence links before retrying.",
    "store_unavailable": "Check access to the existing recorder database and retry.",
    "interactive_run_missing": "Link an approved interactive import to this exact change.",
    "review_missing": "Record a human decision linked to this exact change.",
    "review_unrelated": "Reviews exist only for other changes. Request this pair's review.",
    "review_inapplicable": "Record a new decision with valid links to this exact pair.",
    "review_rejected": "Resolve the rejection with the reviewer.",
    "review_changes_requested": "Address the requested changes and request another review.",
    "approval_superseded": "An earlier approval was replaced. Use the latest decision.",
    "review_partial": "Request review covering all runs linked to this pair.",
    "review_citation_missing": "Ask the reviewer to check the missing or unrelated citation.",
    "review_citation_superseded": "Reassess outdated citations against the applicable check definitions.",
    "reference_missing": "Review the policy and verification inputs, then use enroll-policy separately.",
    "reference_exists": "Review and archive the existing private reference before explicit re-enrollment.",
    "reference_unsafe": "Check ownership, permissions, links and location of the private trust directory and file.",
    "reference_mismatch": "Compare the approved policy, repository, database and verification definition.",
    "reference_changed": "Inspect the changed private reference and retry with a stable enrollment.",
    "policy_mismatch": "Compare the canonical policy digest with the reviewed SHA-256.",
    "policy_changed": "Review the changed policy and repeat the complete check.",
    "evidence_changed": "Reassess the current evidence and latest decision, then repeat the check.",
    "verifier_untrusted": "Compare the reviewed driver, worker, demo and test inputs with the selected commit.",
    "verification_timeout": "Investigate the timeout and rerun the complete verification.",
    "verification_unavailable": "Check the local verification environment and retry.",
    "privacy_failed": "Resolve the required privacy test failure and verify the resulting candidate.",
    "pack_generation_failed": "Investigate synthetic release pack generation and retry.",
    "pack_verification_failed": "Investigate the clean pack manifest verification failure.",
    "tamper_rejection_failed": "Investigate why the modified pack did not produce the expected rejection.",
    "regression_failed": "Investigate the repository regression failure and verify the resulting candidate.",
    "verification_incomplete": "Repeat verification with the approved policy and unchanged candidate.",
    "interrupted": "The check was interrupted. Retry the complete check.",
}
EXIT = {"passed": 0, "blocked": 1, "incomplete": 2, "interrupted": 130}


@dataclass
class Report:
    candidate: gate.Candidate | None = None
    checkout: gate.Checkout | None = None
    policy_sha256: str | None = None
    policy_identity: str = "unconfirmed"
    evidence: dict | None = None
    repository_regression: str = "not_run"
    verification: dict | None = None
    final_consistency: str = "not_run"
    findings: list = field(default_factory=list)

    def add(self, code, severity="blocked"):
        self.findings.append(dict(code=code, severity=severity, action=ACTIONS[code]))

    def result(self):
        # A skipped verifier cannot turn an otherwise empty report into success.
        status = max((f["severity"] for f in self.findings), key=EXIT.get, default="passed")
        if status == "passed" and (self.repository_regression != "passed" or self.policy_identity != "approved"
                                   or self.final_consistency != "passed"
                                   or not all((self.candidate, self.checkout, self.policy_sha256,
                                               self.evidence, self.verification))):
            self.add("verification_incomplete", "incomplete")
            status = "incomplete"
        result = dict(schema_version=1, status=status, exit_code=EXIT[status], **asdict(self))
        if status == "passed":
            result["scope"] = "Configured requirements satisfied at check time. Release remains a human decision."
        return result


def _evidence(db, repo, candidate, requirements):
    pair = candidate.base_commit, candidate.target_commit
    runs = db.execute("""
        SELECT r.id, r.source, t.run_id AS imported, s.alias AS session
        FROM revision_associations a JOIN runs r ON r.id = a.run_id
        LEFT JOIN imported_turns t ON t.run_id = r.id
        LEFT JOIN imported_sessions s ON s.alias = t.session_alias
        WHERE a.base_commit = ? AND a.target_commit = ? ORDER BY r.id
    """, pair).fetchall()
    selected = {r["id"] for r in runs}
    interactive = 0
    for run in runs:
        imported = run["source"] == "imported_interactive"
        if (run["source"] not in ("synthetic", "imported_interactive")
                or imported != (run["imported"] is not None) or imported != (run["session"] is not None)):
            raise ValueError("store_invalid")
        interactive += imported

    history = review.history_for_pair(db, *pair)
    if any(r["source"] != "developer_confirmed" or r["decision"] not in review.DECISIONS for r in history):
        raise ValueError("store_invalid")
    integrity, behavior, reviews = release.classify(db, repo, pair, selected, history)
    if behavior["status"] not in ("missing", "passed", "failed", "incomplete", "unverified", "stale"):
        raise ValueError("store_invalid")
    codes = []
    required = "linked_interactive_run" in requirements
    if required and not interactive:
        codes.append("interactive_run_missing")

    decision = reviews["status"]
    if not history:
        other = db.execute("SELECT 1 FROM reviews LIMIT 1").fetchone()
        codes.append("review_unrelated" if other else "review_missing")
    elif not history[-1]["run_ids"] or not set(history[-1]["run_ids"]) <= selected:
        # Never fall back to an older approval behind a malformed latest link.
        decision = "inapplicable"
        codes.append("review_inapplicable")
    elif decision != "approved":
        codes.append("review_" + decision)
        if any(r["decision"] == "approved" for r in reviews["history"][:-1]):
            codes.append("approval_superseded")
    else:
        latest = reviews["history"][-1]
        if set(latest["run_ids"]) != selected:
            codes.append("review_partial")
        if reviews["missing_attempt_ids"]:
            codes.append("review_citation_missing")
        if reviews["superseded_attempt_ids"]:
            codes.append("review_citation_superseded")

    # Keep identities private and compare them even if the visible counts and decisions agree.
    identity = (tuple(map(tuple, runs)), history, integrity, behavior)
    return dict(linked_runs=len(selected), interactive_runs=interactive,
                interactive_required=required, human_review=decision,
                file_integrity=integrity["status"], synthetic_behavior=behavior["status"]), codes, identity


def _validate(raw, target, inputs, started):
    """Accept only a coherent terminal report from this invocation of the fixed driver."""
    if (set(raw) != {"started_utc", "revision", "verifier_sha256", "python", "timed_out",
                     "tests", "checks", "manifest_sha256", "cleanup", "outcome"}
            or raw["revision"] != target or raw["verifier_sha256"] != inputs.verifier_sha256
            or raw["python"] != sys.version.split()[0] or raw["timed_out"] is not False
            or raw["cleanup"] != "passed" or raw["outcome"] not in ("passed", "failed")
            or not started <= datetime.fromisoformat(raw["started_utc"]) <= datetime.now(timezone.utc)):
        raise ValueError
    tests = raw["tests"]
    if (set(tests) != {"counts", "definition_sha256", "exit_code"}
            or tests["definition_sha256"] != inputs.definition_sha256
            or type(tests["exit_code"]) is not int):
        raise ValueError
    counts = tests["counts"]
    if (set(counts) != set(trust.verify_release.COUNTS)
            or any(type(n) is not int or n < 0 for n in counts.values())):
        raise ValueError
    failures = counts["failures"] + counts["errors"] + counts["unexpected_successes"]
    privacy = counts["privacy_failed"]
    if (not counts["discovered"] == counts["run"] == counts["passed"] + failures
            or counts["skipped"] or counts["expected_failures"]
            or tests["exit_code"] != int(bool(failures))
            or counts["privacy_required"] != 4 or counts["privacy_passed"] + privacy != 4
            or counts["privacy_passed"] > counts["passed"] or privacy > failures):
        raise ValueError

    checks = raw["checks"]
    expected = dict.fromkeys(trust.verify_release.CHECKS, "passed")
    reason = None
    if failures:
        expected.update(regression="failed", privacy="failed" if privacy else "passed",
                        generate="not_run", verify="not_run", tamper="not_run")
        reason = "privacy_failed" if privacy else "regression_failed"
    elif raw["outcome"] == "failed":
        for step, code in (("generate", "pack_generation_failed"), ("verify", "pack_verification_failed"),
                           ("tamper", "tamper_rejection_failed")):
            if reason:
                expected[step] = "not_run"
            elif checks[step] == "failed":
                expected[step] = "failed"
                reason = code
    if checks != expected or (raw["outcome"] == "failed") != bool(reason):
        raise ValueError
    manifest = raw["manifest_sha256"]
    if expected["verify"] == "passed":
        if not re.fullmatch("[0-9a-f]{64}", manifest):
            raise ValueError
    elif manifest is not None:
        raise ValueError
    return reason


def _verify(report, repo, inputs):
    target = report.candidate.target_commit
    started = datetime.now(timezone.utc)
    report.repository_regression = "incomplete"
    try:
        # The driver fetches from inside its temporary checkout, including for --repo .
        raw = trust.verify_release.verify(Path(repo).resolve(strict=True), target,
                                          expected_definition=inputs.definition_sha256)
        if isinstance(raw, dict) and raw.get("outcome") == "interrupted":
            raise KeyboardInterrupt
        if isinstance(raw, dict) and raw.get("timed_out") is True:
            raise subprocess.TimeoutExpired("verification", 0)
        reason = _validate(raw, target, inputs, started)
    except subprocess.TimeoutExpired:
        report.add("verification_timeout", "incomplete")
    except (ValueError, TypeError, LookupError, AttributeError, OverflowError):
        report.add("verification_incomplete", "incomplete")
    except (OSError, RuntimeError, subprocess.SubprocessError):
        report.add("verification_unavailable", "incomplete")
    else:
        # Copy only validated, bounded fields. No child output or arbitrary report data.
        report.repository_regression = raw["checks"]["regression"]
        report.verification = dict(verifier_sha256=inputs.verifier_sha256,
                                   definition_sha256=inputs.definition_sha256,
                                   tests_run=raw["tests"]["counts"]["run"],
                                   privacy_passed=raw["tests"]["counts"]["privacy_passed"],
                                   checks=raw["checks"], cleanup="passed",
                                   manifest_sha256=raw["manifest_sha256"])
        if reason:
            report.add(reason)


@dataclass(frozen=True)
class Snapshot:
    policy_file: tuple
    index: tuple
    database: tuple
    evidence: tuple
    inputs: trust.Inputs
    reference: tuple


def _preflight(report, repo, state_dir, base, target, policy_path):
    try:
        rules = policy.load_policy(policy_path)
        policy_file = trust.stamp(policy_path)
        report.policy_sha256 = rules.fingerprint
    except ValueError as exc:
        code = str(exc)
        report.add(code if code in ("policy_unavailable", "unsupported_policy_version")
                   else "policy_invalid", "incomplete")
        return

    try:
        report.candidate = gate.select_candidate(repo, base, target)
        index = gate.index_stamp(repo)
        report.checkout = gate.inspect_checkout(repo)
    except ValueError as exc:
        code = str(exc)
        if code == "target_not_head":
            report.add(code)
        else:
            report.add(code if code in ACTIONS else "git_inspection_failed", "incomplete")
        return
    if report.checkout.head != report.candidate.target_commit:
        report.add("head_changed", "incomplete")
        return
    for count, code in ((report.checkout.staged, "staged_changes"),
                        (report.checkout.unstaged, "unstaged_changes"),
                        (report.checkout.untracked, "untracked_files")):
        if count:
            report.add(code)

    try:
        with store.read_store(state_dir) as db:
            database = trust.stamp(Path(state_dir) / "evidence.sqlite3")
            report.evidence, codes, identity = _evidence(db, repo, report.candidate, rules.requirements)
        for code in codes:
            report.add(code)
    except ValueError as exc:
        code = str(exc)
        report.add(code if code.startswith("store_") and code in ACTIONS else "store_invalid", "incomplete")
    except (OSError, sqlite3.Error):
        report.add("store_unavailable", "incomplete")

    if report.findings:
        return
    try:
        inputs, reference = trust.confirm(repo, state_dir, rules.fingerprint, report.candidate.target_commit)
    except ValueError as exc:
        report.add(str(exc) if str(exc) in ACTIONS else "reference_unsafe", "incomplete")
        return
    report.policy_identity = "approved"
    return Snapshot(policy_file, index, database, identity, inputs, reference)


def _final(report, before, repo, state_dir, policy_path):
    # Resolve the original full IDs again. Never follow a moving HEAD to a new pair.
    current = Report()
    pair = report.candidate
    after = _preflight(current, repo, state_dir, pair.base_commit, pair.target_commit, policy_path)
    report.final_consistency = "incomplete"
    report.policy_identity = current.policy_identity
    report.checkout = current.checkout
    report.evidence = current.evidence
    for item in current.findings:
        if item["code"] == "target_not_head":
            report.add("head_changed", "incomplete")
        else:
            report.findings.append(item)
    if current.policy_sha256 != report.policy_sha256 or (after and before.policy_file != after.policy_file):
        report.add("policy_changed", "incomplete")
    if not after:
        return
    if before.reference != after.reference:
        report.add("reference_changed", "incomplete")
    if before.inputs != after.inputs:
        report.add("verifier_untrusted", "incomplete")
    if before.database != after.database or before.evidence != after.evidence:
        report.add("evidence_changed", "incomplete")
    if before.index != after.index:
        report.add("index_changed", "incomplete")
    if before == after and pair == current.candidate:
        report.final_consistency = "passed"


def evaluate(repo, state_dir, base, target, policy_path):
    report = Report()
    try:
        before = _preflight(report, repo, state_dir, base, target, policy_path)
        if before:
            _verify(report, repo, before.inputs)
            _final(report, before, repo, state_dir, policy_path)
    except KeyboardInterrupt:
        if report.repository_regression == "incomplete":
            report.repository_regression = "interrupted"
        report.add("interrupted", "interrupted")
    except (OSError, RuntimeError, ValueError, sqlite3.Error):
        report.add("verification_incomplete", "incomplete")
    return report.result()


def render(result):
    label = "PASS" if result["status"] == "passed" else result["status"].upper()
    lines = [f"AI Black Box · Release check · {label}"]
    if result["candidate"]:
        pair = result["candidate"]
        lines.append(f"Candidate  {pair['base_commit']} → {pair['target_commit']}")
    if result["checkout"]:
        counts = result["checkout"]
        lines.append("Checkout  {staged} staged · {unstaged} unstaged · {untracked} untracked".format(**counts))
    if result["evidence"]:
        data = result["evidence"]
        requirement = "required" if data["interactive_required"] else "optional"
        lines.append("Human review  {human_review} · Interactive runs  {interactive_runs}/{linked_runs}"
                     .format(**data) + f" ({requirement})")
        lines.append("File integrity  {file_integrity} · Synthetic behavior  {synthetic_behavior}".format(**data))
    lines.append("Repository regression  " + result["repository_regression"])
    if result["verification"]:
        data = result["verification"]
        lines.append("Tests run  {tests_run} · Privacy passed  {privacy_passed} · Cleanup  {cleanup}".format(**data))
        lines.append("Pack  generate={generate} verify={verify} tamper={tamper}".format(**data["checks"]))
        lines.append("Definition  " + data["definition_sha256"])
    lines.append("Final consistency  " + result["final_consistency"])
    if result["policy_sha256"]:
        lines.append("Policy approval  " + result["policy_identity"])
    for item in result["findings"]:
        lines.append(f"[{item['code']}] {item['action']}")
    if result["status"] == "passed":
        lines.append(result["scope"])
    return "\n".join(lines)
