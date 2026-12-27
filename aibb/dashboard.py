"""Render a private, offline snapshot of recorder evidence."""

from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from html import escape
import os
import sqlite3
from pathlib import Path

from . import behavior, change, release, revision, store, verification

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
        messages = {
            "omitted": "Revisions linked. Diff omitted for privacy.",
            "no_association": "No revision pair linked. Committed changes are unknown.",
            "unavailable": "The committed diff could not be read at export.",
        }
        return f'<p class="muted">{messages[diff["status"]]}</p>'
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
    files = []
    for item in diff["files"]:
        counts = ("Binary" if item["additions"] is None else
                  f'<span class="plus">+{item["additions"]}</span> <span class="minus">−{item["deletions"]}</span>')
        files.append(f'<li>{code(item["path"])} <span>{counts}</span></li>')
    inventory = '<ul class="files">' + "".join(files) + "</ul>"
    if len(files) > 3:
        inventory = f'<details><summary>{len(files)} files changed</summary>{inventory}</details>'
    return (inventory + '<details class="entry"><summary>View committed diff</summary>'
            '<pre class="patch" tabindex="0">' + "\n".join(lines) + "</pre></details>")


def attempts_html(attempts):
    if not attempts:
        return '<p class="muted">Missing · no attempts recorded for this run.</p>'
    cards = []
    for attempt in reversed(attempts):
        started = safe(attempt["started_at"])
        finished = safe(attempt["finished_at"] or "Unknown")
        cards.append(f"""
<details class="entry"><summary>{'File integrity' if attempt['check_name'] == verification.CHECK else 'Software behavior'}
{badge(attempt['outcome'])} <small>{label(attempt['reason'])}</small></summary>
<dl><dt>Check</dt><dd>{code(attempt['check_name'])}</dd><dt>Tested revision</dt><dd>{code(attempt['target_commit'])}</dd>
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
<details class="entry"><summary>{badge(entry['decision'])} {label(entry['source'])}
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
    return ('<article><h3>Codex-reported activity</h3>'
            f'<p>Turn status {label(turn["reported_status"] or "unknown")}</p>'
            f"<p><strong>{escape(_activity_summary(turn['items']))}</strong></p>"
            '<p class="muted">Reported operations do not establish committed changes or test results.</p>'
            f'<details class="entry"><summary>Activity details ({_count(len(rows), "item")})</summary>'
            f'<p class="muted">Codex {safe(turn["cli_version"])} · '
            f"Source {label(turn.get('session_source') or 'unknown')} · "
            f"Session {turn['session_alias']} · Turn {turn['position']} · "
            f"Imported {safe(turn['imported_at'])}</p>"
            + ("<ul>" + "".join(rows) + "</ul>" if rows else "")
            + "</details></article>")


REASONS = {
    "no_attempt": "No behavior check recorded in this scope.",
    "definition_changed": "The test definition changed.",
    "revision_or_definition_changed": "The revision or test definition differs.",
    "input_changed": "The committed test input changed.",
    "input_unavailable": "Synthetic clamp fixture unavailable. It may be absent from this revision or unreadable in the repository.",
    "attempt_input_unavailable": "The attempt lacks an input fingerprint.",
    "input_not_reviewed": "This input is outside the reviewed fixtures.",
    "repository_not_supplied": "No repository was supplied at export.",
    "no_associated_revision": "No revision is linked to this run.",
    "runner_error": "The test runner encountered an error.",
    "pending": "No completed result was recorded.",
    "signal": "A signal stopped the check.",
    "timeout": "The check timed out.",
    "zero_tests": "No tests ran.",
    "interrupted": "The check was interrupted.",
    "assertion_failed": "The test result differed from the expected behavior.",
    "behavior_matched": "The reviewed fixture met the test expectations.",
}


def explanation(reason):
    return REASONS.get(reason, label(reason))


def revision_html(pair):
    base, target = pair["base_commit"], pair["target_commit"]
    width = 9
    while base != target and base[:width] == target[:width]:
        width += 1
    return f"""<details class="revision"><summary>Base {code(base[:width])} → Target {code(target[:width])}</summary>
<dl><dt>Full base</dt><dd>{code(base)}</dd><dt>Full target</dt><dd>{code(target)}</dd></dl></details>"""


def request_html(request, sensitive):
    if not request:
        return '<p class="muted">No approved request recorded.</p>'
    if not sensitive:
        return '<p>Approved request recorded. Text omitted for privacy.</p>'
    return f'<pre class="excerpt">{safe(request["excerpt"])}</pre>'


def panel(run, report, current, head, sensitive, index):
    pair = report["revision"]
    if pair:
        target = pair["target_commit"]
        context = ("Target matches export-time HEAD" if target == head else
                   "Historical revision · HEAD had advanced or differed" if head else
                   "Recorded revision" if head is None else "Repository HEAD unavailable")
        revisions = revision_html(pair)
    else:
        context, revisions = "Missing Git revision association", ""
    history = report["verification_history"]
    history_html = attempts_html(history)
    if history:
        counts = Counter(a["outcome"] for a in history)
        interrupted = sum(a["reason"] == "interrupted" for a in history)
        totals = " · ".join(f"{n} {label(status)}" for status, n in counts.items())
        if interrupted:
            totals += f" (including {interrupted} interrupted)"
        history_html = f'<details class="entry"><summary>{totals}</summary>{history_html}</details>'
    integrity = ("Historical only. Use verify-test with the original path and expected digest."
                 if any(a["check_name"] == verification.CHECK for a in history)
                 else "No file integrity attempt recorded for this run.")
    applicable = (f'<details><summary>Matching attempt</summary>{code(current["attempt_id"])}</details>'
                  if current.get("attempt_id") else "")
    return f"""
<section id="run-{index}" class="run" aria-label="Run {index}">
<header class="run-header"><h2>Run {index:02d} · {label(run['stage'])}</h2>
<div>{badge(run['source'])} {badge(run['state'])}</div></header>
{revisions}<details><summary>Run details</summary><p>{context}</p>
<p>{code(run['id'])} · {safe(run['started_at'] or 'Start time unknown')}</p></details>
<div class="comparison"><article><h3>Requested work</h3>{request_html(report['request'], sensitive)}
{'<small>Developer-confirmed</small>' if report['request'] else ''}</article>
<article><h3>Committed changes</h3>{patch_html(report['diff'])}</article></div>
<div class="comparison"><article><h3>Independent checks</h3>
<p>Synthetic clamp behavior {badge(current['status'])}</p><p>{explanation(current['reason'])}</p>
<small>Reviewed synthetic fixtures only · Target lookup across all runs</small>{applicable}
<p class="entry"><strong>File integrity</strong> · {integrity}</p></article>
<article><h3>Human review</h3>{reviews_html(report, sensitive)}</article></div>
{imported_html(run.get('interactive_turn'))}
<article><h3>Recorded attempts · {len(history)}</h3>
<p class="muted">History for this run only. Each result belongs to its tested revision and definition.</p>
{history_html}</article></section>"""


def _file_outcomes(attempts):
    """Count only the latest recorded outcome per definition, as marked by release assessment."""
    return Counter(a["outcome"] for a in attempts if not a["superseded"])


def _release_check(check, title):
    attempts = check["attempts"]
    rows = []
    for attempt in attempts:
        detail = " · Superseded" if attempt.get("superseded") else ""
        if attempt["id"] == check.get("attempt_id"):
            detail += " · Used for this assessment"
        if attempt.get("mismatch"):
            detail += " · " + explanation(attempt["mismatch"])
        rows.append(f'<p class="entry">{badge(attempt["relevance"])} {label(attempt["outcome"])} · '
                    f'{label(attempt["reason"])}{detail}</p><small>Tested revision {code(attempt["target_commit"])}'
                    f'<br>Attempt {code(attempt["id"])}</small>')
    if check["check_name"] == behavior.CHECK:
        message = f'<p>{explanation(check["reason"])}</p><small>Reviewed synthetic fixtures only</small>'
    elif attempts:
        outcomes = _file_outcomes(attempts)
        names = {"passed": "Digest matched", "failed": "Digest mismatch"}
        counts = " · ".join(f'{names.get(key, label(key))} ({count})' for key, count in outcomes.items())
        if outcomes == {"passed": 1}:
            counts = "The file matched its expected fingerprint when checked."
        message = f'<p>{counts}</p><small>Current integrity is unconfirmed.</small>'
    else:
        message = "<p>No committed file check recorded.</p>"
    scope = ("An applicable result matches the selected target, test definition and committed input."
             if check["check_name"] == behavior.CHECK else
             "The summary shows the latest result for each distinct file check definition.")
    details = (f'<details class="entry"><summary>Check details ({len(rows)})</summary>'
               f'{code(check["check_name"])}<small>{scope}</small>{"".join(rows)}</details>')
    outcome = badge(check["status"]) if attempts else "No recorded attempt"
    return f'<article><h3>{title}</h3>{outcome}{message}{details}</article>'


def _release_review(review, total, report):
    result = f'<h3>Human review</h3>{badge(review["status"])}'
    if not review["history"]:
        return f"<article>{result}<p>No linked decision for this change.</p></article>"
    latest = review["history"][-1]
    result += f'<p>Covers {len(latest["run_ids"])} of {_count(total, "linked run")}.</p>'
    if report:
        reason = next(r["reason"] for r in report["reviews"] if r["id"] == latest["id"])
        result += f'<details><summary>Reviewer’s reason</summary><p class="excerpt">{safe(reason)}</p></details>'
    else:
        result += "<small>Reason omitted for privacy.</small>"
    if review["superseded_attempt_ids"]:
        result += ('<p class="warning">Outdated citation. A later attempt or a change in test '
                   'definition or input can invalidate the reference.</p>')
    if review["missing_attempt_ids"]:
        result += '<p class="warning">Supporting attempts missing.</p>'
    elif not latest["attempt_ids"]:
        result += ("<p>No run-level attempts cited.</p>" if review["status"] == "approved"
                   else "<p>Supporting attempts missing from review citations.</p>")
    result += (f'<details class="entry"><summary>Review details</summary>Review {code(latest["id"])}'
               f'<p>Cited attempts · {code(", ".join(latest["attempt_ids"]) or "None")}</p>')
    for key, title in (("superseded_attempt_ids", "Superseded"), ("missing_attempt_ids", "Missing")):
        if review[key]:
            result += f"<p>{title} · {code(', '.join(review[key]))}</p>"
    return f"<article>{result}</details></article>"


def _linked_runs(summary):
    history = summary["review"]["history"]
    covered = set(history[-1]["run_ids"]) if history else set()
    links = []
    for run in summary["runs"]:
        index = run["timeline_index"]
        request = "Approved request" if run["approved_request"] else "Missing request"
        coverage = "In latest review" if run["id"] in covered else "No coverage in latest review"
        activity = ""
        if "codex_activity" in run:
            activity = f"<br>Codex-reported · {safe(run['codex_activity'])}"
        links.append(f'<p><a href="#run-{index}">Run {index:02d}</a>'
                     f" · {label(run['source'])} · {label(run['state'])} · {request} · {coverage}{activity}</p>")
    prior = summary["prior"]
    comparison = ""
    if prior:
        rows = [f"<p>{code(a['check_name'])} · {label(a['outcome'])} · {label(a['reason'])} · "
                f"{code(a['id'])}</p>" for a in prior["attempts"]]
        rows.extend(f"<p>Review · {label(r['decision'])} · {code(r['id'])}</p>" for r in prior["reviews"])
        comparison = (f'<details class="entry"><summary>Previous revision {badge(prior["relevance"])}'
                      f' · {label(prior["reason"])}</summary><p>{code(prior["run_id"])}</p>'
                      f'{revision_html(prior)}' + "".join(rows) + "</details>")
    links_html = (f'<details class="linked"><summary>Linked runs ({len(links)})</summary>'
                  f'{"".join(links)}</details>' if links else "")
    return links_html + comparison


# The exported gaps are prose. Keep unknown recommendations intact and in source order.
def _action(gap):
    if gap.startswith(("Missing activity.", "Investigate the recorded digest mismatch", "Resolve the rejection")):
        return 0, gap
    if gap.startswith(("Address requested changes", "Investigate failed runs", "Inspect interrupted")):
        return 1, gap
    if gap.startswith(("Supply the reviewed committed input", "Restore the committed input", "Refresh stale")):
        return 1, gap
    if gap.startswith("Missing file integrity evidence."):
        return 2, "Check the intended committed file against its expected fingerprint using blob-sha256."
    if gap.startswith("Missing behavior evidence."):
        return 2, ("For project code, check the separate regression report for this target. "
                   "Use the built-in behavior test only on reviewed synthetic fixtures.")
    if gap.startswith("Prior evidence is stale."):
        return 3, "The previous target differs. Confirm checks and review for this pair independently."
    if gap.startswith("Review cites superseded"):
        return 2, "Reassess the outdated review citations against the applicable checks."
    return 3, gap


def _release_requests(summary, reports):
    runs = summary["runs"]
    count = summary["approved_requests"]
    if not runs:
        return "<p>No linked runs. Request evidence is missing.</p>"
    if not count:
        return request_html(None, False)
    coverage = f'<p>Approved requests recorded for {count} of {_count(len(runs), "linked run")}.</p>'
    if not reports:
        return coverage + "<small>Request text omitted for privacy.</small>"
    excerpts = [f'<small>Run {run["timeline_index"]:02d} · Developer-confirmed</small>'
                + request_html(report["request"], True)
                for run, report in zip(runs, reports, strict=True) if report["request"]]
    result = excerpts[0] + (coverage if count < len(runs) else "")
    if count > 1:
        result += (f'<details class="entry"><summary>More requests ({count - 1})</summary>'
                   + "".join(excerpts[1:]) + "</details>")
    return result


def _overview(summary):
    """Explain the assessed result without ranking or reclassifying attempts."""
    if not summary["runs"]:
        return "Evidence missing", "No runs are linked to this change. Other revisions cannot establish its results."

    check = summary["behavior"]
    status = check["status"]
    review = summary["review"]
    decision = review["status"]
    heading = "Additional run-level evidence"
    if decision == "rejected":
        heading = "Change rejected"
    elif decision == "changes_requested":
        heading = "Changes needed"
    elif status == "failed":
        heading = "Behavior test failed"
    elif status == "passed":
        heading = "Synthetic test passed"

    findings = [{
        "passed": "The synthetic behavior test passed for this revision.",
        "failed": "The synthetic behavior test failed for this revision.",
        "missing": "No behavior test is recorded for the synthetic clamp fixture.",
        "stale": "The recorded behavior test no longer applies.",
        "incomplete": "The behavior test did not finish.",
        "unverified": "The behavior result could not be verified.",
        "historical": "Only past behavior results are available.",
    }[status]]
    prior = summary["prior"]
    if prior and any(a["check_name"] == behavior.CHECK and a["outcome"] == "passed"
                     for a in prior["attempts"]):
        findings.append("The prior revision’s pass does not apply here.")
    elif any(a["id"] != check.get("attempt_id") for a in check["attempts"]):
        findings.append("Other recorded attempts do not determine this result.")
    files = _file_outcomes(summary["integrity"]["attempts"])
    if "failed" in files:
        findings.append("A recorded file check found a mismatch.")
    elif "incomplete" in files:
        findings.append("A file check did not finish. Current integrity is unconfirmed.")
    elif "unverified" in files:
        findings.append("A file check could not verify the committed contents.")
    elif "passed" in files:
        findings.append("A separate file check matched the expected contents at the time.")
    elif not files:
        findings.append("No file check is recorded.")
    else:
        findings.append("Past file checks leave current integrity unconfirmed.")

    if decision == "approved":
        covered = len(review["history"][-1]["run_ids"])
        findings.append(f'Approval covers {covered} of {_count(len(summary["runs"]), "linked run")}.')
    else:
        findings.append({
            "missing": "No review is linked to this change.",
            "changes_requested": "The reviewer requested changes.",
            "rejected": "The reviewer rejected this change.",
        }[decision])
    return heading, " ".join(findings)


def _recommendations(summary):
    heading, overview = _overview(summary)
    gaps = summary["gaps"]
    history = summary["review"]["history"]
    if history and not history[-1]["attempt_ids"]:
        gaps = [g for g in gaps if not g.startswith("Review support is missing.")]
    if "gate" in summary:
        gaps = [g for g in gaps if not g.startswith(("Missing behavior evidence.", "Missing file integrity evidence."))]
    action = None
    if summary["behavior"]["status"] == "failed":
        action = "Investigate the failed behavior test and fix the issue."
        gaps = [g for g in gaps if not g.startswith("Investigate the behavioral failure")]
        if summary["review"]["status"] == "changes_requested":
            action += " Address the feedback, rerun the test and request another review."
            gaps = [g for g in gaps if not g.startswith("Address requested changes")]
        else:
            action += " Rerun the test."
    actions = sorted(map(_action, gaps), key=lambda item: item[0])
    if action is None:
        action = actions.pop(0)[1] if actions else (
            "Run a fresh gate before deciding whether to release." if "gate" in summary
            else "Review the separate repository regression results.")
    link = remaining = ""
    if actions:
        link = f'<a href="#gaps">{_count(len(actions), "more action")} ↓</a>'
        items = "".join(f"<li>{safe(gap)}</li>" for _, gap in actions)
        remaining = (f'<article id="gaps"><h3>Other evidence gaps and actions</h3>'
                     f'<ol start="2">{items}</ol></article>')
    lead = (f'<aside><div><strong>{safe(heading)}</strong><p>{safe(overview)}</p>'
            f'<p><b>Next step</b> · {safe(action)}</p></div>{link}</aside>')
    return lead, remaining


def _historical_gate(gate):
    if gate is None:
        return ""
    verification = gate.get("verification")
    regression = label(gate["repository_regression"])
    privacy = "Not reported"
    fingerprints = f'Policy SHA-256 {code(gate["policy_sha256"])}'
    if verification:
        regression += f' · {verification["tests_run"]} tests run'
        privacy = f'{label(verification["privacy"])} · {verification["privacy_passed"]}/4 passed'
        fingerprints += f'<br>Verification definition SHA-256 {code(verification["definition_sha256"])}'
    findings = ", ".join(label(item) for item in gate["finding_codes"])
    return f"""
<article aria-label="Historical release gate">
<h3>Recorded release gate · {badge(gate["status"])}</h3>
<p>User-supplied historical gate report. Origin not independently authenticated.
Current release readiness was not evaluated by this export. A historical PASS cannot satisfy a future gate.</p>
{revision_html(gate)}
<p>Repository regression · {regression}<br>Privacy checks · {privacy}<br>
Human review at check time · {label(gate.get("human_review", "not_reported"))}<br>
Policy identity at check time · {label(gate["policy_identity"])}<br>
Final consistency · {label(gate["final_consistency"])}</p>
{f"<p>Findings · {findings}</p>" if findings else ""}
<details><summary>Fingerprints</summary>{fingerprints}</details>
<small>Run-level evidence and the latest stored review appear separately below.</small>
</article>"""


def release_html(summary, *, entries=(), sensitive=False):
    if summary is None:
        return ""
    runs = summary["runs"]
    total = len(runs)
    scope = ["Exact revision pair", _count(total, "linked run")]
    for group in ("by_source", "by_state"):
        scope.extend(f"{count} {label(key)}" for key, count in sorted(summary[group].items()))
    scope.append(_count(summary["unrelated_runs"], "unrelated run") + " excluded")
    linked = [entries[r["timeline_index"] - 1] for r in runs] if entries else []
    # File aliases are turn-local. Only command counts can be combined across runs.
    commands = [item for entry in linked
                for item in entry["run"].get("interactive_turn", {}).get("items", [])
                if item["item_type"] == "command_execution"]
    activity = (f'<p class="muted">Codex-reported activity · {safe(_activity_summary(commands))}</p>'
                if commands else "")
    # Each linked report contains the same revision pair and its full review history.
    reports = [entry["change_report"] for entry in linked] if sensitive else []
    report = reports[0] if reports else None
    requests = _release_requests(summary, reports)
    changes = (patch_html(report["diff"] if report else {"status": "omitted"}) if runs else
               "<p>No run linked to this pair. The diff is unavailable.</p>")
    lead, remaining = _recommendations(summary)
    return f"""
<section class="release" aria-label="Release Evidence Summary">
<div class="run-header"><h2>Release Evidence Summary</h2>{revision_html(summary)}</div>
<p class="muted">{' · '.join(scope)}</p>{activity}
{_historical_gate(summary.get("gate"))}
{lead}
<div class="comparison"><article><h3>Requested work</h3>{requests}</article>
<article><h3>Committed changes</h3>{changes}</article></div>
<div class="findings">{_release_check(summary['behavior'], 'Synthetic clamp behavior')}
{_release_check(summary['integrity'], 'File integrity')}
{_release_review(summary['review'], total, report)}</div>
<p class="note">Repository regression and run-level attempts are assessed separately. These findings do not guarantee release safety.</p>
{remaining}
<div class="sources">{_linked_runs(summary)}</div>
</section>"""


def snapshot(db, *, repo=None, sensitive=False):
    """Collect the allowlisted report data from one SQLite read snapshot."""
    return export_snapshot(db, repo=repo, sensitive=sensitive)[0]


def export_snapshot(db, *, repo=None, sensitive=False, release_pair=None, prior_run=None, gate_files=None):
    """Collect timeline and optional release assessment from the same SQLite copy."""
    if gate_files is not None:
        from . import gate_report
        if repo is None or release_pair is None:
            raise ValueError("historical gate evidence requires a repository and release pair")
        historical = gate_report.load(*gate_files, release_pair)
    with closing(sqlite3.connect(":memory:")) as copy:
        db.backup(copy)
        copy.row_factory = sqlite3.Row
        entries = _collect(copy, repo, sensitive)
        if release_pair is None:
            return entries, None
        summary = release.assess(copy, entries, repo, release_pair, prior_run)
        if gate_files is not None:
            summary["gate"] = historical
        for run in summary["runs"]:
            turn = entries[run["timeline_index"] - 1]["run"].get("interactive_turn")
            if turn:
                run["codex_activity"] = _activity_summary(turn["items"])
        return entries, summary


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


def render_snapshot(entries, *, summary=None, sensitive=False, head=None, context="Portable evidence pack"):
    timeline, panels = [], []
    for index, entry in enumerate(entries, 1):
        run = entry["run"]
        report = entry["change_report"]
        current = entry["behavior_applicability"]
        pair = report["revision"]
        short = code(pair["target_commit"][:9]) if pair else "Revision missing"
        timeline.append(f'<a href="#run-{index}"><strong>Run {index:02d}</strong>'
                        f'<span>{short}</span>{badge(run["state"])}</a>')
        panels.append(panel(run, report, current, head, sensitive, index))
    reports = [entry["change_report"] for entry in entries]
    counts = (len(entries),
              len({r["revision"]["target_commit"] for r in reports if r["revision"]}),
              sum(len(r["verification_history"]) for r in reports),
              len({review["id"] for r in reports for review in r["reviews"]}))
    metrics = "".join(f"<span><strong>{count}</strong> {title}</span>"
                      for count, title in zip(counts, ("Recorded runs", "Target revisions",
                                                      "Verification attempts", "Human reviews")))
    content = "".join(panels) or '<article><h2>No runs recorded</h2><p>Record a run to populate the timeline.</p></article>'
    disclosure = "Sensitive content included" if sensitive else "Sensitive content omitted"
    return TEMPLATE.read_text(encoding="utf-8").replace("<!-- SNAPSHOT -->", f"""
<header class="top"><h1 class="brand"><span class="mark" aria-hidden="true">AI</span> AI Black Box</h1>
<div class="snapshot">{disclosure} · <span>{escape(context)}</span></div></header>
{release_html(summary, entries=entries, sensitive=sensitive)}<section class="history"><h2>Development timeline</h2>
<p class="muted">All runs in this export. Behavior checks here can come from any run with the same target, even with a different base.</p>
<div class="metrics">{metrics}</div>
<div class="workspace"><nav aria-label="Development timeline">
{''.join(timeline)}</nav><div class="panels">{content}</div></div></section>""")


def generate(db, output, *, repo=None, sensitive=False, release_pair=None, prior_run=None, gate_files=None):
    """Read stored evidence and create a new owner-only HTML file."""
    head = None
    if repo is not None:
        try:
            head = revision._commit(revision.worktree_root(repo, timeout=15), "HEAD", timeout=15)
        except ValueError:
            head = ""
    entries, summary = export_snapshot(db, repo=repo, sensitive=sensitive,
                                       release_pair=release_pair, prior_run=prior_run, gate_files=gate_files)
    page = render_snapshot(entries, sensitive=sensitive, head=head, summary=summary,
                           context=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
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
