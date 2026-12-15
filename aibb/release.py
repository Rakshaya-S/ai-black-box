"""Read-only release assessment for one developer-selected revision pair."""

from collections import Counter

from . import behavior, verification


def _attempts(db, base, target):
    # Run order and finish times can both disagree with attempt start order.
    return [dict(row) for row in db.execute("""
        SELECT a.id, a.run_id, a.target_commit, a.check_name, a.definition_sha256,
               a.input_sha256, a.outcome, a.reason
        FROM test_attempts a JOIN revision_associations r ON a.run_id = r.run_id
        WHERE r.base_commit = ? AND r.target_commit = ? AND a.target_commit = ?
        ORDER BY a.rowid DESC
    """, (base, target, target))]


def _behavior(repo, target, attempts):
    result = {"check_name": behavior.CHECK, "scope": "reviewed_synthetic_fixtures_only",
              "attempts": attempts}
    if not attempts:
        return {**result, "status": "missing", "reason": "no_attempt"}

    definition = verification.behavior_definition()
    _, digest = verification._read_input(repo, target, behavior.INPUT)
    current = None
    for attempt in attempts:
        if attempt["definition_sha256"] != definition:
            attempt.update(relevance="stale", mismatch="definition_changed")
        elif digest is not None and attempt["input_sha256"] not in (None, digest):
            attempt.update(relevance="stale", mismatch="input_changed")
        elif current is not None:
            attempt.update(relevance="historical")
        elif digest is None:
            attempt.update(relevance="unverified", mismatch="input_unavailable")
        elif attempt["input_sha256"] is None:
            attempt.update(relevance="unverified", mismatch="attempt_input_unavailable")
        elif digest not in behavior.REVIEWED_DIGESTS:
            attempt.update(relevance="unverified", mismatch="input_not_reviewed")
        else:
            attempt.update(relevance="applicable")
        # Even a pending start without an input must block an older pass.
        if current is None and attempt["definition_sha256"] == definition:
            current = attempt

    chosen = current or attempts[0]
    status = chosen["relevance"]
    if status == "applicable" or (status == "unverified" and chosen["outcome"] == "incomplete"):
        status = chosen["outcome"]
    return {**result, "attempt_id": chosen["id"], "status": status,
            "reason": chosen.get("mismatch", chosen["reason"])}


def _integrity(attempts):
    seen = set()
    for attempt in attempts:
        definition = attempt["definition_sha256"]
        attempt.update(relevance="historical", superseded=definition in seen)
        seen.add(definition)
    return {"check_name": verification.CHECK, "status": "historical" if attempts else "missing",
            "attempts": attempts}


def _reviews(history, selected, integrity, checks):
    # Each run report already contains the whole pair history in recorded order.
    records = []
    for review in history:
        linked = [rid for rid in review["run_ids"] if rid in selected]
        if linked:
            records.append({"id": review["id"], "decision": review["decision"],
                            "run_ids": linked, "attempt_ids": review["attempt_ids"],
                            "relevance": "historical"})
    if not records:
        return {"status": "missing", "history": []}
    latest = records[-1]
    latest["relevance"] = "applicable"
    attempts = {a["id"]: a for a in integrity["attempts"] + checks["attempts"]}
    cited = latest["attempt_ids"]
    return {"status": latest["decision"], "history": records,
            "missing_attempt_ids": [i for i in cited if i not in attempts],
            "superseded_attempt_ids": [
                i for i in cited if i in attempts and (
                    attempts[i].get("superseded") or
                    (attempts[i]["check_name"] == behavior.CHECK and
                     attempts[i]["relevance"] in ("historical", "stale")))
            ]}


def _prior(entries, prior_run, target):
    if prior_run is None:
        return None
    report = next((e["change_report"] for e in entries if e["run"]["id"] == prior_run), None)
    pair = report and report["revision"]
    if not pair or pair["target_commit"] == target:
        raise ValueError("--prior-run requires an associated run with a different target")
    fields = ("id", "target_commit", "check_name", "outcome", "reason")
    return {"run_id": prior_run, "base_commit": pair["base_commit"],
            "target_commit": pair["target_commit"], "relevance": "stale", "reason": "target_changed",
            "attempts": [{k: a[k] for k in fields} for a in report["verification_history"]],
            "reviews": [{"id": r["id"], "decision": r["decision"]} for r in report["reviews"]
                        if prior_run in r["run_ids"]]}


def _gaps(summary):
    runs = summary["runs"]
    if not runs:
        yield "Missing activity. Link the intended run to this exact pair."
    if any(r["state"] in ("incomplete", "interrupted") for r in runs):
        yield "Inspect interrupted or incomplete activity and complete the import where possible."
    if any(r["state"] == "failed" for r in runs):
        yield "Investigate failed runs in the timeline."
    if not runs or summary["approved_requests"] < len(runs):
        yield "Record an approved request for runs missing one."

    integrity = summary["integrity"]["attempts"]
    if not integrity:
        yield "Missing file integrity evidence. Run blob-sha256 on the intended committed file."
    else:
        outcomes = {a["outcome"] for a in integrity if not a["superseded"]}
        if "failed" in outcomes:
            yield "Investigate the recorded digest mismatch and rerun blob-sha256."
        if outcomes & {"incomplete", "unverified"}:
            yield "Restore the committed input and retry incomplete or unverified file checks."
        yield "Check current file integrity with verify-test using the original path and expected digest."

    status = summary["behavior"]["status"]
    if status == "failed":
        yield "Investigate the behavioral failure and rerun synthetic-clamp on the reviewed fixture."
    elif status == "stale":
        yield "Refresh stale behavioral evidence for this definition and committed input."
    elif status in ("incomplete", "unverified"):
        yield "Supply the reviewed committed input and rerun the incomplete or unverified behavior check."
    elif status == "missing":
        yield "Missing behavior evidence. Run synthetic-clamp only on a reviewed fixture."

    review = summary["review"]
    if review["status"] == "missing":
        yield "Request a human review for this exact pair."
    else:
        latest = review["history"][-1]
        if latest["decision"] == "changes_requested":
            yield "Address requested changes and request another review."
        if latest["decision"] == "rejected":
            yield "Resolve the rejection with the reviewer before requesting another review."
        if len(latest["run_ids"]) < len(runs):
            yield "Request review of the uncovered runs."
        if not latest["attempt_ids"] or review["missing_attempt_ids"]:
            yield "Review support is missing. Ask the reviewer to cite relevant attempts."
        if review["superseded_attempt_ids"]:
            yield "Review cites superseded evidence. Reassess the latest attempts."
    if summary["prior"]:
        yield "Prior evidence is stale. Confirm checks and review independently on the selected pair."


def classify(db, repo, pair, selected, history):
    """Classify check attempts and linked reviews for a single exact pair."""
    base, target = pair
    attempts = _attempts(db, base, target)
    integrity = _integrity([a for a in attempts if a["check_name"] == verification.CHECK])
    checks = _behavior(repo, target, [a for a in attempts if a["check_name"] == behavior.CHECK])
    reviews = _reviews(history, selected, integrity, checks)
    return integrity, checks, reviews


def assess(db, entries, repo, pair, prior_run):
    base, target = pair
    prior = _prior(entries, prior_run, target)
    runs = []
    history = []
    for index, entry in enumerate(entries, 1):
        report, run = entry["change_report"], entry["run"]
        revision = report["revision"]
        if not revision or (revision["base_commit"], revision["target_commit"]) != pair:
            continue
        if not runs:
            history = report["reviews"]
        runs.append({"id": run["id"], "source": run["source"], "state": run["state"],
                     "timeline_index": index, "approved_request": report["request"] is not None})

    integrity, checks, reviews = classify(db, repo, pair, {r["id"] for r in runs}, history)
    summary = {
        "base_commit": base, "target_commit": target, "runs": runs,
        "by_source": dict(Counter(r["source"] for r in runs)),
        "by_state": dict(Counter(r["state"] for r in runs)),
        "approved_requests": sum(r["approved_request"] for r in runs),
        "unrelated_runs": len(entries) - len(runs) - int(prior is not None),
        "integrity": integrity, "behavior": checks, "review": reviews, "prior": prior,
        "scope_note": "Record real project release tests separately. Evidence cannot guarantee release safety.",
    }
    summary["gaps"] = list(_gaps(summary))
    return summary
