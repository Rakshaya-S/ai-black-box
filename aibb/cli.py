"""Command-line interface for the synthetic recorder foundation."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import capture, revision, store, verification


def main(argv=None):
    parser = argparse.ArgumentParser(prog="aibb", description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=Path(".aibb"),
                        help="private state directory (default: .aibb)")
    commands = parser.add_subparsers(dest="command", required=True)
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
    link = commands.add_parser("associate-revision", help="link a run to two Git commits")
    link.add_argument("run_id")
    link.add_argument("--repo", type=Path, required=True, help="Git worktree root")
    link.add_argument("--base", required=True)
    link.add_argument("--target", required=True)
    for name, description in (("run-test", "execute the named independent check"),
                              ("verify-test", "derive status from recorded evidence")):
        check = commands.add_parser(name, help=description)
        check.add_argument("run_id")
        check.add_argument("--repo", type=Path, required=True)
        check.add_argument("--check", choices=(verification.CHECK,), required=True)
        check.add_argument("--input", required=True, help="regular file in the associated commit")
        check.add_argument("--expected-sha256", required=True)
    show = commands.add_parser("show", help="print the run and its ordered events as JSON")
    show.add_argument("run_id")

    args = parser.parse_args(argv)
    try:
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
            elif args.command == "associate-revision":
                added = revision.associate(db, args.run_id, args.repo, args.base, args.target)
                print("added" if added else "duplicate")
            elif args.command in ("run-test", "verify-test"):
                result = verification.check(db, args.run_id, args.repo, args.input,
                                            args.expected_sha256, execute=args.command == "run-test")
                print(json.dumps(result, sort_keys=True))
                return 0 if result["status"] == "passed" else 1
            else:
                print(json.dumps(store.read_run(db, args.run_id), sort_keys=True))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, sqlite3.Error):
        print("could not access recorder storage", file=sys.stderr)
        return 1
    return 0
