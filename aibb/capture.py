"""Normalize a single synthetic Codex JSONL stream before SQLite persistence."""

import json

from . import store


class MalformedStream(ValueError):
    """A stream record could not be processed safely."""


def _alias(aliases, value):
    # Use the Day 2 probe's per-stream integer aliases.
    if isinstance(value, str) and value:
        return aliases.setdefault(value, len(aliases) + 1)
    return None


def _normalize(event, threads, items):
    if not isinstance(event, dict) or not isinstance(event.get("type"), str) or not event["type"]:
        raise ValueError
    kind = event["type"]
    if kind == "thread.started":
        alias = _alias(threads, event.get("thread_id"))
        if alias is None:
            raise ValueError
        return kind, {"alias": alias}
    if kind in ("item.started", "item.updated", "item.completed"):
        item = event.get("item")
        if not isinstance(item, dict) or not isinstance(item.get("type"), str) or not item["type"]:
            raise ValueError
        alias = _alias(items, item.get("id"))
        if alias is None:
            raise ValueError
        item_type = item["type"] if item["type"] in store.ITEMS else "other"
        fields = {"alias": alias, "item_type": item_type}
        if item_type != "other":
            status = item.get("status")
            if status in store.STATUSES:
                fields["status"] = status
        if item_type == "command_execution":
            code = item.get("exit_code")
            if type(code) is int and -(2**31) <= code < 2**31:
                fields["exit_code"] = code
        return kind, fields
    return (kind if kind in store.KINDS else "other"), {}


def ingest_synthetic(db, run_id, lines):
    """Replay from the first record into a synthetic run. Return the stream outcome."""
    run = db.execute("SELECT source FROM runs WHERE id = ?", (run_id,)).fetchone()
    if run is None or run["source"] != "synthetic":
        raise ValueError("expected an existing synthetic run")
    threads, items = {}, {}
    for ordinal, line in enumerate(lines, 1):
        try:
            if line[-1:] not in (b"\n", "\n"):
                raise ValueError
            kind, fields = _normalize(json.loads(line), threads, items)
        except (ValueError, RecursionError):
            raise MalformedStream(f"malformed JSONL record at line {ordinal}") from None
        store.append_event(db, run_id, ordinal, kind, **fields)
        if kind in store.TERMINAL:
            return store.TERMINAL[kind]
    return "incomplete"
