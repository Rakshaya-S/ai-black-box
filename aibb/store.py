"""SQLite storage for normalized single-turn evidence. Inputs contain no raw JSONL."""

import json
import os
import re
import sqlite3
import stat
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

STAGES = ("understand", "plan", "build", "test", "review", "document", "ship", "automate")
KINDS = ("thread.started", "turn.started", "item.started", "item.updated",
         "item.completed", "turn.completed", "turn.failed", "error", "other")
ITEMS = ("command_execution", "file_change", "other")
STATUSES = ("in_progress", "completed", "failed", "declined")
TERMINAL = {"turn.completed": "completed", "turn.failed": "failed"}

# Original v1 definition, used when migrating older stores.
RUN_SCHEMA = """
CREATE TABLE runs (
    id TEXT PRIMARY KEY NOT NULL,
    started_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source = 'synthetic'),
    stage TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('incomplete', 'completed', 'failed'))
)
"""
EVENT_SCHEMA = """
CREATE TABLE events (
    run_id TEXT NOT NULL REFERENCES runs(id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 1),
    kind TEXT NOT NULL,
    alias INTEGER,
    item_type TEXT,
    status TEXT,
    exit_code INTEGER,
    PRIMARY KEY (run_id, ordinal)
)
"""


REVISION_SCHEMA = """
CREATE TABLE revision_associations (
    run_id TEXT PRIMARY KEY NOT NULL REFERENCES runs(id),
    base_commit TEXT NOT NULL,
    target_commit TEXT NOT NULL,
    observed_head TEXT NOT NULL,
    worktree_dirty INTEGER NOT NULL CHECK (worktree_dirty IN (0, 1)),
    observed_at TEXT NOT NULL
)
"""


ATTEMPT_SCHEMA = """
CREATE TABLE test_attempts (
    id TEXT PRIMARY KEY NOT NULL,
    run_id TEXT NOT NULL REFERENCES revision_associations(run_id),
    target_commit TEXT NOT NULL,
    check_name TEXT NOT NULL,
    definition_sha256 TEXT NOT NULL,
    input_sha256 TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    outcome TEXT NOT NULL CHECK (outcome IN ('passed','failed','incomplete','unverified')),
    reason TEXT NOT NULL,
    exit_code INTEGER
)
"""


REVIEW_SCHEMA = (
    """
    CREATE TABLE reviews (
        id TEXT PRIMARY KEY NOT NULL,
        base_commit TEXT NOT NULL,
        target_commit TEXT NOT NULL,
        decision TEXT NOT NULL CHECK (decision IN ('approved','changes_requested','rejected')),
        reason TEXT NOT NULL,
        recorded_at TEXT NOT NULL,
        source TEXT NOT NULL CHECK (source = 'developer_confirmed')
    )
    """,
    """
    CREATE TABLE review_runs (
        review_id TEXT NOT NULL REFERENCES reviews(id),
        run_id TEXT NOT NULL REFERENCES revision_associations(run_id),
        PRIMARY KEY (review_id, run_id)
    )
    """,
    """
    CREATE TABLE review_attempts (
        review_id TEXT NOT NULL REFERENCES reviews(id),
        attempt_id TEXT NOT NULL REFERENCES test_attempts(id),
        PRIMARY KEY (review_id, attempt_id)
    )
    """,
)

REQUEST_SCHEMA = """
CREATE TABLE approved_requests (
    run_id TEXT PRIMARY KEY NOT NULL REFERENCES runs(id),
    excerpt TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source = 'developer_confirmed')
)
"""


# NULL preserves the absence of recorded source metadata in version 6.
SESSION_SOURCE_COLUMN = "session_source TEXT CHECK(session_source IN ('cli', 'vscode'))"


def _migrate_imports(db):
    # SQLite requires a table rebuild to widen the original CHECK constraints.
    db.execute("""CREATE TABLE runs_next (
        id TEXT PRIMARY KEY NOT NULL, started_at TEXT,
        source TEXT NOT NULL CHECK(source IN ('synthetic', 'imported_interactive')),
        stage TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('incomplete','completed','failed','interrupted'))
    )""")
    db.execute("INSERT INTO runs_next SELECT id, started_at, source, stage, state FROM runs")
    db.execute("DROP TABLE runs")
    db.execute("ALTER TABLE runs_next RENAME TO runs")
    db.execute(f"""CREATE TABLE IF NOT EXISTS imported_sessions (
        alias INTEGER PRIMARY KEY, lookup BLOB NOT NULL UNIQUE, {SESSION_SOURCE_COLUMN}
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS imported_turns (
        run_id TEXT PRIMARY KEY NOT NULL REFERENCES runs(id),
        session_alias INTEGER NOT NULL REFERENCES imported_sessions(alias),
        turn_key BLOB NOT NULL, position INTEGER NOT NULL,
        imported_at TEXT NOT NULL, reported_status TEXT, items TEXT NOT NULL,
        cli_version TEXT NOT NULL,
        UNIQUE(session_alias, turn_key), UNIQUE(session_alias, position)
    )""")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("invalid recorder reference during migration")


def interactive_turn(db, run_id):
    row = db.execute("SELECT session_alias, position, imported_at, reported_status, items, cli_version, "
                     "session_source FROM imported_turns JOIN imported_sessions ON session_alias=alias "
                     "WHERE run_id = ?", (run_id,)).fetchone()
    if row is None:
        return None
    turn = dict(row)
    turn["items"] = json.loads(turn["items"])
    for item in turn["items"]:
        del item["lookup"]
    return turn


def is_commit_oid(value):
    return re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", value) is not None


@contextmanager
def read_store(directory):
    """Read one existing recorder snapshot without initialization or migration."""
    directory = Path(directory)
    path = directory / "evidence.sqlite3"
    try:
        parent = directory.lstat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
            raise ValueError("store_unsafe")
        info = path.lstat()
    except FileNotFoundError:
        raise ValueError("store_missing") from None
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError("store_unsafe")
    # SQLite can create shared-memory files even with mode=ro in WAL mode.
    # Support the recorder's rollback-journal format only. Keep SQLite locking.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("store_unsafe")
        header = stream.read(20)
    if not header.startswith(b"SQLite format 3\0") or len(header) != 20:
        raise ValueError("store_invalid")
    if header[18:20] != b"\x01\x01":
        raise ValueError("store_unsupported")
    uri = path.absolute().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema = OFF")
        db.execute("PRAGMA query_only = ON")
        db.execute("BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] != 7:
            raise ValueError("store_unsupported")
        if not os.path.samestat(info, path.lstat()):
            raise ValueError("store_unsafe")
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = {"runs", "events", "revision_associations", "test_attempts", "reviews",
                    "review_runs", "review_attempts", "approved_requests", "imported_sessions",
                    "imported_turns"}
        if (not expected <= tables or db.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok"
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("store_invalid")
        yield db


@contextmanager
def open_store(directory):
    """Open recorder-owned state in a private directory and initialize it once."""
    directory = Path(directory)
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("state directory must be owner-only")
    path = directory / "evidence.sqlite3"
    # Create the file privately before SQLite opens it.
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError("unsafe state file")
    finally:
        os.close(fd)

    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = OFF")  # Rebuild the v5 parent table atomically.
        with db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                    raise ValueError("unrecognized database")
                db.execute(RUN_SCHEMA)
                db.execute(EVENT_SCHEMA)
                version = 1
            if version == 1:
                db.execute(REVISION_SCHEMA)
                version = 2
            if version == 2:
                db.execute(ATTEMPT_SCHEMA)
                version = 3
            if version == 3:
                for statement in REVIEW_SCHEMA:
                    db.execute(statement)
                version = 4
            if version == 4:
                db.execute(REQUEST_SCHEMA)
                version = 5
            if version == 5:
                _migrate_imports(db)
            elif version == 6:
                db.execute(f"ALTER TABLE imported_sessions ADD COLUMN {SESSION_SOURCE_COLUMN}")
            elif version != 7:
                raise ValueError("unsupported database version")
            if version != 7:
                db.execute("PRAGMA user_version = 7")
        db.execute("PRAGMA foreign_keys = ON")
        yield db


def start_run(db, stage):
    if stage not in STAGES:
        raise ValueError("unknown stage")
    run_id = str(uuid4())
    with db:
        db.execute("INSERT INTO runs (id, started_at, source, stage, state) "
                   "VALUES (?, ?, 'synthetic', ?, 'incomplete')",
                   (run_id, datetime.now(timezone.utc).isoformat(), stage))
    return run_id


def append_event(db, run_id, ordinal, kind, *, alias=None, item_type=None,
                 status=None, exit_code=None):
    """Insert one normalized event. Return False for an identical replay."""
    if type(ordinal) is not int or not 1 <= ordinal < 2**63 or kind not in KINDS:
        raise ValueError("invalid ordinal or event kind")
    if alias is not None and (type(alias) is not int or not 1 <= alias < 2**63):
        raise ValueError("alias must be a positive local integer")
    if alias is not None and kind != "thread.started" and not kind.startswith("item."):
        raise ValueError("alias requires a thread or item event")
    if item_type is not None and (item_type not in ITEMS or not kind.startswith("item.")):
        raise ValueError("invalid item type")
    if status is not None and (status not in STATUSES or not kind.startswith("item.")):
        raise ValueError("invalid item status")
    if exit_code is not None and (type(exit_code) is not int or item_type != "command_execution"
                                  or not -(2**31) <= exit_code < 2**31):
        raise ValueError("invalid command exit code")

    values = (kind, alias, item_type, status, exit_code)
    with db:
        # Serialize duplicate checks, ordinal assignment checks and terminal updates.
        db.execute("BEGIN IMMEDIATE")
        run = db.execute("SELECT state, source FROM runs WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            raise ValueError("unknown run")
        if run["source"] != "synthetic":
            raise ValueError("manual events require a synthetic run")
        existing = db.execute("SELECT kind, alias, item_type, status, exit_code FROM events "
                              "WHERE run_id = ? AND ordinal = ?", (run_id, ordinal)).fetchone()
        if existing is not None:
            if tuple(existing) != values:
                raise ValueError("conflicting event at this ordinal")
            return False
        if run["state"] != "incomplete":
            raise ValueError("run already has a terminal event")
        expected = db.execute("SELECT COALESCE(MAX(ordinal), 0) + 1 FROM events "
                              "WHERE run_id = ?", (run_id,)).fetchone()[0]
        if ordinal != expected:
            raise ValueError("expected next consecutive ordinal")
        db.execute("INSERT INTO events (run_id, ordinal, kind, alias, item_type, status, exit_code) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?)", (run_id, ordinal, *values))
        if kind in TERMINAL:
            db.execute("UPDATE runs SET state = ? WHERE id = ?", (TERMINAL[kind], run_id))
    return True


def associate_revision(db, run_id, base, target, head, dirty):
    if not all(is_commit_oid(oid) for oid in (base, target, head)) or type(dirty) is not bool:
        raise ValueError("invalid normalized revision association")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone() is None:
            raise ValueError("unknown run")
        existing = db.execute(
            "SELECT base_commit, target_commit FROM revision_associations WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if existing is not None:
            if tuple(existing) != (base, target):
                raise ValueError("conflicting revision association for this run")
            return False
        db.execute(
            "INSERT INTO revision_associations VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, base, target, head, dirty, datetime.now(timezone.utc).isoformat()),
        )
    return True


def read_run(db, run_id):
    with db:
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise ValueError("unknown run")
        events = db.execute("SELECT ordinal, kind, alias, item_type, status, exit_code "
                            "FROM events WHERE run_id = ? ORDER BY ordinal", (run_id,))
        association = db.execute(
            "SELECT base_commit, target_commit, observed_head, worktree_dirty, observed_at "
            "FROM revision_associations WHERE run_id = ?", (run_id,),
        ).fetchone()
        attempts = db.execute("SELECT * FROM test_attempts WHERE run_id = ? ORDER BY rowid",
                              (run_id,))
        imported = ({"interactive_turn": interactive_turn(db, run_id)}
                    if row["source"] == "imported_interactive" else {})
        return {**dict(row), **imported, "test_attempts": [dict(a) for a in attempts],
                "events": [dict(event) for event in events],
                "revision": ({**dict(association), "worktree_dirty": bool(association["worktree_dirty"])}
                             if association is not None else None)}
