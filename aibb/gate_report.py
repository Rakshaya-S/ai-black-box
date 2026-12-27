"""Validate a supplied v1 check result for display only. Never evaluate or enroll."""

import json
import os
import re
import stat

from . import check, policy, store

MAX_BYTES = 65536
PACK_FAILURES = {"generate": "pack_generation_failed", "verify": "pack_verification_failed",
                 "tamper": "tamper_rejection_failed"}
FAILED_CHECKS = set(PACK_FAILURES.values()) | {"privacy_failed", "regression_failed"}
DIRTY = {"staged": "staged_changes", "unstaged": "unstaged_changes", "untracked": "untracked_files"}
REVIEW_DECISIONS = {"review_missing": "missing", "review_unrelated": "missing",
                    "review_rejected": "rejected", "review_changes_requested": "changes_requested",
                    "review_inapplicable": "inapplicable"}
BLOCKERS = FAILED_CHECKS | set(DIRTY.values()) | set(REVIEW_DECISIONS) | {
    "interactive_run_missing", "approval_superseded", "review_partial",
    "review_citation_missing", "review_citation_superseded",
}


def _require(condition):
    if not condition:
        raise ValueError("invalid historical gate report")


def _unique(pairs):
    result = dict(pairs)
    _require(len(result) == len(pairs))
    return result


def _fields(obj, names):
    _require(isinstance(obj, dict) and set(obj) == set(names.split()))


def _count(value):
    _require(type(value) is int and 0 <= value <= 2**63 - 1)
    return value


def _digest(value):
    _require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value))


def _verification(data, regression, codes):
    """Check the terminal projection emitted by check._verify, including skipped steps."""
    _fields(data, "verifier_sha256 definition_sha256 tests_run privacy_passed checks cleanup manifest_sha256")
    for name in ("verifier_sha256", "definition_sha256"):
        _digest(data[name])
    total = _count(data["tests_run"])
    privacy = _count(data["privacy_passed"])
    _require(total >= 4 and privacy <= 4 and data["cleanup"] == "passed")
    expected = dict.fromkeys(("resolve", "checkout", "regression", "privacy", "generate", "verify", "tamper"),
                             "passed")
    failed = codes & FAILED_CHECKS
    _require(len(failed) <= 1)
    if failed & {"privacy_failed", "regression_failed"}:
        _require((privacy < 4) == ("privacy_failed" in failed) and total > privacy)
        expected.update(regression="failed", privacy="failed" if privacy < 4 else "passed",
                        generate="not_run", verify="not_run", tamper="not_run")
    else:
        _require(privacy == 4)
        skipped = False
        for step, reason in PACK_FAILURES.items():
            if skipped:
                expected[step] = "not_run"
            elif reason in failed:
                expected[step] = "failed"
                skipped = True
    _require(data["checks"] == expected and regression == expected["regression"])
    if expected["verify"] == "passed":
        _digest(data["manifest_sha256"])
    else:
        _require(data["manifest_sha256"] is None)
    return dict(tests_run=total, privacy_passed=privacy, privacy=expected["privacy"],
                definition_sha256=data["definition_sha256"], verifier_sha256=data["verifier_sha256"])


def _outcome(raw):
    findings = raw["findings"]
    _require(isinstance(findings, list))
    codes = set()
    for item in findings:
        _fields(item, "code severity action")
        code = item["code"]
        _require(code in check.ACTIONS and isinstance(item["action"], str))
        _require(code not in {"target_not_head", "invalid_arguments", "reference_exists"})
        severity = "interrupted" if code == "interrupted" else "blocked" if code in BLOCKERS else "incomplete"
        _require(item["severity"] == severity)
        codes.add(code)
    status = max((item["severity"] for item in findings), key=check.EXIT.get, default="passed")
    _require(raw["status"] == status and _count(raw["exit_code"]) == check.EXIT[status])

    return status, codes


def _preflight_fields(raw, rules, target, status, codes):
    checkout, evidence = raw["checkout"], raw["evidence"]
    identity = raw["policy_identity"]
    if identity == "approved":
        _require(checkout is not None and evidence is not None and not (codes & (BLOCKERS - FAILED_CHECKS)))
    if codes & set(DIRTY.values()):
        _require(checkout is not None)
    if codes & (BLOCKERS - FAILED_CHECKS - set(DIRTY.values())):
        _require(evidence is not None)
    if checkout is not None:
        _fields(checkout, "head staged unstaged untracked")
        _require(store.is_commit_oid(checkout["head"]))
        _require(checkout["head"] == target or "head_changed" in codes)
        for key, reason in DIRTY.items():
            dirty = _count(checkout[key]) > 0
            if identity == "approved":
                _require(not dirty)
            if checkout["head"] == target and status != "interrupted":
                _require(dirty == (reason in codes))
    if evidence is not None:
        _fields(evidence, "linked_runs interactive_runs interactive_required human_review file_integrity synthetic_behavior")
        linked = _count(evidence["linked_runs"])
        interactive = _count(evidence["interactive_runs"])
        required = "linked_interactive_run" in rules.requirements
        # A final preflight may have observed a changed policy.
        _require(type(evidence["interactive_required"]) is bool and interactive <= linked)
        if "policy_changed" not in codes:
            _require(evidence["interactive_required"] is required)
        decision = evidence["human_review"]
        _require(decision in ("missing", "approved", "rejected", "changes_requested", "inapplicable"))
        _require(evidence["file_integrity"] in ("missing", "historical"))
        _require(evidence["synthetic_behavior"] in ("missing", "passed", "failed", "incomplete", "unverified", "stale"))
        if identity == "approved":
            _require(decision == "approved" and linked and (interactive or not evidence["interactive_required"]))
        if decision not in ("missing", "inapplicable"):
            _require(linked > 0)
        if status != "interrupted":
            decisions = [REVIEW_DECISIONS[c] for c in codes if c in REVIEW_DECISIONS]
            _require(decisions == ([] if decision == "approved" else [decision]))
            _require(("interactive_run_missing" in codes) == (evidence["interactive_required"] and not interactive))
        return decision


def _project(raw, pair, rules):
    _require(isinstance(raw, dict))
    passed = raw.get("status") == "passed"
    _fields(raw, "schema_version status exit_code candidate checkout policy_sha256 policy_identity "
            "evidence repository_regression verification final_consistency findings" + (" scope" if passed else ""))
    _require(_count(raw["schema_version"]) == 1)
    if passed:
        _require(isinstance(raw["scope"], str))
    base, target = pair
    _require(base != target and all(store.is_commit_oid(oid) for oid in pair))
    _require(raw["candidate"] == dict(base_commit=base, target_commit=target))
    _require(raw["policy_sha256"] == rules.fingerprint)
    status, codes = _outcome(raw)
    identity, final = raw["policy_identity"], raw["final_consistency"]
    regression = raw["repository_regression"]
    _require(identity in ("approved", "unconfirmed") and final in ("passed", "incomplete", "not_run"))
    _require(regression in ("passed", "failed", "not_run", "incomplete", "interrupted"))
    if passed:
        _require(identity == "approved" and final == regression == "passed")
    if final == "passed":
        _require(identity == "approved")
    result = dict(schema_version=1, source="user_supplied", authenticated=False, status=status,
                  base_commit=base, target_commit=target, policy_sha256=rules.fingerprint,
                  policy_identity=identity, final_consistency=final, repository_regression=regression,
                  finding_codes=[item["code"] for item in raw["findings"]])
    decision = _preflight_fields(raw, rules, target, status, codes)
    if decision is not None:
        result["human_review"] = decision
    if raw["verification"] is not None:
        result["verification"] = _verification(raw["verification"], regression, codes)
    else:
        _require(regression not in ("passed", "failed"))
        _require(not (codes & FAILED_CHECKS))
    if codes & {"verification_timeout", "verification_unavailable"}:
        _require(regression in ("incomplete", "interrupted"))
    if regression == "interrupted":
        _require(status == "interrupted" and final == "not_run")
    if regression == "incomplete":
        _require(codes & {"verification_timeout", "verification_unavailable", "verification_incomplete"})
    if regression == "not_run":
        _require(final == "not_run")
    if final == "not_run" and status == "blocked":
        _require(regression == "not_run" and identity == "unconfirmed")
    if final == "passed":
        _require(codes <= FAILED_CHECKS | {"verification_timeout", "verification_unavailable",
                                           "verification_incomplete", "interrupted"})
    return result


def load(path, policy_path, pair):
    rules = policy.load_policy(policy_path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            _require(stat.S_ISREG(os.fstat(fd).st_mode))
            data = stream.read(MAX_BYTES + 1)
        _require(len(data) <= MAX_BYTES)
        raw = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
        return _project(raw, pair, rules)
    except (OSError, TypeError, ValueError, RecursionError, OverflowError):
        raise ValueError("Invalid historical gate report or mismatched candidate or policy.") from None
