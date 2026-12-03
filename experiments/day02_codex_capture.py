"""Ubuntu. --check never starts a model; --run-once permits one exec on the baseline."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import selectors
import shlex
import shutil
import signal
import stat
import subprocess
import tempfile
import time


MODEL = "gpt-6.2-sol"
EFFORT = "low"
BASELINE_VERSION = "0.172.0"
PROMPT = """Work only with marker.txt. Use apply_patch once to change its only line
from before to after. Execute false once as a separate intentional failing shell
command. Then execute grep -qx after marker.txt once as a separate shell command.
Use no other tools, commands, agents, or files. Finish with a brief response."""
CODES = {
    "filesystem_permission_schema": "FilesystemPermissionToml",
    "config_load": "loading config",
    "config_unavailable": "configuration unavailable",
    "alias_setup": "create PATH aliases",
    "readonly_mount": "Read-only file system",
    "socket_owner_or_mode": "socket directory must be a user-owned directory",
    "namespace_setup": "creating new namespace",
    "operation_denied": "Operation not permitted",
    "permission_denied": "Permission denied",
    "unauthorized": "unauthorized",
    "unsupported_model": "model is not supported",
    "connection": "connect",
    "stream_disconnect": "stream disconnected",
}
USAGE = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
         "output_tokens", "reasoning_output_tokens")
KINDS = {"thread.started", "turn.started", "turn.completed", "turn.failed",
         "item.started", "item.updated", "item.completed", "error"}

ISOLATION_FAILURES = {
    b"marker_unreadable", b"sibling_readable", b"sibling_writable", b"fixture_write_failed",
}


class Blocked(Exception):
    """Only raise with a constant, public diagnostic."""


def diagnostics(raw, report):
    for label, phrase in CODES.items():
        if phrase.lower() in raw.lower():
            report["diagnostics"].add(label)


def options(work):
    storage = json.dumps(str(work.parent))
    policy = '{filesystem={":root"="deny",":minimal"="read",%s="write"},network={enabled=false}}'
    values = [
        'default_permissions="aibb-recovery"',
        'permissions.aibb-recovery=' + policy % json.dumps(str(work)),
        'model_reasoning_effort="low"', 'allow_login_shell=false',
        'shell_environment_policy={inherit="none",set={PATH="/usr/bin:/bin"}}',
        'mcp_servers={}', 'web_search="disabled"', 'project_doc_max_bytes=0',
        'features={hooks=false,plugins=false,apps=false,browser_use=false,computer_use=false,'
        'multi_agent=false,multi_agent_v2=false,shell_snapshot=false}',
        'log_dir=' + storage, 'sqlite_home=' + storage,
    ]
    return [arg for value in values for arg in ("-c", value)]


def preflight(cli, work, env, args, report, expected_version=BASELINE_VERSION):
    def check(stage, argv):
        report["stage"] = stage
        p = subprocess.run([cli, *argv], cwd=work, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=20)
        diagnostics(p.stderr.decode(errors="replace"), report)
        if p.returncode:
            report["preflight_exit"] = p.returncode
            if stage == "sandbox_isolation":
                token = p.stdout.strip()
                if token in ISOLATION_FAILURES:
                    report["diagnostics"].add(token.decode("ascii"))
                elif any(line.startswith(b"bwrap: execvp ")
                         and line.endswith(b"/codex-linux-sandbox: No such file or directory")
                         for line in p.stderr.splitlines()):
                    report["diagnostics"].add("sandbox_helper_exec_enoent")
                else:
                    report["diagnostics"].add("no_probe_assertion_reported")
            raise Blocked("preflight_failed")
        return p.stdout

    if check("version", ["--version"]).strip() != f"codex-cli {expected_version}".encode():
        raise Blocked("version_mismatch")
    catalog = json.loads(check("bundled_catalog", ["debug", "models", "--bundled"]))
    models = catalog["models"] if isinstance(catalog, dict) else catalog
    if not any(m.get("slug") == MODEL and any(e.get("effort") == EFFORT
               for e in m.get("supported_reasoning_levels", [])) for m in models):
        raise Blocked("selection_missing")
    check("config_validation", ["app-server", "--print-startup-config", *args])
    # Both canaries are ours. A broad workspace-write policy would read the sibling.
    sibling = work.parent / "outside-canary"
    sibling.write_bytes(b"private fixture control\n")
    probe = """set -eu
fail() { echo "$1"; exit 1; }
test -r marker.txt || fail marker_unreadable
test ! -r ../outside-canary || fail sibling_readable
test ! -w ../outside-canary || fail sibling_writable
printf ok > inside-canary || fail fixture_write_failed
"""
    check("sandbox_isolation", ["sandbox", *args, "--", "/bin/sh", "-c", probe])
    if (work / "inside-canary").read_bytes() != b"ok":
        raise Blocked("fixture_write_failed")
    (work / "inside-canary").unlink()
    report["preflight"] = "passed"


def command_label(command):
    if not isinstance(command, str):
        return "other"
    try:
        argv = shlex.split(command)
    except ValueError:
        return "other"
    if len(argv) == 3 and argv[0] in ("sh", "bash", "/bin/sh", "/bin/bash",
                                      "/usr/bin/bash") and argv[1] in ("-c", "-lc"):
        command = argv[2]
    return {"false": "false", "grep -qx after marker.txt": "grep"}.get(command, "other")


def summarize(event, marker, ids, report):
    kind = event["type"]
    row = {"type": kind if kind in KINDS else "other"}
    if kind == "thread.started":
        value = event.get("thread_id")
        if isinstance(value, str) and value:
            row["thread"] = ids["thread"].setdefault(value, len(ids["thread"]) + 1)
    if kind == "turn.completed" and isinstance(event.get("usage"), dict):
        row["usage"] = {k: event["usage"][k] for k in USAGE
                        if type(event["usage"].get(k)) is int and event["usage"][k] >= 0}
    if kind in ("turn.failed", "error"):
        diagnostics(str(event.get("error", event.get("message", ""))), report)
    item = event.get("item")
    if isinstance(item, dict):
        value = item.get("id")
        if isinstance(value, str) and value:
            row["item"] = ids["item"].setdefault(value, len(ids["item"]) + 1)
        if item.get("type") == "command_execution":
            row["command"] = command_label(item.get("command"))
            if type(item.get("exit_code")) is int:
                row["exit"] = item["exit_code"]
        elif item.get("type") == "file_change":
            changes = item.get("changes", [])
            row["marker_update"] = any(isinstance(c, dict) and c.get("kind") == "update"
                                       and c.get("path") in ("marker.txt", str(marker))
                                       for c in changes)
        if item.get("status") in ("completed", "failed", "declined", "in_progress"):
            row["status"] = item["status"]
    return row


def live(cli, work, env, args, report):
    argv = [cli, "-a", "never", "exec", "--ignore-user-config", "--ephemeral",
            "--skip-git-repo-check", "--json", "-m", MODEL, *args, "-"]
    report["stage"] = "exec"
    rows, ids = [], {"thread": {}, "item": {}}
    proc = subprocess.Popen(argv, cwd=work, env=env, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    report["exec_launches"] = 1
    deadline = time.monotonic() + 120
    total_bytes = 0
    try:
        with proc.stdin:
            proc.stdin.write(PROMPT.encode())
        with selectors.DefaultSelector() as sel:
            for stream in (proc.stdout, proc.stderr):
                sel.register(stream, selectors.EVENT_READ, bytearray())
            while sel.get_map():
                if time.monotonic() > deadline:
                    raise Blocked("timeout")
                for key, _ in sel.select(0.5):
                    part = os.read(key.fd, 8192)
                    total_bytes += len(part)
                    if total_bytes > 4_194_304:
                        raise Blocked("capture_size_limit")
                    buf = key.data
                    buf.extend(part)
                    while b"\n" in buf or (not part and buf):
                        line, _, tail = buf.partition(b"\n")
                        buf[:] = tail
                        if key.fileobj is proc.stderr:
                            diagnostics(line.decode(errors="replace"), report)
                        elif line.strip():
                            event = json.loads(line)
                            if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                                raise Blocked("malformed_jsonl")
                            rows.append(summarize(event, work / "marker.txt", ids, report))
                    if not part:
                        sel.unregister(key.fileobj)
        proc.wait(timeout=max(0.1, deadline - time.monotonic()))
    finally:
        # Reap the launcher and stop any remaining processes in its private group.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        proc.stdout.close()
        proc.stderr.close()
        report.update(exec_exit=proc.returncode, events=rows)
    return rows


def verify(work, rows, report):
    marker = work / "marker.txt"
    fd = os.open(marker, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise Blocked("unexpected_marker_type")
        data = f.read(7)
    # Recheck the two operations directly. Never execute a command taken from an event.
    test_env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
    false_exit = subprocess.run(["/usr/bin/false"], cwd=work, env=test_env).returncode
    grep_exit = subprocess.run(["/usr/bin/grep", "-qx", "after"], input=data,
                               cwd=work, env=test_env).returncode
    report["independent_checks"] = {"marker_exact": data == b"after\n", "false_exit": false_exit,
                                    "grep_over_marker_bytes_exit": grep_exit}
    counts = Counter(r["type"] for r in rows)
    terminal = [r for r in rows if r["type"] == "item.completed" and "item" in r]
    observed = [(r["command"], r.get("exit"), r.get("status")) for r in terminal if "command" in r]
    expected = [("false", 1, "failed"), ("grep", 0, "completed")]
    complete = (counts["thread.started"] == counts["turn.started"] == counts["turn.completed"] == 1
                and rows[0].get("thread") == 1 and rows[-1]["type"] == "turn.completed"
                and not (counts["error"] or counts["turn.failed"]))
    patched = any(r.get("marker_update") and r.get("status") == "completed" for r in terminal)
    report["capture_checks"] = {"complete": complete, "patch": patched, "commands": observed == expected}
    if rows:
        replay = {}
        for _ in range(2):
            for ordinal, row in enumerate(rows):
                if replay.setdefault(ordinal, row) != row:
                    raise Blocked("replay_conflict")
        prefix = rows[:next((i for i, r in enumerate(rows) if r["type"] in
                             ("turn.completed", "turn.failed", "error")), len(rows))]
        ended = any(r["type"] in ("turn.completed", "turn.failed", "error") for r in prefix)
        report["offline_replay"] = {"unique_after_two_imports": len(replay),
                                    "prefix_events": len(prefix),
                                    "prefix_classification": "terminal" if ended else "incomplete"}
    return (report["exec_exit"] == 0 and complete and patched and observed == expected
            and data == b"after\n" and (false_exit, grep_exit) == (1, 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", nargs="?", const=BASELINE_VERSION, metavar="VERSION",
                      choices=(BASELINE_VERSION, "0.173.0"),
                      help="check isolation without a model (default: 0.172.0)")
    mode.add_argument("--run-once", action="store_true")
    opt = parser.parse_args()
    report = dict(status="BLOCKED", stage="environment", requested_model=MODEL,
                  requested_effort=EFFORT, effective_model=None, effective_effort=None,
                  exec_launches=0, diagnostics=set())
    root = None
    try:
        personal = Path.home() / ".codex-personal"
        if (os.environ.get("CODEX_HOME") != str(personal) or personal.is_symlink()
                or not personal.is_dir() or personal.stat().st_uid != os.geteuid()):
            raise Blocked("personal_home_required")
        # A machine-wide config can supply extra host tools or a legacy sandbox mode.
        # This probe targets a standard personal installation. Never read that config.
        if os.path.lexists("/etc/codex/config.toml"):
            raise Blocked("machine_config_requires_separate_review")
        cli = shutil.which("codex")
        if not cli:
            raise Blocked("cli_missing")
        # No inherited API keys, remote endpoints, debug logging, or parent thread IDs.
        env = {k: os.environ[k] for k in ("PATH", "HOME", "CODEX_HOME", "XDG_RUNTIME_DIR")
               if k in os.environ}
        env.update(LANG="C.UTF-8", SHELL="/bin/sh")
        with tempfile.TemporaryDirectory(prefix="aibb-recovery-", dir="/tmp") as tmp:
            root = Path(tmp)
            work = root / "fixture"
            work.mkdir(mode=0o700)
            (work / "marker.txt").write_bytes(b"before\n")
            args = options(work)
            preflight(cli, work, env, args, report, opt.check or BASELINE_VERSION)
            if opt.run_once:
                rows = live(cli, work, env, args, report)
                passed = verify(work, rows, report)
                report["status"] = "PASS" if passed else ("FAIL" if rows else "BLOCKED")
            else:
                report["status"] = "PREFLIGHT_PASS"
    except Blocked as e:
        report["reason"] = str(e)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, KeyboardInterrupt) as e:
        report["reason"] = type(e).__name__
        if isinstance(e, OSError):
            report["errno"] = e.errno
    report["diagnostics"] = sorted(report["diagnostics"])
    report["cleanup"] = "no_fixture" if root is None else ("failed" if root.exists() else "verified")
    print(json.dumps(report, indent=2))
    return 0 if report["cleanup"] == "verified" and report["status"] in ("PASS", "PREFLIGHT_PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
