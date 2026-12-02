"""Synthetic foundation checks. No Codex or Git child process is used."""

import json
import sqlite3
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from aibb.store import append_event, open_store, read_run, start_run


class FoundationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "private"

    def test_init_reopen_and_retry(self):
        with open_store(self.state) as db:
            first = start_run(db, "build")
            self.assertEqual(UUID(first).version, 4)
            append_event(db, first, 1, "thread.started", alias=1)
        with open_store(self.state) as db:
            second = start_run(db, "build")
            self.assertNotEqual(first, second)
            run = read_run(db, first)
            self.assertEqual((run["stage"], run["source"], run["state"]),
                             ("build", "synthetic", "incomplete"))
            self.assertEqual(run["events"][0]["alias"], 1)
            self.assertEqual(read_run(db, second)["events"], [])

    def test_replay_conflict_and_command_failure(self):
        with open_store(self.state) as db:
            run = start_run(db, "test")
            command = dict(alias=1, item_type="command_execution", status="failed", exit_code=1)
            self.assertTrue(append_event(db, run, 1, "item.completed", **command))
            self.assertTrue(append_event(db, run, 2, "turn.completed"))
            self.assertFalse(append_event(db, run, 1, "item.completed", **command))
            self.assertFalse(append_event(db, run, 2, "turn.completed"))
            with self.assertRaisesRegex(ValueError, "conflicting"):
                append_event(db, run, 1, "item.completed", **{**command, "exit_code": 2})
            with self.assertRaisesRegex(ValueError, "terminal"):
                append_event(db, run, 3, "error")
            saved = read_run(db, run)
            self.assertEqual(saved["state"], "completed")
            self.assertEqual([e["ordinal"] for e in saved["events"]], [1, 2])
            self.assertEqual(saved["events"][0]["exit_code"], 1)

    def test_terminal_failure_gap_and_unknown_run(self):
        with open_store(self.state) as db:
            run = start_run(db, "build")
            with self.assertRaisesRegex(ValueError, "unknown run"):
                append_event(db, "missing", 1, "turn.failed")
            with self.assertRaisesRegex(ValueError, "consecutive"):
                append_event(db, run, 2, "turn.completed")
            self.assertEqual(read_run(db, run)["state"], "incomplete")
            append_event(db, run, 1, "error")
            self.assertEqual(read_run(db, run)["state"], "incomplete")
            append_event(db, run, 2, "turn.failed")
            self.assertEqual(read_run(db, run)["state"], "failed")

    def test_invalid_input_never_persisted(self):
        marker = "SYNTHETIC_PRIVATE_MARKER"
        with open_store(self.state) as db:
            with self.assertRaises(ValueError):
                start_run(db, marker)
            run = start_run(db, "plan")
            for ordinal, kind, fields in [
                (1, marker, {}), (1, "item.completed", {"alias": marker}),
                (1, "item.completed", {"item_type": marker}),
                (1, "item.completed", {"status": marker}),
                (1, "item.completed", {"item_type": "command_execution", "exit_code": True}),
                (1, "turn.completed", {"exit_code": 0}),
                (0, "turn.started", {}), (True, "turn.started", {}),
            ]:
                with self.subTest(ordinal=ordinal, kind=kind, fields=fields):
                    with self.assertRaises(ValueError):
                        append_event(db, run, ordinal, kind, **fields)
            with self.assertRaises(TypeError):
                append_event(db, run, 1, "error", raw_output=marker)
            self.assertEqual(read_run(db, run)["events"], [])
        for path in self.state.iterdir():
            self.assertNotIn(marker.encode(), path.read_bytes())

    def test_terminal_update_rolls_back_with_event(self):
        with open_store(self.state) as db:
            run = start_run(db, "test")
            db.execute("CREATE TEMP TRIGGER interrupt BEFORE UPDATE ON runs "
                       "BEGIN SELECT RAISE(ABORT, 'synthetic interruption'); END")
            with self.assertRaises(sqlite3.IntegrityError):
                append_event(db, run, 1, "turn.completed")
        with open_store(self.state) as db:
            self.assertEqual(read_run(db, run)["events"], [])
            self.assertEqual(read_run(db, run)["state"], "incomplete")
            self.assertTrue(append_event(db, run, 1, "turn.completed"))

    def test_two_writers_replaying_same_event(self):
        with open_store(self.state) as db:
            run = start_run(db, "test")

        def append():
            with open_store(self.state) as db:
                return append_event(db, run, 1, "thread.started", alias=1)

        with ThreadPoolExecutor(max_workers=2) as pool:
            writers = [pool.submit(append) for _ in range(2)]
            self.assertCountEqual([w.result() for w in writers], [True, False])

    def test_private_storage(self):
        with open_store(self.state):
            self.assertEqual(self.state.stat().st_mode & 0o077, 0)
            self.assertEqual((self.state / "evidence.sqlite3").stat().st_mode & 0o077, 0)
        link = self.root / "link"
        link.symlink_to(self.state)
        with self.assertRaises(ValueError), open_store(link):
            self.fail("accepted a state directory symlink")
        self.state.chmod(0o755)
        with self.assertRaises(ValueError), open_store(self.state):
            self.fail("accepted shared directory")

    def test_unrecognized_database_preserved(self):
        self.state.mkdir(mode=0o700)
        path = self.state / "evidence.sqlite3"
        path.touch(mode=0o600)
        other = sqlite3.connect(path)
        try:
            other.execute("CREATE TABLE existing (value INTEGER)")
            with self.assertRaisesRegex(ValueError, "unrecognized"), open_store(self.state):
                self.fail("accepted unrelated database")
            self.assertEqual(other.execute("SELECT name FROM sqlite_master").fetchall(),
                             [("existing",)])
        finally:
            other.close()

    def test_cli_end_to_end(self):
        def cli(*args, success=True):
            result = subprocess.run([sys.executable, "-B", "-m", "aibb", "--state-dir",
                                     str(self.state), *args], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
            return result.stdout.strip()

        self.assertEqual(cli("init"), "ready")
        run = cli("start", "--stage", "build")
        self.assertEqual(cli("event", run, "1", "turn.started"), "added")
        self.assertEqual(cli("event", run, "1", "turn.started"), "duplicate")
        cli("event", run, "1", "turn.failed", success=False)
        self.assertEqual(json.loads(cli("show", run))["state"], "incomplete")
