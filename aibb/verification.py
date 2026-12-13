"""Record independent checks on committed inputs at a run's associated revision."""

from datetime import datetime, timezone
from hashlib import new as new_hash, sha256
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from . import behavior, revision

CHECK = "blob-sha256"
LIMIT = 8 * 1024 * 1024
TIMEOUT = 10
GIT_TIMEOUT = 15
FLAGS = ("-I", "-S", "-B", "-c")
PROGRAM = """import hashlib, sys
actual = hashlib.sha256(sys.stdin.buffer.read()).hexdigest()
sys.exit(0 if actual == sys.argv[1] else 42)
"""
INTEGRITY_EXITS = {0: ("passed", "digest_matched"), 42: ("failed", "digest_mismatch")}


def _definition(path, expected):
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("expected a lowercase SHA-256 digest")
    if any(part in ("", ".", "..") for part in path.split("/")) or "\x00" in path:
        raise ValueError("expected a repository-relative input file")
    spec = [CHECK, FLAGS, PROGRAM, sys.implementation.name, tuple(sys.version_info),
            path, expected, TIMEOUT, LIMIT]
    return sha256(json.dumps(spec, separators=(",", ":")).encode()).hexdigest()


def _input(repo, target, path):
    if not (Path(repo) / ".git").exists():
        raise ValueError("expected a Git worktree root")
    repo = revision.worktree_root(repo, timeout=GIT_TIMEOUT)
    error = "input unavailable"
    if revision._commit(repo, target, timeout=GIT_TIMEOUT) != target:
        raise ValueError(error)
    entry = revision._git(repo, "--literal-pathspecs", "ls-tree", "-z", target, "--", path,
                          error=error, timeout=GIT_TIMEOUT)
    metadata, _, name = entry.partition(b"\t")
    if name != path.encode() + b"\0":
        raise ValueError(error)
    fields = metadata.split()
    if len(fields) != 3 or fields[0] not in (b"100644", b"100755") or fields[1] != b"blob":
        raise ValueError(error)
    oid = fields[2].decode("ascii")
    size = int(revision._git(repo, "cat-file", "-s", oid, error=error, timeout=GIT_TIMEOUT))
    if not 0 <= size <= LIMIT:
        raise ValueError(error)
    data = revision._git(repo, "cat-file", "blob", oid, error=error, timeout=GIT_TIMEOUT)
    object_hash = new_hash("sha1" if len(oid) == 40 else "sha256")
    object_hash.update(f"blob {size}\0".encode())
    object_hash.update(data)
    if len(data) != size or object_hash.hexdigest() != oid:
        raise ValueError(error)
    return data


def _execute(data, expected):
    return _run_program(data, PROGRAM, expected)


def _run_program(data, program, *args):
    with TemporaryDirectory() as work:
        result = subprocess.run(
            [sys.executable, *FLAGS, program, *args], cwd=work, env={}, input=data,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT,
        )
    return result.returncode


def _read_input(repo, target, path):
    try:
        data = _input(repo, target, path)
    except (ValueError, OSError):
        return None, None
    return data, sha256(data).hexdigest()


def behavior_definition():
    spec = [behavior.CHECK, FLAGS, behavior.PROGRAM, sys.implementation.name,
            tuple(sys.version_info), behavior.INPUT, behavior.REVIEWED_DIGESTS, behavior.EXITS,
            TIMEOUT, LIMIT]
    return sha256(json.dumps(spec, separators=(",", ":")).encode()).hexdigest()


def check(db, run_id, repo, path=None, expected=None, *, execute, check_name=CHECK):
    if check_name == CHECK:
        if path is None or expected is None:
            raise ValueError("blob-sha256 requires --input and --expected-sha256")
        definition = _definition(path, expected)
    elif check_name == behavior.CHECK:
        if path is not None or expected is not None:
            raise ValueError("synthetic-clamp uses the fixed committed clamp.py fixture")
        path = behavior.INPUT
        definition = behavior_definition()
    else:
        raise ValueError("unknown independent check")
    row = db.execute("SELECT target_commit FROM revision_associations WHERE run_id = ?",
                     (run_id,)).fetchone()
    if row is None:
        return {"status": "unverified", "reason": "no_associated_revision"}
    target = row["target_commit"]
    if not execute:
        _, digest = _read_input(repo, target, path)
        result = _status(db, target, definition, digest, check_name)
        if (check_name == behavior.CHECK and digest is not None
                and digest not in behavior.REVIEWED_DIGESTS and "attempt_id" not in result):
            return {"status": "unverified", "reason": "input_not_reviewed"}
        return result

    attempt = str(uuid4())
    with db:
        db.execute("""INSERT INTO test_attempts
                   (id, run_id, target_commit, check_name, definition_sha256,
                    started_at, outcome, reason) VALUES (?, ?, ?, ?, ?, ?, 'incomplete', 'pending')""",
                   (attempt, run_id, target, check_name, definition,
                    datetime.now(timezone.utc).isoformat()))
    code = None
    digest = None
    try:
        data, digest = _read_input(repo, target, path)
        if data is None:
            outcome, reason = "unverified", "input_unavailable"
        elif check_name == behavior.CHECK and digest not in behavior.REVIEWED_DIGESTS:
            outcome, reason = "unverified", "input_not_reviewed"
        else:
            # Keep known input evidence even if the recorder stops during execution.
            with db:
                db.execute("UPDATE test_attempts SET input_sha256 = ? WHERE id = ?",
                           (digest, attempt))
            if check_name == CHECK:
                code = _execute(data, expected)
                exits = INTEGRITY_EXITS
            else:
                code = _run_program(data, behavior.PROGRAM)
                exits = behavior.EXITS
            if code < 0:
                outcome, reason = "incomplete", "signal"
            else:
                outcome, reason = exits.get(code, ("unverified", "runner_error"))
    except subprocess.TimeoutExpired:
        outcome, reason = "incomplete", "timeout"
    except KeyboardInterrupt:
        if check_name == CHECK:
            raise
        outcome, reason = "incomplete", "interrupted"
    except OSError:
        outcome, reason = "unverified", "runner_error"
    with db:
        db.execute("""UPDATE test_attempts SET input_sha256 = ?, outcome = ?, reason = ?, exit_code = ?,
                   finished_at = ? WHERE id = ?""",
                   (digest, outcome, reason, code, datetime.now(timezone.utc).isoformat(), attempt))
    return {"status": outcome, "reason": reason, "attempt_id": attempt}


def _status(db, target, definition, digest, check_name=CHECK):
    if digest is None:
        return {"status": "unverified", "reason": "input_unavailable"}
    # Rank exact scopes first. Within a scope, later starts supersede earlier starts.
    row = db.execute("""SELECT * FROM test_attempts WHERE check_name = ?
                     ORDER BY (target_commit = ? AND definition_sha256 = ?) DESC, rowid DESC LIMIT 1""",
                     (check_name, target, definition)).fetchone()
    if row is None:
        return {"status": "missing", "reason": "no_attempt"}
    if row["target_commit"] != target or row["definition_sha256"] != definition:
        return {"status": "stale", "reason": "revision_or_definition_changed"}
    if row["input_sha256"] is not None and row["input_sha256"] != digest:
        return {"status": "stale", "reason": "input_changed"}
    if row["input_sha256"] is None and row["outcome"] != "incomplete":
        return {"status": "unverified", "reason": "attempt_input_unavailable"}
    return {"status": row["outcome"], "reason": row["reason"], "attempt_id": row["id"]}
