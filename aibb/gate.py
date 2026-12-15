"""Candidate identity and read-only Git observations for the release check."""

from dataclasses import dataclass
import os
from pathlib import Path
import stat

from . import revision, store


@dataclass(frozen=True)
class Candidate:
    base_commit: str
    target_commit: str


@dataclass(frozen=True)
class Checkout:
    head: str
    staged: int
    unstaged: int
    untracked: int


def _root(repo):
    # The shared Git helper isolates repository selection. Do not silently inspect
    # a different checkout from one explicitly redirected by the caller.
    if any(key in os.environ for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                                         "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")):
        raise ValueError("git_environment_override")
    try:
        root = revision.worktree_root(repo, timeout=15)
        if not (root / ".git").exists():
            raise ValueError
        return root
    except (OSError, RuntimeError, ValueError):
        raise ValueError("invalid_worktree") from None


def _git(root, *args):
    try:
        return revision._git(root, *args, error="git_inspection_failed", timeout=15)
    except ValueError:
        raise ValueError("git_inspection_failed") from None


def _head(root):
    try:
        return revision._commit(root, "HEAD", timeout=15)
    except ValueError:
        raise ValueError("head_unavailable") from None


def select_candidate(repo, base, target):
    """Resolve explicit HEAD once. Reject abbreviated IDs, refs and tag peeling."""
    root = _root(repo)
    head = _head(root)
    if target == "HEAD":
        target = head
    for oid in (base, target):
        if not isinstance(oid, str) or len(oid) != len(head) or not store.is_commit_oid(oid):
            raise ValueError("full_commit_id_required")
    try:
        pair = revision.resolve_pair(root, base, target)
    except ValueError:
        raise ValueError("invalid_commit") from None
    if pair != (base, target):
        raise ValueError("invalid_commit")
    if base == target:
        raise ValueError("identical_revisions")
    if head != _head(root):
        raise ValueError("head_changed")
    if target != head:
        raise ValueError("target_not_head")
    return Candidate(*pair)


_OPERATIONS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "REBASE_HEAD",
               "rebase-apply", "rebase-merge", "sequencer", "BISECT_START")


def _check_operation(git_dir):
    for name in (*_OPERATIONS, "index.lock"):
        try:
            (git_dir / name).lstat()
        except FileNotFoundError:
            continue
        except OSError:
            raise ValueError("git_inspection_failed") from None
        raise ValueError("index_locked" if name == "index.lock" else "operation_in_progress")


def _records(raw):
    if raw and not raw.endswith(b"\0"):
        raise ValueError("invalid_git_output")
    return raw.split(b"\0")[:-1]


def _check_index(root):
    # -v marks assume-unchanged entries in lowercase. S marks skip-worktree.
    for entry in _records(_git(root, "ls-files", "--stage", "-v", "-z")):
        meta, sep, path = entry.partition(b"\t")
        parts = meta.split()
        if not sep or not path or len(parts) != 4:
            raise ValueError("invalid_git_output")
        flag, mode, _, stage = parts
        if stage != b"0":
            raise ValueError("unmerged_index")
        if flag != b"H":
            raise ValueError("unsupported_index_flags")
        if mode == b"160000":
            raise ValueError("unsupported_submodule")


def _counts(raw):
    """Count paths per column. With rename detection off, a move is delete + add."""
    staged = unstaged = untracked = 0
    for entry in _records(raw):
        if len(entry) < 4 or entry[2:3] != b" ":
            raise ValueError("invalid_git_output")
        xy = entry[:2]
        if xy == b"??":
            untracked += 1
        elif b"U" in xy or xy in (b"AA", b"DD"):
            raise ValueError("unmerged_index")
        elif xy == b"  " or xy[0] not in b" MADT" or xy[1] not in b" MADT":
            raise ValueError("unsupported_git_status")
        else:
            staged += xy[:1] != b" "
            unstaged += xy[1:] != b" "
    return staged, unstaged, untracked


def _index_stamp(git_dir):
    try:
        info = (git_dir / "index").lstat()
    except OSError:
        raise ValueError("index_unavailable") from None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("index_unavailable")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _git_directory(root):
    git_dir = Path(os.fsdecode(_git(root, "rev-parse", "--absolute-git-dir").removesuffix(b"\n")))
    if not git_dir.is_absolute():
        raise ValueError("invalid_git_directory")
    return git_dir


def index_stamp(repo):
    return _index_stamp(_git_directory(_root(repo)))


def inspect_checkout(repo):
    """Observe the current checkout independently of any historical evidence."""
    root = _root(repo)
    head = _head(root)
    git_dir = _git_directory(root)
    _check_operation(git_dir)
    stamp = _index_stamp(git_dir)
    if _git(root, "config", "--type=bool", "--default=false", "--get", "core.sparseCheckout") != b"false\n":
        raise ValueError("unsupported_sparse_checkout")
    _check_index(root)
    counts = _counts(_git(root, "status", "--porcelain=v1", "-z", "--no-renames",
                           "--untracked-files=all", "--ignore-submodules=none"))
    _check_operation(git_dir)
    if stamp != _index_stamp(git_dir):
        raise ValueError("index_changed")
    if head != _head(root):
        raise ValueError("head_changed")
    return Checkout(head, *counts)
