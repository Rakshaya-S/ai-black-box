"""One independent check over one regular blob at a run's associated commit."""

from datetime import datetime, timezone
from hashlib import new as new_hash, sha256
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from . import revision

CHECK = "blob-sha256"
LIMIT = 8 * 1024 * 1024
TIMEOUT = 10
GIT_TIMEOUT = 15
FLAGS = ("-I", "-S", "-B", "-c")
PROGRAM = """import hashlib, sys
actual = hashlib.sha256(sys.stdin.buffer.read()).hexdigest()
sys.exit(0 if actual == sys.argv[1] else 42)
"""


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
    with TemporaryDirectory() as work:
        result = subprocess.run(
            [sys.executable, *FLAGS, PROGRAM, expected], cwd=work, env={}, input=data,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT,
        )
    return result.returncode


def check(db, run_id, repo, path, expected, *, execute):
    definition = _definition(path, expected)
    row = db.execute("SELECT target_commit FROM revision_associations WHERE run_id = ?",
                     (run_id,)).fetchone()
    if row is None:
        return {"status": "unverified", "reason": "no_associated_revision"}
    target = row["target_commit"]
    try:
        data = _input(repo, target, path)
    except (ValueError, OSError):
        data = None
    digest = None if data is None else sha256(data).hexdigest()
    if not execute:
        return _status(db, target, definition, digest)

    attempt = str(uuid4())
    with db:
        db.execute("""INSERT INTO test_attempts
                   (id, run_id, target_commit, check_name, definition_sha256, input_sha256,
                    started_at, outcome, reason) VALUES (?, ?, ?, ?, ?, ?, ?, 'incomplete', 'pending')""",
                   (attempt, run_id, target, CHECK, definition, digest,
                    datetime.now(timezone.utc).isoformat()))
    code = None
    if data is None:
        outcome, reason = "unverified", "input_unavailable"
    else:
        try:
            code = _execute(data, expected)
        except subprocess.TimeoutExpired:
            outcome, reason = "incomplete", "timeout"
        except OSError:
            outcome, reason = "unverified", "runner_error"
        else:
            if code == 0:
                outcome, reason = "passed", "digest_matched"
            elif code == 42:
                outcome, reason = "failed", "digest_mismatch"
            elif code < 0:
                outcome, reason = "incomplete", "signal"
            else:
                outcome, reason = "unverified", "runner_error"
    with db:
        db.execute("""UPDATE test_attempts SET outcome = ?, reason = ?, exit_code = ?,
                   finished_at = ? WHERE id = ?""",
                   (outcome, reason, code, datetime.now(timezone.utc).isoformat(), attempt))
    return {"status": outcome, "reason": reason, "attempt_id": attempt}


def _status(db, target, definition, digest):
    if digest is None:
        return {"status": "unverified", "reason": "input_unavailable"}
    # Rank exact scopes first. Within a scope, later starts supersede earlier starts.
    row = db.execute("""SELECT * FROM test_attempts WHERE check_name = ?
                     ORDER BY (target_commit = ? AND definition_sha256 = ?) DESC, rowid DESC LIMIT 1""",
                     (CHECK, target, definition)).fetchone()
    if row is None:
        return {"status": "missing", "reason": "no_attempt"}
    if row["target_commit"] != target or row["definition_sha256"] != definition:
        return {"status": "stale", "reason": "revision_or_definition_changed"}
    if row["input_sha256"] is not None and row["input_sha256"] != digest:
        return {"status": "stale", "reason": "input_changed"}
    if row["input_sha256"] is None:
        return {"status": "unverified", "reason": "attempt_input_unavailable"}
    return {"status": row["outcome"], "reason": row["reason"], "attempt_id": row["id"]}
