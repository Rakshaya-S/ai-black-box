"""Developer-approved requests and local revision-specific change reports."""

from datetime import datetime, timezone

from . import review, revision, store

MAX_EXCERPT_BYTES = 4096


def record_request(db, run_id, raw):
    if len(raw) > MAX_EXCERPT_BYTES:
        raise ValueError("request excerpt exceeds 4096 UTF-8 bytes")
    try:
        excerpt = raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise ValueError("request excerpt must be UTF-8") from None
    if not excerpt or "\0" in excerpt:
        raise ValueError("provide a nonempty request excerpt without NUL bytes")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone() is None:
            raise ValueError("unknown run")
        existing = db.execute("SELECT excerpt FROM approved_requests WHERE run_id = ?",
                              (run_id,)).fetchone()
        if existing is not None:
            if existing["excerpt"] != excerpt:
                raise ValueError("conflicting approved request for this run")
            return False
        db.execute("INSERT INTO approved_requests VALUES (?, ?, ?, 'developer_confirmed')",
                   (run_id, excerpt, datetime.now(timezone.utc).isoformat()))
    return True


def report(db, run_id, *, diff_repo=None):
    """Return local report data. A caller must explicitly opt in to sensitive diffs."""
    run = store.read_run(db, run_id)
    request = db.execute("SELECT excerpt, recorded_at, source FROM approved_requests "
                         "WHERE run_id = ?", (run_id,)).fetchone()
    pair = run["revision"]
    result = {"run_id": run_id, "run_source": run["source"], "request": dict(request) if request else None,
              "revision": pair, "verification_history": run["test_attempts"],
              "reviews": [], "diff": {"status": "no_association" if pair is None else "omitted"}}
    if pair is not None:
        base, target = pair["base_commit"], pair["target_commit"]
        result["reviews"] = review.status(db, base, target)["history"]
        if diff_repo is not None:
            try:
                result["diff"] = {"status": "available", **revision.diff(diff_repo, base, target)}
            except ValueError:
                result["diff"] = {"status": "unavailable"}
    return result


def _display(value, *, multiline=False):
    """Keep terminal control characters inert while showing readable code and excerpts."""
    allowed = "\n\t" if multiline else ""
    return "".join(c if c.isprintable() or c in allowed else ascii(c)[1:-1] for c in value)


def render(report_data):
    data = report_data
    lines = [f"Local change report for run {data['run_id']}",
             f"Run evidence: {data['run_source']} (genuine Codex capture unavailable in this MVP)"]
    request = data["request"]
    if request:
        lines.append(f"\nApproved request ({request['source']}, {request['recorded_at']})")
        lines.extend("  " + line for line in _display(request["excerpt"], multiline=True).split("\n"))
    else:
        lines.append("\nApproved request: missing")
    pair = data["revision"]
    if pair:
        lines.extend(["\nDeveloper-selected Git revisions", f"  Base   {pair['base_commit']}",
                      f"  Target {pair['target_commit']}"])
    else:
        lines.append("\nGit revision association: missing")
    patch = data["diff"]
    lines.append(f"\nCommitted changes ({patch['status']})")
    if patch["status"] == "available":
        for entry in patch["files"]:
            counts = ("binary" if entry["additions"] is None
                      else f"+{entry['additions']} -{entry['deletions']}")
            lines.append(f"  {counts}  {_display(entry['path'])}")
        lines.append(_display(patch["patch"].rstrip("\n"), multiline=True) or "  No changes")
    lines.append("\nIndependent verification history for this run (recorded attempts)")
    for attempt in data["verification_history"]:
        lines.append(f"  {attempt['check_name']}: {attempt['outcome']} / {attempt['reason']} "
                     f"[{attempt['id']}] at {attempt['target_commit']}")
    if not data["verification_history"]:
        lines.append("  No recorded attempts")
    lines.append("\nHuman review history for this revision pair")
    for entry in data["reviews"]:
        link = "linked to this run" if data["run_id"] in entry["run_ids"] else "linked to other runs"
        lines.append(f"  {entry['decision']} ({entry['source']}, {link}, {entry['recorded_at']}) "
                     f"[{entry['id']}]")
        lines.extend("    " + line for line in _display(entry["reason"], multiline=True).split("\n"))
        lines.append("    Selected attempts: " + (", ".join(entry["attempt_ids"]) or "none"))
    if not data["reviews"]:
        lines.append("  No recorded reviews")
    return "\n".join(lines)
