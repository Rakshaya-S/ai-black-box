"""Release preflight. Findings are ordered and contain only public, fixed text."""

from dataclasses import asdict, dataclass, field
import sqlite3

from . import gate, policy, release, review, store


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
    "regression_pending": "Fresh repository verification is not integrated yet. Preflight alone cannot pass.",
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
    findings: list = field(default_factory=list)

    def add(self, code, severity="blocked"):
        self.findings.append(dict(code=code, severity=severity, action=ACTIONS[code]))

    def result(self):
        # A skipped verifier cannot turn an otherwise empty report into success.
        status = max((f["severity"] for f in self.findings), key=EXIT.get, default="passed")
        if status == "passed" and (self.repository_regression != "passed" or self.policy_identity != "approved"
                                   or not all((self.candidate, self.checkout, self.policy_sha256, self.evidence))):
            self.add("verification_incomplete", "incomplete")
            status = "incomplete"
        return dict(schema_version=1, status=status, exit_code=EXIT[status], **asdict(self))


def _evidence(db, repo, candidate, requirements):
    pair = candidate.base_commit, candidate.target_commit
    runs = db.execute("""
        SELECT r.id, r.source, t.run_id AS imported, s.alias AS session
        FROM revision_associations a JOIN runs r ON r.id = a.run_id
        LEFT JOIN imported_turns t ON t.run_id = r.id
        LEFT JOIN imported_sessions s ON s.alias = t.session_alias
        WHERE a.base_commit = ? AND a.target_commit = ?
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

    return dict(linked_runs=len(selected), interactive_runs=interactive,
                interactive_required=required, human_review=decision,
                file_integrity=integrity["status"], synthetic_behavior=behavior["status"]), codes


@dataclass(frozen=True)
class Verification:
    """Milestone 3 must bind fresh results and final consistency checks to this invocation."""
    outcome: str
    target: str | None = None
    approved_policy_sha256: str | None = None
    consistent: bool = False


def _verify(repo, candidate, rules):
    # No verifier or approved policy source yet. No command, report or override input.
    return Verification("not_run")


def _finish(report, verification):
    if verification.outcome == "not_run":
        report.add("regression_pending", "incomplete")
    elif verification.outcome == "interrupted":
        report.repository_regression = "interrupted"
        report.add("interrupted", "interrupted")
    elif (verification.target != report.candidate.target_commit or not verification.consistent
          or verification.approved_policy_sha256 != report.policy_sha256
          or verification.outcome not in ("passed", "failed")):
        report.repository_regression = "incomplete"
        report.add("verification_incomplete", "incomplete")
    else:
        report.policy_identity = "approved"
        report.repository_regression = verification.outcome
        if verification.outcome == "failed":
            report.add("regression_failed")


def _preflight(report, repo, state_dir, base, target, policy_path):
    try:
        rules = policy.load_policy(policy_path)
        report.policy_sha256 = rules.fingerprint
    except ValueError as exc:
        code = str(exc)
        report.add(code if code in ("policy_unavailable", "unsupported_policy_version")
                   else "policy_invalid", "incomplete")
        return

    try:
        report.candidate = gate.select_candidate(repo, base, target)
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
            report.evidence, codes = _evidence(db, repo, report.candidate, rules.requirements)
        for code in codes:
            report.add(code)
    except ValueError as exc:
        code = str(exc)
        report.add(code if code.startswith("store_") and code in ACTIONS else "store_invalid", "incomplete")
    except (OSError, sqlite3.Error):
        report.add("store_unavailable", "incomplete")

    if not report.findings:
        _finish(report, _verify(repo, report.candidate, rules))


def evaluate(repo, state_dir, base, target, policy_path):
    report = Report()
    try:
        _preflight(report, repo, state_dir, base, target, policy_path)
    except KeyboardInterrupt:
        report.add("interrupted", "interrupted")
    return report.result()


def render(result):
    lines = [f"AI Black Box · Release check · {result['status'].upper()}"]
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
    if result["policy_sha256"]:
        lines.append("Policy approval  " + result["policy_identity"])
    for item in result["findings"]:
        lines.append(f"[{item['code']}] {item['action']}")
    if result["status"] == "passed":
        lines.append("Configured requirements satisfied. Release remains a human decision.")
    return "\n".join(lines)
