"""Import one explicitly selected Codex CLI thread via read-only App Server RPCs."""

import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import tempfile
from uuid import UUID, uuid4

from .store import STAGES

SUPPORTED_VERSIONS = ("0.174.0", "0.177.4")
INTERACTIVE_SOURCES = ("cli", "vscode")
PAGE_BYTES = 8 * 1024 * 1024
TOTAL_BYTES = 64 * 1024 * 1024
TERMINAL = ("completed", "failed", "interrupted")


class ImportFailure(ValueError):
    """Only fixed, disclosure-safe diagnostics may reach the caller."""


def _require(condition, message="invalid App Server evidence"):
    if not condition:
        raise ImportFailure(message)


def _object(value):
    _require(isinstance(value, dict))
    return value


def _array(value):
    _require(isinstance(value, list))
    return value


def _key(*parts):
    return sha256(json.dumps(parts, ensure_ascii=True).encode("ascii")).digest()


def _timestamp(value):
    if value is None:
        return None
    _require(type(value) is int)
    try:
        return datetime.fromtimestamp(value, timezone.utc).isoformat()
    except (ValueError, OSError, OverflowError):
        raise ImportFailure("invalid turn timestamp") from None


def _scoped_path(project, value):
    _require(isinstance(value, str) and value and "\0" not in value)
    # Compare reported paths lexically. Never open a path from a tool payload.
    path = Path(os.path.normpath(project / value))
    _require(path.is_relative_to(project), "item refers outside the approved project")
    return path


def _turn(raw, session_id, project):
    raw = _object(raw)
    turn_id = raw.get("id")
    _require(isinstance(turn_id, str) and turn_id)
    _require(raw.get("itemsView", "full") == "full", "incomplete item view")
    state = raw.get("status")
    reported = state if state in (*TERMINAL, "inProgress") else None
    files, items, seen = {}, [], set()
    for ordinal, item in enumerate(_array(raw.get("items")), 1):
        kind = _object(item).get("type")
        _require(isinstance(kind, str) and kind)
        if kind not in ("commandExecution", "fileChange"):
            continue
        item_id = item.get("id")
        _require(isinstance(item_id, str) and item_id and item_id not in seen)
        seen.add(item_id)
        status = item.get("status")
        event = {"ordinal": ordinal, "lookup": _key(session_id, turn_id, item_id).hex(),
                 "status": status if status in ("completed", "failed", "declined", "inProgress") else None}
        if kind == "commandExecution":
            if item.get("cwd") is not None:
                _scoped_path(project, item["cwd"])
            code = item.get("exitCode")
            _require(code is None or type(code) is int and -(2**31) <= code < 2**31)
            event.update(item_type="command_execution", exit_code=code)
        else:
            changes = None
            if item.get("changes") is not None:
                changes = []
                for change in _array(item["changes"]):
                    path = _scoped_path(project, _object(change).get("path"))
                    operation = _object(change.get("kind"))
                    name = operation.get("type")
                    entry = {"file_alias": files.setdefault(path, len(files) + 1),
                             "kind": name if name in ("add", "delete", "update") else "unknown"}
                    # Both schemas use move_path. Keep the earlier importer's spelling
                    # for existing replays, without letting it mask another destination.
                    if "move_path" in operation and "movePath" in operation:
                        _require(operation["move_path"] == operation["movePath"],
                                 "conflicting move destinations")
                    move = operation.get("move_path", operation.get("movePath"))
                    if move is not None:
                        _require(name == "update", "unexpected move destination")
                        dest = _scoped_path(project, move)
                        entry["move_to_alias"] = files.setdefault(dest, len(files) + 1)
                    changes.append(entry)
            event.update(item_type="file_change", changes=changes)
        items.append(event)
    return {"key": _key(session_id, turn_id), "status": reported, "items": items,
            "started_at": _timestamp(raw.get("startedAt"))}


async def read_turns(call, session_id, project):
    meta = await call("thread/read", {"threadId": session_id, "includeTurns": False})
    thread = _object(meta.get("thread"))
    _require(thread.get("id") == session_id and thread.get("cwd") == str(project),
             "thread ID or project directory mismatch")
    source = thread.get("source")
    _require(source in INTERACTIVE_SOURCES, "expected an interactive CLI or VS Code thread")
    recorded_version = thread.get("cliVersion")
    _require(recorded_version in SUPPORTED_VERSIONS, "unsupported recorded CLI version")
    del meta, thread
    turns, seen, cursors = [], set(), set()
    params = {"threadId": session_id, "itemsView": "full", "sortDirection": "asc", "limit": 1}
    while True:
        page = await call("thread/turns/list", params)
        for raw in _array(page.get("data")):
            turn = _turn(raw, session_id, project)
            turn["cli_version"] = recorded_version
            turn["session_source"] = source
            _require(turn["key"] not in seen, "repeated turn in paginated history")
            seen.add(turn["key"])
            turns.append(turn)
        _require("nextCursor" in page, "missing pagination boundary")
        cursor = page["nextCursor"]
        if cursor is None:
            return turns
        _require(isinstance(cursor, str) and cursor and cursor not in cursors,
                 "invalid pagination cursor")
        cursors.add(cursor)
        params = {**params, "cursor": cursor}


class _Client:
    def __init__(self, process):
        self.process = process
        self.sequence = 0
        self.size = 0

    async def send(self, message):
        self.process.stdin.write(json.dumps(message).encode() + b"\n")
        await self.process.stdin.drain()

    async def call(self, method, params):
        self.sequence += 1
        await self.send({"method": method, "params": params, "id": self.sequence})
        while True:
            line = await self.process.stdout.readline()
            _require(line.endswith(b"\n"), "App Server closed its private pipe")
            self.size += len(line)
            _require(self.size <= TOTAL_BYTES, "session exceeds import size limit")
            message = _object(json.loads(line))
            if "method" in message and "id" not in message:
                continue  # Unsolicited notifications carry no import evidence.
            _require(type(message.get("id")) is int and message["id"] == self.sequence
                     and "method" not in message, "unexpected App Server response")
            _require("error" not in message, "App Server rejected " + method)
            return _object(message.get("result"))


def _installation():
    home = Path.home() / ".codex-personal"
    _require(os.environ.get("CODEX_HOME") == str(home) and home.is_dir()
             and home.resolve() == home and home.stat().st_uid == os.getuid(),
             "launch from the isolated personal Codex shell")
    _require(not os.path.lexists("/etc/codex/config.toml"), "machine-wide config present")
    # Use the personal npm installation and the OS tools only. No project executable
    # or caller-supplied endpoint, API key, debug logger or parent thread context.
    for directory in os.get_exec_path():
        base = Path(directory)
        if not (base in (Path("/usr/local/bin"), Path("/usr/bin"))
                or base.is_relative_to(Path.home() / ".nvm/versions/node") and base.name == "bin"):
            continue
        launcher = base / "codex"
        if launcher.is_file():
            package = launcher.resolve().parent.parent
            binary = (package / "node_modules/@openai/codex-linux-x64/vendor/"
                      "x86_64-unknown-linux-musl/bin/codex")
            if binary.is_file():
                manifest = _object(json.loads((binary.parent.parent / "codex-package.json").read_bytes()))
                if manifest.get("version") in SUPPORTED_VERSIONS:
                    return binary
    raise ImportFailure("expected a supported Linux x64 Codex npm installation: "
                        + " or ".join(SUPPORTED_VERSIONS))


async def _collect(session_id, project):
    binary = _installation()
    env = {k: os.environ[k] for k in ("HOME", "XDG_RUNTIME_DIR", "CODEX_HOME") if k in os.environ}
    env.update(PATH="/usr/bin:/bin", RUST_LOG="off", LANG="C.UTF-8", OTEL_SDK_DISABLED="true")
    with tempfile.TemporaryDirectory(prefix="aibb-stdio-", dir="/tmp") as cwd:
        proc = await asyncio.create_subprocess_exec(
            binary, "app-server", "--listen", "stdio://", "-c", "analytics.enabled=false",
            "-c", "feedback.enabled=false", "-c", "mcp_servers={}",
            "-c", "features={hooks=false,plugins=false,apps=false}", env=env, cwd=cwd,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=PAGE_BYTES, start_new_session=True)
        try:
            client = _Client(proc)
            await client.call("initialize", {"clientInfo": {"name": "aibb_import", "version": "1"},
                                             "capabilities": {}})
            await client.send({"method": "initialized"})
            return await read_turns(client.call, session_id, project)
        finally:
            proc.stdin.close()
            try:
                await asyncio.wait_for(proc.wait(), timeout=1)
            except asyncio.TimeoutError:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            # Drain remaining pipe bytes after stopping the producer (asyncio wait
            # alone can block if its reader paused on an oversized record).
            while await proc.stdout.read(65536):
                pass
            await proc.wait()


def _extends(old, new):
    """An unfinished turn may acquire evidence, never lose or contradict it."""
    if len(new) < len(old):
        return False
    for before, after in zip(old, new):
        for key, value in before.items():
            if value is None or after.get(key) == value:
                continue
            if key == "status" and value == "inProgress" and after.get(key) is not None:
                continue
            if key == "changes" and isinstance(after.get(key), list) and after[key][:len(value)] == value:
                continue
            return False
    return True


def _save_turns(db, session_id, stage, turns):
    _require(stage in STAGES, "invalid lifecycle stage")
    summary = []
    now = datetime.now(timezone.utc).isoformat()
    with db:
        db.execute("BEGIN IMMEDIATE")
        session_key = _key(session_id)
        if not turns:
            _require(db.execute("SELECT 1 FROM imported_turns JOIN imported_sessions "
                                "ON session_alias=alias WHERE lookup=?", (session_key,)).fetchone() is None,
                     "selected history lost previously imported turns")
            return summary
        source = turns[0]["session_source"]
        _require(source in INTERACTIVE_SOURCES and all(t["session_source"] == source for t in turns),
                 "invalid interactive session source")
        db.execute("INSERT INTO imported_sessions(lookup, session_source) VALUES (?, ?) "
                   "ON CONFLICT(lookup) DO NOTHING", (session_key, source))
        alias, previous = db.execute("SELECT alias, session_source FROM imported_sessions WHERE lookup=?",
                                     (session_key,)).fetchone()
        # Version 6 required "cli" but did not persist it. Confirm it on replay.
        _require(source == (previous if previous is not None else "cli"),
                 "session source conflicts with prior import")
        if previous is None:
            db.execute("UPDATE imported_sessions SET session_source=? WHERE alias=?", (source, alias))
        count, = db.execute("SELECT count(*) FROM imported_turns WHERE session_alias=?", (alias,)).fetchone()
        _require(count <= len(turns), "selected history lost previously imported turns")
        for position, turn in enumerate(turns, 1):
            old = db.execute("SELECT t.*, r.state, r.stage, r.started_at FROM imported_turns t "
                             "JOIN runs r ON r.id=t.run_id WHERE session_alias=? AND position=?",
                             (alias, position)).fetchone()
            status = turn["status"]
            state = status if status in TERMINAL else "incomplete"
            items = json.dumps(turn["items"], separators=(",", ":"))
            if old:
                _require(old["cli_version"] == turn["cli_version"],
                         "recorded CLI version conflicts with prior import")
                _require(old["turn_key"] == turn["key"] and old["stage"] == stage,
                         "turn order or selected stage conflicts with prior import")
                run_id = old["run_id"]
                action = "unchanged"
                if (old["reported_status"], old["items"], old["started_at"]) != (status, items, turn["started_at"]):
                    _require(old["state"] == "incomplete"
                             and (old["started_at"] is None or old["started_at"] == turn["started_at"])
                             and (old["reported_status"] is None or status is not None)
                             and _extends(json.loads(old["items"]), turn["items"]),
                             "snapshot conflicts with previously imported evidence")
                    db.execute("UPDATE runs SET started_at=?, state=? WHERE id=?",
                               (turn["started_at"], state, run_id))
                    db.execute("UPDATE imported_turns SET reported_status=?, items=?, imported_at=? "
                               "WHERE run_id=?", (status, items, now, run_id))
                    action = "updated"
            else:
                run_id = str(uuid4())
                db.execute("INSERT INTO runs VALUES (?, ?, 'imported_interactive', ?, ?)",
                           (run_id, turn["started_at"], stage, state))
                db.execute("INSERT INTO imported_turns VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (run_id, alias, turn["key"], position, now, status, items, turn["cli_version"]))
                action = "added"
            summary.append({"turn": position, "run_id": run_id, "state": state, "result": action})
    return summary


def import_session(db, session_id, expected_project, stage):
    try:
        selected = str(UUID(session_id))
    except ValueError:
        raise ImportFailure("expected an explicitly selected session UUID") from None
    try:
        project = Path(expected_project).resolve(strict=True)
        _require(project.is_dir(), "expected an existing project directory")
        turns = asyncio.run(asyncio.wait_for(_collect(selected, project), timeout=120))
    except ImportFailure:
        raise
    except (ValueError, TypeError, OSError, RecursionError, RuntimeError, asyncio.TimeoutError):
        raise ImportFailure("could not read a complete bounded App Server snapshot") from None
    return _save_turns(db, selected, stage, turns)
