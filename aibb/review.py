"""Developer-confirmed dispositions linked to a single committed change."""

from datetime import datetime, timezone
from uuid import uuid4

from . import store

DECISIONS = ("approved", "changes_requested", "rejected")
MAX_REASON_BYTES = 2048


def record(db, base, target, decision, reason, run_ids, attempt_ids):
    if not all(store.is_commit_oid(oid) for oid in (base, target)):
        raise ValueError("invalid normalized review revision")
    if decision not in DECISIONS:
        raise ValueError("invalid review decision")
    reason = reason.strip()
    if not reason or len(reason.encode("utf-8")) > MAX_REASON_BYTES or "\0" in reason:
        raise ValueError("provide a review reason of 1 to 2048 UTF-8 bytes")
    selected_runs = set(run_ids)
    if not selected_runs or len(selected_runs) != len(run_ids):
        raise ValueError("select at least one run with no duplicate runs")
    if len(set(attempt_ids)) != len(attempt_ids):
        raise ValueError("duplicate verification attempt")

    review_id = str(uuid4())
    with db:
        db.execute("BEGIN IMMEDIATE")
        for run_id in run_ids:
            association = db.execute(
                "SELECT base_commit, target_commit FROM revision_associations WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if association is None or tuple(association) != (base, target):
                raise ValueError("selected run must be associated with the reviewed change")
        for attempt_id in attempt_ids:
            attempt = db.execute(
                "SELECT run_id, target_commit, finished_at FROM test_attempts WHERE id = ?",
                (attempt_id,),
            ).fetchone()
            if (attempt is None or attempt["run_id"] not in selected_runs
                    or attempt["target_commit"] != target or attempt["finished_at"] is None):
                raise ValueError("select finished attempts from runs linked to the reviewed change")
        db.execute("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, 'developer_confirmed')",
                   (review_id, base, target, decision, reason,
                    datetime.now(timezone.utc).isoformat()))
        db.executemany("INSERT INTO review_runs VALUES (?, ?)",
                       ((review_id, run_id) for run_id in run_ids))
        db.executemany("INSERT INTO review_attempts VALUES (?, ?)",
                       ((review_id, attempt_id) for attempt_id in attempt_ids))
    return review_id


def history_for_pair(db, base, target, *, include_reason=False):
    """Read exact-pair records and links within the caller's snapshot."""
    fields = "*" if include_reason else "id, decision, source"
    history = [dict(row) for row in db.execute(
        f"SELECT {fields} FROM reviews WHERE base_commit = ? AND target_commit = ? ORDER BY rowid",
        (base, target),
    )]
    for entry in history:
        entry["run_ids"] = [row[0] for row in db.execute(
            "SELECT run_id FROM review_runs WHERE review_id = ? ORDER BY rowid", (entry["id"],)
        )]
        entry["attempt_ids"] = [row[0] for row in db.execute(
            "SELECT attempt_id FROM review_attempts WHERE review_id = ? ORDER BY rowid",
            (entry["id"],),
        )]
    return history


def status(db, base, target):
    with db:
        db.execute("BEGIN")
        history = history_for_pair(db, base, target, include_reason=True)
        if history:
            state = "recorded"
        elif db.execute("SELECT 1 FROM reviews LIMIT 1").fetchone():
            state = "outdated"
        else:
            state = "missing"
    return {"status": state, "base_commit": base, "target_commit": target,
            "current_review_id": history[-1]["id"] if history else None, "history": history}
