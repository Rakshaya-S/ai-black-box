"""Render a private, offline snapshot of recorder evidence."""

from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from html import escape
import os
import sqlite3
from pathlib import Path

from . import behavior, change, revision, store, verification

LABELS = {
    "cli": "CLI",
    "vscode": "VS Code",
    "inProgress": "In progress",
    "imported_interactive": "Imported interactive Codex session",
    "synthetic": "Synthetic",
    "developer_confirmed": "Developer-confirmed",
    verification.CHECK: "File integrity · blob-sha256",
    behavior.CHECK: "Software behavior · synthetic-clamp",
}
TEMPLATE = Path(__file__).with_name("dashboard.html")


def label(value):
    return escape(LABELS.get(value, value.replace("_", " ").capitalize()))


def safe(value):
    return escape(change._display(value, multiline=True))


def badge(value):
    return f'<span class="badge" data-status="{escape(value)}">{label(value)}</span>'


def code(value):
    return f"<code>{safe(value)}</code>"


def patch_html(diff):
    if diff["status"] != "available":
        return f'<p class="muted">{label(diff["status"])}</p>'
    if not diff["patch"]:
        return '<p class="muted">No committed changes.</p>'
    lines = []
    in_hunk = False
    for line in diff["patch"].split("\n"):
        style = ""
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@ "):
            in_hunk = True
        if in_hunk and line.startswith("+"):
            style = "add"
        elif in_hunk and line.startswith("-"):
            style = "remove"
        lines.append(f'<span class="{style}">{safe(line)}</span>')
    return '<pre class="patch" tabindex="0">' + "\n".join(lines) + "</pre>"


def attempts_html(attempts):
    if not attempts:
        return '<p class="muted">Missing · no attempts recorded for this run.</p>'
    cards = []
    for attempt in reversed(attempts):
        started = safe(attempt["started_at"])
        finished = safe(attempt["finished_at"] or "Unknown")
        cards.append(f"""
<details open class="entry"><summary>{label(attempt['check_name'])}
{badge(attempt['outcome'])} <small>{label(attempt['reason'])}</small></summary>
<dl><dt>Tested revision</dt><dd>{code(attempt['target_commit'])}</dd>
<dt>Attempt</dt><dd>{code(attempt['id'])}</dd>
<dt>Definition SHA-256</dt><dd>{code(attempt['definition_sha256'])}</dd>
<dt>Input SHA-256</dt><dd>{code(attempt['input_sha256'] or 'Unknown')}</dd>
<dt>Started</dt><dd>{started}</dd><dt>Finished</dt><dd>{finished}</dd></dl></details>""")
    return "".join(cards)


def reviews_html(report, sensitive):
    if not report["reviews"]:
        return '<p class="muted">Missing · no review recorded for this revision pair.</p>'
    cards = []
    for entry in reversed(report["reviews"]):
        linked = report["run_id"] in entry["run_ids"]
        association = "Linked to this run" if linked else "Linked to other runs"
        cited = ", ".join(entry["attempt_ids"]) or "None"
        reason = safe(entry["reason"]) if sensitive else "Reason omitted from this export."
        cards.append(f"""
<details open class="entry"><summary>{badge(entry['decision'])} {label(entry['source'])}
<small>{association}</small></summary><p class="excerpt">{reason}</p>
<dl><dt>Recorded</dt><dd>{safe(entry['recorded_at'])}</dd>
<dt>Review ID</dt><dd>{code(entry['id'])}</dd>
<dt>Cited attempts</dt><dd>{code(cited)}</dd></dl></details>""")
    return "".join(cards)


def _command_outcome(item):
    status, code = item["status"], item["exit_code"]
    if status == "failed" or (code is not None and code != 0):
        return "failed"
    if status in ("inProgress", "declined"):
        return "incomplete"
    if status == "completed" and code == 0:
        return "succeeded"
    return "unknown"


def _count(number, noun):
    return f"{number} {noun}" + ("" if number == 1 else "s")


def _activity_summary(items):
    if not items:
        return "No recorded command or file-change items."
    commands = Counter()
    files = defaultdict(set)
    other_changes = Counter()
    file_statuses = {"failed": "failed", "declined": "declined", "inProgress": "incomplete"}
    for item in items:
        if item["item_type"] == "command_execution":
            commands[_command_outcome(item)] += 1
        elif item["status"] != "completed":
            other_changes[file_statuses.get(item["status"], "with unknown status")] += 1
        elif not item["changes"]:
            detail = "with unknown details" if item["changes"] is None else "with no entries"
            other_changes[detail] += 1
        else:
            # Count each turn-local alias once per operation, even across patches.
            for change in item["changes"]:
                kind = "move" if "move_to_alias" in change else change["kind"]
                files[kind].add(change["file_alias"])

    parts = [_count(sum(commands.values()), "command")]
    for outcome in ("succeeded", "failed", "incomplete", "unknown"):
        if commands[outcome]:
            parts.append(f"{commands[outcome]} {outcome}")
    actions = {"add": "added", "update": "updated", "delete": "deleted", "move": "moved"}
    for kind, aliases in files.items():
        parts.append(f"{_count(len(aliases), 'file')} {actions.get(kind, 'with unknown change type')}")
    for detail, count in other_changes.items():
        parts.append(f"{_count(count, 'file-change item')} {detail}")
    return " · ".join(parts)


def imported_html(turn):
    if not turn:
        return ""
    rows = []
    for item in turn["items"]:
        if item["item_type"] == "command_execution":
            exit_code = item["exit_code"]
            detail = f"Exit {exit_code}" if exit_code is not None else "Exit code unknown"
        elif item["changes"] is None:
            detail = "Change details unknown"
        else:
            changes = []
            for file in item["changes"]:
                name = f"File {file['file_alias']} · {label(file['kind'])}"
                if "move_to_alias" in file:
                    name += f" to file {file['move_to_alias']}"
                changes.append(name)
            detail = ", ".join(changes) or "No file entries"
        rows.append(f"<li>Item {item['ordinal']} · {label(item['item_type'])} · "
                    f"{label(item['status'] or 'unknown')} · {detail}</li>")
    return (f"<article><h3>Codex-reported activity</h3>"
            f"<p><strong>{escape(_activity_summary(turn['items']))}</strong></p>"
            f'<p class="muted">Codex {safe(turn["cli_version"])} · '
            f"Source {label(turn.get('session_source') or 'unknown')} · "
            f"Session {turn['session_alias']} · Turn {turn['position']} · "
            f"Turn status {label(turn['reported_status'] or 'unknown')} · "
            f"Imported {safe(turn['imported_at'])}</p>"
            + ("<ul>" + "".join(rows) + "</ul>" if rows else "")
            + "</article>")


def panel(run, report, current, head, sensitive, index):
    pair = report["revision"]
    if pair:
        target = pair["target_commit"]
        context = ("Target matches export-time HEAD" if target == head else
                   "Historical revision · HEAD had advanced or differed" if head else
                   "Recorded revision" if head is None else "Repository HEAD unavailable")
        revisions = f'<dl><dt>Base</dt><dd>{code(pair["base_commit"])}</dd><dt>Target</dt><dd>{code(target)}</dd></dl>'
    else:
        context, revisions = "Missing Git revision association", ""
    request = report["request"]
    if request:
        excerpt = safe(request["excerpt"]) if sensitive else "Excerpt omitted from this export."
        request_html = f'{badge(request["source"])}<pre class="excerpt">{excerpt}</pre>'
    else:
        request_html = '<p class="muted">Missing · no approved request recorded.</p>'
    integrity = ("Unverified here · rerun verify-test with the original path and expected digest."
                 if any(a["check_name"] == verification.CHECK for a in report["verification_history"])
                 else "No file integrity attempt recorded for this run.")
    applicable = (f' · {code(current["attempt_id"])}' if current.get("attempt_id") else "")
    return f"""
<section id="run-{index}" class="run" aria-label="Run {index}">
<header class="run-header"><div><p class="eyebrow">RUN {index:02d} / {label(run['stage'])}</p>
<h2>{context}</h2></div><div>{badge(run['source'])} {badge(run['state'])}</div></header>
<p class="muted">{code(run['id'])} · {safe(run['started_at'] or 'Start time unknown')}</p>{revisions}
{imported_html(run.get('interactive_turn'))}
<div class="comparison"><article><h3>Approved request</h3>{request_html}</article>
<article><h3>Committed changes</h3>{patch_html(report['diff'])}</article></div>
<div class="comparison"><article><h3>Applicable verification at export</h3>
<p class="muted">Independent checks apply to the selected target commit, using the current check definition and committed input.</p>
<p><strong>Software behavior</strong> {badge(current['status'])} · {label(current['reason'])}{applicable}</p>
<p><strong>File integrity</strong> · {integrity}</p></article>
<article><h3>Human review</h3>{reviews_html(report, sensitive)}</article></div>
<article><h3>Recorded attempt history</h3>
<p class="muted">Each outcome stays attached to its tested revision and definition.</p>
{attempts_html(report['verification_history'])}</article></section>"""


def snapshot(db, *, repo=None, sensitive=False):
    """Collect the allowlisted report data from one SQLite read snapshot."""
    with closing(sqlite3.connect(":memory:")) as copy:
        db.backup(copy)
        copy.row_factory = sqlite3.Row
        return _collect(copy, repo, sensitive)


def _collect(db, repo, sensitive):
    entries = []
    for row in db.execute("SELECT id, started_at, source, stage, state "
                          "FROM runs ORDER BY started_at, rowid"):
        run = dict(row)
        if run["source"] == "imported_interactive":
            run["interactive_turn"] = store.interactive_turn(db, run["id"])
        report = change.report(db, run["id"], diff_repo=repo if sensitive else None)
        attempt_fields = ("id", "run_id", "target_commit", "check_name", "definition_sha256",
                          "input_sha256", "started_at", "finished_at", "outcome", "reason", "exit_code")
        report["verification_history"] = [
            {key: attempt[key] for key in attempt_fields} for attempt in report["verification_history"]
        ]
        if not sensitive:
            if report["request"]:
                del report["request"]["excerpt"]
            for review in report["reviews"]:
                del review["reason"]
        current = (verification.check(db, run["id"], repo, execute=False,
                                      check_name=behavior.CHECK) if repo is not None
                   else {"status": "unverified", "reason": "repository_not_supplied"})
        entries.append({"run": run, "change_report": report, "behavior_applicability": current})
    return entries


def render_snapshot(entries, *, sensitive=False, head=None, context="Portable evidence pack"):
    timeline, panels = [], []
    for index, entry in enumerate(entries, 1):
        run = entry["run"]
        report = entry["change_report"]
        current = entry["behavior_applicability"]
        pair = report["revision"]
        short = code(pair["target_commit"][:12]) if pair else "Revision missing"
        timeline.append(f'<a href="#run-{index}"><strong>Run {index:02d}</strong>'
                        f'<span>{short}</span>{badge(run["state"])}</a>')
        panels.append(panel(run, report, current, head, sensitive, index))
    reports = [entry["change_report"] for entry in entries]
    counts = (len(entries),
              len({r["revision"]["target_commit"] for r in reports if r["revision"]}),
              sum(len(r["verification_history"]) for r in reports),
              len({review["id"] for r in reports for review in r["reviews"]}))
    metrics = "".join(f"<div><strong>{count}</strong><span>{title}</span></div>"
                      for count, title in zip(counts, ("Recorded runs", "Target revisions",
                                                      "Verification attempts", "Human reviews")))
    content = "".join(panels) or '<article><h2>No runs recorded</h2><p>Record a run to populate the timeline.</p></article>'
    disclosure = "Sensitive excerpts, patches and review reasons included" if sensitive else "Sensitive content omitted"
    return TEMPLATE.read_text(encoding="utf-8").replace("<!-- SNAPSHOT -->", f"""
<div class="snapshot">{disclosure} · {escape(context)}</div>
<div class="metrics">{metrics}</div>
<div class="workspace"><nav aria-label="Development timeline"><h2>Development timeline</h2>
{''.join(timeline)}</nav><div class="panels">{content}</div></div>""")


def generate(db, output, *, repo=None, sensitive=False):
    """Read stored evidence and create a new owner-only HTML file."""
    head = None
    if repo is not None:
        try:
            head = revision._commit(revision.worktree_root(repo, timeout=15), "HEAD", timeout=15)
        except ValueError:
            head = ""
    entries = snapshot(db, repo=repo, sensitive=sensitive)
    page = render_snapshot(entries, sensitive=sensitive, head=head,
                           context=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise ValueError("dashboard output already exists; choose a new file") from None
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(page)
    except OSError:
        Path(output).unlink()
        raise
