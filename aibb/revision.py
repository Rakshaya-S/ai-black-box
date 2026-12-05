"""Resolve explicit revision associations in one local Git worktree."""

import os
from pathlib import Path
import subprocess

from . import store


def _git(repo, *args, error, timeout=None):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
               GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_ALLOW_PROTOCOL="", LC_ALL="C")
    try:
        result = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-C", repo, *args],
            capture_output=True, env=env, check=False, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise ValueError(error) from None
    except OSError:
        raise ValueError("could not invoke Git") from None
    if result.returncode or result.stderr:
        # Git can warn about ambiguous refs while still returning a hash.
        raise ValueError(error)
    return result.stdout


def _commit(repo, revision, *, timeout=None):
    oid = _git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}",
               error="invalid or ambiguous Git commit revision", timeout=timeout).strip()
    if not store.is_commit_oid(oid.decode("ascii", errors="replace")):
        raise ValueError("invalid Git commit hash")
    return oid.decode("ascii")


def worktree_root(repo, *, timeout=None):
    repo = Path(repo).resolve()
    if (_git(repo, "rev-parse", "--is-inside-work-tree", "--show-prefix",
             error="expected a Git worktree root", timeout=timeout) != b"true\n\n"):
        raise ValueError("expected a Git worktree root")
    return repo


def resolve_pair(repo, base, target):
    repo = worktree_root(repo, timeout=15)
    # Resolve a repeated selector only once, including HEAD.
    base_oid = _commit(repo, base, timeout=15)
    return base_oid, base_oid if target == base else _commit(repo, target, timeout=15)


def diff(repo, base, target):
    """Read a committed patch and a machine-readable file inventory."""
    if not all(store.is_commit_oid(oid) for oid in (base, target)):
        raise ValueError("invalid normalized revisions")
    if resolve_pair(repo, base, target) != (base, target):
        raise ValueError("stored revisions unavailable")
    opts = ("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames",
            "--ignore-submodules=none", "--submodule=short")
    args = {"error": "committed diff unavailable", "timeout": 15}
    stats = _git(repo, *opts, "--numstat", "-z", base, target, "--", **args)
    patch = _git(repo, *opts, "--patch", "--src-prefix=a/", "--dst-prefix=b/",
                 base, target, "--", **args)
    files = []
    for entry in stats.split(b"\0")[:-1]:
        added, deleted, path = entry.split(b"\t", 2)
        files.append({"path": path.decode("utf-8", "backslashreplace"),
                      "additions": None if added == b"-" else int(added),
                      "deletions": None if deleted == b"-" else int(deleted)})
    return {"files": files, "patch": patch.decode("utf-8", "backslashreplace")}


def associate(db, run_id, repo, base, target):
    """Record a developer-selected pair and a separate worktree observation."""
    repo = worktree_root(repo)
    head = _commit(repo, "HEAD")
    base_oid = _commit(repo, base)
    target_oid = _commit(repo, target)
    status = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=normal",
                  "--ignore-submodules=dirty", error="could not observe Git worktree state")
    if _commit(repo, "HEAD") != head:
        raise ValueError("Git HEAD changed during observation; retry the association")
    return store.associate_revision(db, run_id, base_oid, target_oid, head, bool(status))
