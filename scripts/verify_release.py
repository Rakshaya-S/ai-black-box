"""Run repository regression and synthetic release pack checks on one local commit."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
WORKER = Path(__file__).with_name("release_suite.py")
FLAGS = ("-I", "-S", "-B", "-c")
TIMEOUT = 300
CHECKS = ("resolve", "checkout", "regression", "privacy", "generate", "verify", "tamper")
COUNTS = ("discovered", "run", "passed", "failures", "errors", "skipped",
          "expected_failures", "unexpected_successes", "privacy_passed", "privacy_failed",
          "privacy_required")
INTERRUPTED = (-signal.SIGINT, -signal.SIGTERM, 130, 143)


class Failed(Exception):
    """An observed check failure, distinct from missing evidence."""


def command(args, cwd, env, *, timeout=30, test=None):
    # Keep descendants in the same process group for cancellation and timeout.
    output = subprocess.PIPE if test is None else subprocess.DEVNULL
    with subprocess.Popen(args, cwd=cwd, env=env, start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=output, stderr=output) as process:
        try:
            out, err = process.communicate(timeout=timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            raise
        finally:
            if test is not None:
                test["exit_code"] = process.returncode
        if test is None and process.returncode in INTERRUPTED:
            raise KeyboardInterrupt
        return process.returncode, out, err


def git(cwd, env, *args):
    code, out, err = command(["git", "-c", "core.fsmonitor=false", *args], cwd, env)
    if code or err:  # ambiguous names can resolve with a warning
        raise ValueError
    return out


def checkout(repo, work, env, oid):
    fmt = "sha256" if len(oid) == 64 else "sha1"
    git(work, env, "init", "-q", "--template=", "--object-format=" + fmt)
    git(work, dict(env, GIT_ALLOW_PROTOCOL="file"), "fetch", "-q", "--no-tags",
        "--depth=1", "--no-recurse-submodules", str(repo), oid)
    git(work, env, "checkout", "-q", "--detach", oid)
    require_clean(work, env, oid)


def require_clean(work, env, oid):
    if git(work, env, "rev-parse", "HEAD").decode().strip() != oid or git(
            work, env, "status", "--porcelain", "--ignored", "--untracked-files=all"):
        raise ValueError


def definition_sha256(worker, tree):
    """Pin fixed discovery, demo, pack checks and package discovery hooks by committed mode and blob."""
    inputs = sha256()
    for entry in tree.split(b"\0")[:-1]:
        _, path = entry.split(b"\t", 1)
        name = path.split(b"/")[-1]
        if (path.startswith((b"tests/", b"scripts/"))
                or name in (b"__init__.py", b".gitattributes")
                or name.startswith(b"test") and name.endswith(b".py")
                or path in (b"aibb/pack.py", b"aibb/cli.py", b"aibb/__main__.py")):
            if not entry.startswith((b"100644 blob ", b"100755 blob ")):
                raise ValueError
            inputs.update(entry + b"\0")
    definition = [FLAGS, sys.implementation.name, tuple(sys.version_info), TIMEOUT,
                  sha256(worker).hexdigest(), inputs.hexdigest()]
    return sha256(json.dumps(definition, separators=(",", ":")).encode()).hexdigest()


def regression(work, env, root, report, expected_definition):
    test, checks = report["tests"], report["checks"]
    worker = WORKER.read_bytes()
    tree = git(work, env, "ls-tree", "-rz", "HEAD")
    test["definition_sha256"] = definition_sha256(worker, tree)
    # The gate pins this before checkout. Check the bytes actually passed to Python.
    if expected_definition is not None and test["definition_sha256"] != expected_definition:
        raise ValueError
    result = root / "counts.json"
    code, _, _ = command([sys.executable, *FLAGS, worker, result], work, env,
                         timeout=TIMEOUT, test=test)
    try:
        counts = json.loads(result.read_bytes())
        if (not isinstance(counts, dict) or set(counts) != set(COUNTS)
                or any(type(counts[key]) is not int or counts[key] < 0 for key in COUNTS)):
            raise ValueError
        test["counts"] = {key: counts[key] for key in COUNTS}
    finally:
        if code in INTERRUPTED:
            raise KeyboardInterrupt
    covered = counts["privacy_passed"] == counts["privacy_required"] > 0
    checks["privacy"] = "passed" if covered else "incomplete"
    if counts["privacy_failed"]:
        checks["privacy"] = "failed"
        raise Failed
    if code == 1 and any(counts[key] for key in ("failures", "errors", "unexpected_successes")):
        raise Failed
    if (code or not counts["discovered"] == counts["run"] == counts["passed"] > 0
            or any(counts[key] for key in ("skipped", "expected_failures", "failures",
                                           "errors", "unexpected_successes"))):
        raise ValueError
    require_clean(work, env, report["revision"])
    checks["regression"] = "passed"


def generate_pack(work, env, root):
    code, out, _ = command(["bash", "scripts/dashboard-demo.sh", "--release", "--pack"], work, env)
    if code:
        raise Failed
    pack = Path(out.decode().strip())
    # Accept only the demo's disposable output, never follow a reported path elsewhere.
    if (pack.name != "evidence-pack" or pack.parent.parent != root
            or pack.resolve(strict=True) != pack or pack.parent == work):
        raise ValueError
    for name in ("README.md", "manifest.json", "evidence.json", "dashboard.html"):
        path = pack / name
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError
    data = json.loads((pack / "evidence.json").read_bytes())
    summary = data["release_summary"]
    if (summary["behavior"]["status"] != "failed"
            or summary["review"]["status"] != "changes_requested"
            or summary["integrity"]["status"] != "historical"):
        raise Failed
    return pack


def run(repo, selector, root, report, expected_definition):
    checks = report["checks"]
    env = dict(PATH=os.defpath, HOME=str(root), TMPDIR=str(root), LC_ALL="C.UTF-8",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="",
               GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1")
    if not selector or selector.startswith("-") or ":" in selector:
        raise Failed
    try:
        oid = git(repo, env, "rev-parse", "--verify", "--end-of-options",
                  selector + "^{commit}").decode().strip()
    except ValueError:
        raise Failed from None
    if not re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", oid):
        raise Failed
    report["revision"] = oid
    checks["resolve"] = "passed"
    work = root / "checkout"
    work.mkdir()
    checkout(repo, work, env, oid)
    checks["checkout"] = "passed"
    regression(work, env, root, report, expected_definition)
    if checks["privacy"] != "passed":
        return
    pack = generate_pack(work, env, root)
    checks["generate"] = "passed"
    verify = [sys.executable, "-B", "-m", "aibb", "verify-pack", pack]
    if command(verify, work, env)[0] != 0:
        raise Failed
    report["manifest_sha256"] = sha256((pack / "manifest.json").read_bytes()).hexdigest()
    checks["verify"] = "passed"
    with (pack / "README.md").open("ab") as file:
        file.write(b"changed\n")
    code, _, err = command(verify, work, env)
    if code != 1 or err.strip() != b"Pack verification failed: fingerprint mismatch: README.md":
        raise Failed
    require_clean(work, env, oid)
    checks["tamper"] = "passed"


def run_checks(repo, selector, root, report, expected_definition):
    checks = report["checks"]
    try:
        run(repo, selector, root, report, expected_definition)
    except KeyboardInterrupt:
        report["outcome"] = "interrupted"
    except Failed:
        report["outcome"] = "failed"
    except subprocess.TimeoutExpired:
        report["timed_out"] = True
    except (OSError, ValueError, LookupError, TypeError, RuntimeError):
        pass  # Never persist exception details, paths or command output.
    else:
        return all(value == "passed" for value in checks.values())
    # Checks run in order. Privacy coverage is collected during regression.
    for key in checks:
        if checks[key] == "not_run":
            checks[key] = report["outcome"]
            break
    return False


def verify(repo, selector, *, expected_definition=None):
    checks = dict.fromkeys(CHECKS, "not_run")
    report = dict(started_utc=datetime.now(timezone.utc).isoformat(), revision=None,
                  verifier_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  python=sys.version.split()[0], timed_out=False,
                  tests=dict(definition_sha256=None, counts=None, exit_code=None),
                  checks=checks, manifest_sha256=None, cleanup="not_run", outcome="incomplete")
    try:
        with TemporaryDirectory(prefix="aibb-verify-", dir="/tmp") as directory:
            root = Path(directory)
            report["cleanup"] = "incomplete"
            completed = run_checks(repo, selector, root, report, expected_definition)
        if not os.path.lexists(root):
            report["cleanup"] = "passed"
            if completed:
                report["outcome"] = "passed"
    except KeyboardInterrupt:
        report["outcome"] = "interrupted"
    except OSError:
        pass  # Temporary directory creation or cleanup failed.
    return report


def summary(report):
    tests = report["tests"]
    counts = tests["counts"] or {}
    checks = " ".join(f"{name}={status}" for name, status in report["checks"].items())
    status = report["outcome"] + (" (timeout)" if report["timed_out"] else "")
    return (f"Repository release verification {status} · {report['revision'] or 'unresolved'}\n"
            f"Regression {counts.get('passed', '?')} passed / {counts.get('run', '?')} run "
            f"(exit {tests['exit_code']}) · definition {tests['definition_sha256'] or 'unknown'}\n"
            f"{checks} cleanup={report['cleanup']}\n"
            "Synthetic pack only. No release approval or general application behavior verdict.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--revision", required=True, help="trusted local commit selector")
    args = parser.parse_args()

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    report = verify(ROOT, args.revision)
    print(json.dumps(report, indent=2, sort_keys=True))
    print(summary(report), file=sys.stderr)
    return {"passed": 0, "failed": 1, "incomplete": 2, "interrupted": 130}[report["outcome"]]


if __name__ == "__main__":
    sys.exit(main())
