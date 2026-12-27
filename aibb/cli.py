"""Record and review local AI Black Box evidence."""

import argparse
import json
import signal
import sqlite3
import sys
from pathlib import Path

from . import behavior, capture, change, dashboard, pack, review, revision, session_import, store, verification


class _CheckUsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        if self.prog in ("aibb check", "aibb enroll-policy"):
            raise _CheckUsageError(self.prog)
        super().error(message)


def _enrollment_usage():
    print("Supply one policy, approved SHA-256 and reviewed commit. See aibb enroll-policy --help.",
          file=sys.stderr)
    return 2


def _enroll(args):
    from . import check, trust
    repo = args.repo[0] if args.repo else Path(".")
    try:
        inputs = trust.enroll(repo, args.state_dir or repo / ".aibb", args.policy[0],
                              args.approve_policy_sha256[0], args.approve_revision[0])
    except KeyboardInterrupt:
        print("Enrollment interrupted. Inspect the private reference before retrying.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        action = check.ACTIONS.get(str(exc), "Check the policy, reviewed commit and private storage.")
        print("Enrollment incomplete. " + action, file=sys.stderr)
        return 2
    print("Enrolled policy " + args.approve_policy_sha256[0])
    print("Verification definition " + inputs.definition_sha256)
    return 0


def _interrupt(signum, frame):
    raise KeyboardInterrupt


def _check(args, as_json):
    # Keep the existing recorder and standalone verifier independent of the gate.
    from . import check
    if args is None:
        report = check.Report()
        report.add("invalid_arguments", "incomplete")
        result = report.result()
    else:
        repo = args.repo[0] if args.repo else Path(".")
        previous = signal.signal(signal.SIGTERM, _interrupt)
        try:
            result = check.evaluate(repo, args.state_dir or repo / ".aibb",
                                    args.base[0], args.target[0], args.policy[0])
        finally:
            signal.signal(signal.SIGTERM, previous)
    print(json.dumps(result, sort_keys=True) if as_json else check.render(result))
    return result["exit_code"]


def main(argv=None):
    parser = _Parser(prog="aibb", description=__doc__)
    parser.add_argument("--state-dir", type=Path, action="append",
                        help="private state directory (default: .aibb)")
    commands = parser.add_subparsers(dest="command", required=True)
    gate = commands.add_parser("check", allow_abbrev=False, help="evaluate configured requirements with fresh verification")
    enroll = commands.add_parser("enroll-policy", allow_abbrev=False,
                                 help="pin reviewed policy and verification inputs outside the checkout")
    enroll.add_argument("--repo", type=Path, action="append", help="intended Git worktree root")
    enroll.add_argument("--policy", required=True, type=Path, action="append", help="reviewed v1 JSON policy")
    enroll.add_argument("--approve-policy-sha256", required=True, action="append",
                        help="explicitly approve this canonical policy SHA-256")
    enroll.add_argument("--approve-revision", required=True, action="append",
                        help="full reviewed commit ID supplying the verification definition")
    gate.add_argument("--repo", type=Path, action="append", help="Git worktree root (default: current directory)")
    gate.add_argument("--base", required=True, action="append", help="full base commit ID")
    gate.add_argument("--target", required=True, action="append", help="full target commit ID or HEAD")
    gate.add_argument("--policy", required=True, type=Path, action="append", help="explicit v1 JSON policy")
    gate.add_argument("--json", action="store_true", help="emit structured findings")
    commands.add_parser("init", help="initialize or reopen the local database")
    start = commands.add_parser("start", help="create a synthetic run and print its ID")
    start.add_argument("--stage", choices=store.STAGES, required=True)
    event = commands.add_parser("event", help="append a normalized synthetic event")
    event.add_argument("run_id")
    event.add_argument("ordinal", type=int)
    event.add_argument("kind", choices=store.KINDS)
    event.add_argument("--alias", type=int)
    event.add_argument("--item-type", choices=store.ITEMS)
    event.add_argument("--status", choices=store.STATUSES)
    event.add_argument("--exit-code", type=int)
    ingest = commands.add_parser("ingest-synthetic", help="read synthetic Codex JSONL from stdin")
    ingest.add_argument("run_id")
    imported = commands.add_parser("import-session", help="import one approved personal Codex thread")
    imported.add_argument("--session-id", required=True, help="UUID of the explicitly approved thread")
    imported.add_argument("--expected-project", required=True, type=Path, help="approved project directory")
    imported.add_argument("--stage", required=True, choices=store.STAGES)
    link = commands.add_parser("associate-revision", help="link a run to two Git commits")
    link.add_argument("run_id")
    link.add_argument("--repo", type=Path, required=True, help="Git worktree root")
    link.add_argument("--base", required=True)
    link.add_argument("--target", required=True)
    request = commands.add_parser("record-request", help="record one developer-approved excerpt")
    request.add_argument("run_id")
    request.add_argument("--approved-stdin", action="store_true", required=True,
                         help="approve storing the selected excerpt supplied on stdin")
    report = commands.add_parser("change-report", help="view local request and change evidence")
    report.add_argument("run_id")
    report.add_argument("--repo", type=Path, help="Git worktree root for the committed diff")
    report.add_argument("--include-diff", action="store_true",
                        help="approve displaying sensitive paths and patch in this local preview")
    page = commands.add_parser("dashboard", help="generate a private offline HTML dashboard")
    page.add_argument("--output", type=Path, help="new HTML file (default: STATE_DIR/dashboard.html)")
    page.add_argument("--repo", type=Path, help="Git worktree root for applicability and diffs")
    page.add_argument("--include-sensitive", action="store_true",
                      help="approve including request excerpts, committed patches and review reasons")
    export = commands.add_parser("export-pack", help="create a private portable evidence pack")
    export.add_argument("--output", type=Path, required=True, help="new pack directory")
    export.add_argument("--repo", type=Path, help="Git worktree root for applicability and diffs")
    export.add_argument("--approve-sensitive-sharing", action="store_true",
                        help="approve sharing request excerpts, committed patches and review reasons")
    for output_command in (page, export):
        output_command.add_argument("--release-base", help="base commit for the Release Evidence Summary")
        output_command.add_argument("--release-target", help="target commit for the Release Evidence Summary")
        output_command.add_argument("--gate-report", type=Path, action="append",
                                    help="user-supplied historical check --json result")
        output_command.add_argument("--gate-policy", type=Path, action="append",
                                    help="policy matching the historical result")
        output_command.add_argument("--prior-run", help="associated run at an explicitly related earlier target")
    verify = commands.add_parser("verify-pack", help="check a pack against its manifest")
    verify.add_argument("path", type=Path)
    for name, description in (("run-test", "execute the named independent check"),
                              ("verify-test", "derive status from recorded evidence")):
        check = commands.add_parser(name, help=description)
        check.add_argument("run_id")
        check.add_argument("--repo", type=Path, required=True)
        check.add_argument("--check", choices=(verification.CHECK, behavior.CHECK), required=True,
                           help="blob-sha256 for file integrity or synthetic-clamp for behavior")
        check.add_argument("--input", help="committed input path for blob-sha256")
        check.add_argument("--expected-sha256", help="expected digest for blob-sha256")
    for name, description in (("record-review", "record a developer-confirmed review"),
                              ("review-status", "show review evidence for a Git change")):
        command = commands.add_parser(name, help=description)
        command.add_argument("--repo", type=Path, required=True)
        command.add_argument("--base", required=True)
        command.add_argument("--target", required=True)
        if name == "record-review":
            command.add_argument("--decision", choices=review.DECISIONS, required=True)
            command.add_argument("--run", action="append", required=True)
            command.add_argument("--attempt", action="append", default=[])
            command.add_argument("--reason-stdin", action="store_true", required=True,
                                 help="store a disclosure-reviewed reason supplied on stdin")
    show = commands.add_parser("show", help="print the run and its ordered events as JSON")
    show.add_argument("run_id")

    argv = sys.argv[1:] if argv is None else argv
    try:
        args, extra = parser.parse_known_args(argv)
    except _CheckUsageError as exc:
        if str(exc) == "aibb enroll-policy":
            return _enrollment_usage()
        return _check(None, "--json" in argv)
    state_dirs = args.state_dir or []
    args.state_dir = state_dirs[-1] if state_dirs else None
    if args.command == "enroll-policy":
        selections = (state_dirs, args.repo or [], args.policy, args.approve_policy_sha256, args.approve_revision)
        if extra or any(len(values) > 1 for values in selections):
            return _enrollment_usage()
        return _enroll(args)
    if args.command == "check":
        selections = (state_dirs, args.repo or [], args.base, args.target, args.policy)
        if extra or any(len(values) > 1 for values in selections):
            return _check(None, args.json)
        return _check(args, args.json)
    if extra:
        parser.error("unrecognized arguments: " + " ".join(extra))
    if args.state_dir is None:
        args.state_dir = Path(".aibb")
    if args.command == "change-report" and args.include_diff and args.repo is None:
        parser.error("--include-diff requires --repo")
    if args.command == "dashboard" and args.include_sensitive and args.repo is None:
        parser.error("--include-sensitive requires --repo")
    if args.command == "export-pack" and args.approve_sensitive_sharing and args.repo is None:
        parser.error("--approve-sensitive-sharing requires --repo")
    if args.command == "verify-pack":
        try:
            pack.verify(args.path)
        except (ValueError, OSError) as error:
            print(f"Pack verification failed: {error}", file=sys.stderr)
            return 1
        print("Pack files match the manifest. This verifies consistency, not authenticity.")
        return 0
    try:
        release_pair = gate_files = None
        if args.command in ("dashboard", "export-pack") and (args.gate_report or args.gate_policy):
            if len(args.gate_report or []) != 1 or len(args.gate_policy or []) != 1:
                parser.error("supply one --gate-report and one --gate-policy together")
            gate_files = (args.gate_report[0], args.gate_policy[0])
        if args.command in ("dashboard", "export-pack") and any(
                value is not None for value in (args.release_base, args.release_target, args.prior_run, gate_files)):
            if not (args.repo and args.release_base and args.release_target):
                parser.error("release selection requires --repo, --release-base and --release-target")
            release_pair = revision.resolve_pair(args.repo, args.release_base, args.release_target)
        with store.open_store(args.state_dir) as db:
            if args.command == "init":
                print("ready")
            elif args.command == "start":
                print(store.start_run(db, args.stage))
            elif args.command == "event":
                added = store.append_event(db, args.run_id, args.ordinal, args.kind,
                                           alias=args.alias, item_type=args.item_type,
                                           status=args.status, exit_code=args.exit_code)
                print("added" if added else "duplicate")
            elif args.command == "ingest-synthetic":
                outcome = capture.ingest_synthetic(db, args.run_id, sys.stdin.buffer)
                print(outcome)
            elif args.command == "import-session":
                turns = session_import.import_session(db, args.session_id, args.expected_project, args.stage)
                print(json.dumps({"source": "imported_interactive", "turns": turns}))
            elif args.command == "associate-revision":
                added = revision.associate(db, args.run_id, args.repo, args.base, args.target)
                print("added" if added else "duplicate")
            elif args.command == "record-request":
                added = change.record_request(db, args.run_id,
                                              sys.stdin.buffer.read(change.MAX_EXCERPT_BYTES + 1))
                print("added" if added else "duplicate")
            elif args.command == "change-report":
                report_data = change.report(db, args.run_id,
                                            diff_repo=args.repo if args.include_diff else None)
                print(change.render(report_data))
                return int(args.include_diff and report_data["diff"]["status"] != "available")
            elif args.command == "export-pack":
                pack.generate(db, args.output, repo=args.repo,
                              sensitive=args.approve_sensitive_sharing,
                              release_pair=release_pair, prior_run=args.prior_run, gate_files=gate_files)
                print(args.output.resolve())
            elif args.command == "dashboard":
                output = args.output or args.state_dir / "dashboard.html"
                dashboard.generate(db, output, repo=args.repo, sensitive=args.include_sensitive,
                                   release_pair=release_pair, prior_run=args.prior_run, gate_files=gate_files)
                print(output.resolve())
            elif args.command in ("run-test", "verify-test"):
                result = verification.check(db, args.run_id, args.repo, args.input,
                                            args.expected_sha256, execute=args.command == "run-test",
                                            check_name=args.check)
                print(json.dumps(result, sort_keys=True))
                return 0 if result["status"] == "passed" else 1
            elif args.command in ("record-review", "review-status"):
                base, target = revision.resolve_pair(args.repo, args.base, args.target)
                if args.command == "record-review":
                    raw_reason = sys.stdin.buffer.read(review.MAX_REASON_BYTES + 1)
                    if len(raw_reason) > review.MAX_REASON_BYTES:
                        raise ValueError("review reason exceeds 2048 UTF-8 bytes")
                    try:
                        reason = raw_reason.decode("utf-8")
                    except UnicodeDecodeError:
                        raise ValueError("review reason must be UTF-8") from None
                    print(review.record(db, base, target, args.decision, reason,
                                        args.run, args.attempt))
                else:
                    print(json.dumps(review.status(db, base, target), sort_keys=True))
            else:
                print(json.dumps(store.read_run(db, args.run_id), sort_keys=True))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, sqlite3.Error):
        print("could not access recorder storage", file=sys.stderr)
        return 1
    return 0
