"""Explicit local enrollment. Only the enrollment command can create a reference."""

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

try:
    from scripts import verify_release
except (ImportError, OSError, SyntaxError):
    verify_release = None

from . import gate, policy, revision, store, verification


@dataclass(frozen=True)
class Inputs:
    verifier_sha256: str
    definition_sha256: str
    stamps: tuple


def stamp(path):
    info = Path(path).lstat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _inputs(repo, oid):
    # The invoking tool is developer-controlled. Never import scripts from --repo.
    try:
        base = Path(__file__).resolve().parents[1] / "scripts"
        if (verify_release is None or base.resolve() != base
                or Path(verify_release.__file__) != base / "verify_release.py"
                or verify_release.WORKER != base / "release_suite.py"):
            raise ValueError
        driver = Path(verify_release.__file__)
        worker = verify_release.WORKER
        demo = driver.with_name("dashboard-demo.sh")
        scripts = driver, worker, demo
        stamps = tuple(map(stamp, scripts))
        for path in scripts:
            if (not stat.S_ISREG(path.lstat().st_mode)
                    or path.read_bytes() != verification._input(repo, oid, "scripts/" + path.name)):
                raise ValueError
        tree = gate._git(repo, "ls-tree", "-rz", oid)
        definition = verify_release.definition_sha256(worker.read_bytes(), tree)
        digest = sha256(driver.read_bytes()).hexdigest()
        if tuple(map(stamp, scripts)) != stamps:
            raise ValueError
        return Inputs(digest, definition, stamps)
    except (OSError, ValueError):
        raise ValueError("verifier_untrusted") from None


def _digest(values):
    return sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def _location(repo, state_dir, *, create=False):
    home = Path.home()
    directory = home / ".aibb-trust"
    if (not home.is_absolute() or home.resolve(strict=True) != home
            or directory.is_relative_to(repo) or home.stat().st_uid != os.getuid()):
        raise ValueError("reference_unsafe")
    owners = {0, os.getuid(), Path("/").stat().st_uid}  # Root may be mapped in a user namespace.
    for parent in (home, *home.parents):
        info = parent.stat()
        if (info.st_uid not in owners
                or info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX):
            raise ValueError("reference_unsafe")
    if create:
        directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("reference_unsafe")
    db = (Path(state_dir) / "evidence.sqlite3").resolve(strict=True)
    paths = [str(repo), str(db)]
    binding = _digest([paths, stamp(repo)[:2], stamp(db)[:2]])
    return directory / (_digest(paths) + ".json"), binding


def _reference(binding, fingerprint, inputs):
    fields = dict(version=1, binding=binding, policy_sha256=fingerprint,
                  verifier_sha256=inputs.verifier_sha256, definition_sha256=inputs.definition_sha256)
    return (json.dumps(fields, sort_keys=True) + "\n").encode()


def enroll(repo, state_dir, policy_path, approved_digest, approved_revision):
    repo = gate._root(repo)
    rules = policy.load_policy(policy_path)
    if rules.fingerprint != approved_digest:
        raise ValueError("policy_mismatch")
    if (not store.is_commit_oid(approved_revision)
            or revision._commit(repo, approved_revision, timeout=15) != approved_revision):
        raise ValueError("invalid_commit")
    inputs = _inputs(repo, approved_revision)
    with store.read_store(state_dir):
        path, binding = _location(repo, state_dir, create=True)
        data = _reference(binding, approved_digest, inputs)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            raise ValueError("reference_exists") from None
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(fd)
    return inputs


def confirm(repo, state_dir, fingerprint, target):
    repo = gate._root(repo)
    try:
        path, binding = _location(repo, state_dir)
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) not in (0o400, 0o600)):
            raise ValueError("reference_unsafe")
        before = stamp(path)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not os.path.samestat(info, os.fstat(fd)):
                raise ValueError("reference_unsafe")
            data = stream.read(1024)
        if before != stamp(path):
            raise ValueError("reference_changed")
    except FileNotFoundError:
        raise ValueError("reference_missing") from None
    except (RuntimeError, OSError):
        raise ValueError("reference_unsafe") from None

    inputs = _inputs(repo, target)
    if data != _reference(binding, fingerprint, inputs):
        raise ValueError("reference_mismatch")
    return inputs, before
