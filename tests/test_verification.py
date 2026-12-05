"""Independent checker tests. Git inputs and associations are synthetic."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import revision, store, verification


class VerificationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "fixture"
        self.state = self.root / "state"
        self.repo.mkdir()
        self.git("init", "--quiet", "--template=")
        self.name = "PRIVATE_INPUT_CANARY"
        self.data = b"PRIVATE_CONTENT_CANARY"
        (self.repo / self.name).write_bytes(self.data)
        (self.repo / "link").symlink_to(self.name)
        self.git("add", "--", self.name, "link")
        self.git("commit", "-qm", "fixture")
        self.target = self.git("rev-parse", "HEAD")
        self.expected = sha256(self.data).hexdigest()
        with store.open_store(self.state) as db:
            self.run_id = self.associate(db)

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        return subprocess.check_output(
            ["git", "-C", self.repo, "-c", "user.name=Fixture", "-c",
             "user.email=fixture@example.invalid", *args], env=env, text=True,
        ).strip()

    def associate(self, db):
        run = store.start_run(db, "test")
        revision.associate(db, run, self.repo, self.target, "HEAD")
        return run

    def check(self, db, execute=False, run=None, path=None, expected=None):
        return verification.check(db, run or self.run_id, self.repo, path or self.name,
                                  expected or self.expected, execute=execute)

    def test_exact_commit_dirty_worktree_and_changed_head(self):
        with store.open_store(self.state) as db:
            store.append_event(db, self.run_id, 1, "item.completed",
                               item_type="command_execution", status="completed", exit_code=0)
            self.assertEqual(self.check(db)["status"], "missing")
            (self.repo / self.name).write_text("dirty")
            self.assertEqual(self.check(db, True)["status"], "passed")
            self.assertEqual((self.repo / self.name).read_text(), "dirty")
            another = self.associate(db)
            self.assertEqual(self.check(db, run=another)["status"], "passed")
            self.git("commit", "-qam", "changed input")
            newer = self.associate(db)
            self.assertEqual(self.check(db, run=newer)["status"], "stale")
            self.assertEqual(self.check(db, True, run=newer)["status"], "failed")
            self.assertEqual(self.check(db, run=newer)["status"], "failed")
            self.assertEqual(self.check(db)["status"], "passed")

    def test_definition_input_and_history(self):
        with store.open_store(self.state) as db:
            first = self.check(db, True)
            self.assertEqual(self.check(db, expected="0"*64)["status"], "stale")
            with patch.object(verification, "PROGRAM", verification.PROGRAM + "\n"):
                self.assertEqual(self.check(db)["status"], "stale")
            with patch.object(verification, "_input", return_value=b"different"):
                self.assertEqual(self.check(db)["status"], "stale")
            second = self.check(db, True)
            self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        with store.open_store(self.state) as db:
            rows = store.read_run(db, self.run_id)["test_attempts"]
            self.assertEqual([r["id"] for r in rows], [first["attempt_id"], second["attempt_id"]])
            for row in rows:
                self.assertEqual(row["target_commit"], self.target)
                self.assertEqual(row["input_sha256"], self.expected)
                self.assertEqual(row["exit_code"], 0)
                self.assertLessEqual(row["started_at"], row["finished_at"])

    def test_other_definition_does_not_displace_exact_evidence(self):
        with store.open_store(self.state) as db:
            first = self.check(db, True)
            self.assertEqual(self.check(db, True, expected="0" * 64)["status"], "failed")
            self.assertEqual(self.check(db), first)

    def test_unavailable_inputs_and_unsupported_scope(self):
        with store.open_store(self.state) as db:
            self.assertEqual(self.check(db, True, run=store.start_run(db, "test"))["status"],
                             "unverified")
            for path in ("missing", "link"):
                with self.subTest(path=path):
                    self.assertEqual(self.check(db, True, path=path)["status"], "unverified")
                    self.assertEqual(self.check(db, path=path)["status"], "unverified")
            with self.assertRaises(ValueError):
                self.check(db, True, path="../outside")
            rows = store.read_run(db, self.run_id)["test_attempts"]
            self.assertTrue(all(r["exit_code"] is None and r["input_sha256"] is None for r in rows))

    def test_timeout_interruption_and_runner_error_supersede_pass(self):
        with store.open_store(self.state) as db:
            self.assertEqual(self.check(db, True)["status"], "passed")
            for error, state in [(subprocess.TimeoutExpired("fixture", 1), "incomplete"),
                                 (FileNotFoundError(), "unverified")]:
                with patch.object(verification, "_execute", side_effect=error):
                    self.assertEqual(self.check(db, True)["status"], state)
                self.assertEqual(self.check(db)["status"], state)
            for code, state in [(-15, "incomplete"), (1, "unverified")]:
                with patch.object(verification, "_execute", return_value=code):
                    self.assertEqual(self.check(db, True)["status"], state)
            with patch.object(verification, "_execute", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    self.check(db, True)
        with store.open_store(self.state) as db:
            self.assertEqual(self.check(db)["status"], "incomplete")
            last = store.read_run(db, self.run_id)["test_attempts"][-1]
            self.assertIsNone(last["finished_at"])

    def test_real_timeout_of_controlled_child(self):
        with store.open_store(self.state) as db, patch.object(verification, "TIMEOUT", 0.1):
            with patch.object(verification, "PROGRAM", "import time; time.sleep(5)"):
                self.assertEqual(self.check(db, True)["reason"], "timeout")
                self.assertEqual(self.check(db)["status"], "incomplete")

    def test_late_completion_of_older_attempt_cannot_hide_newer_failure(self):
        with store.open_store(self.state) as db:
            def finish_older(*args):
                with store.open_store(self.state) as second:
                    self.assertEqual(self.check(second)["status"], "incomplete")
                    with patch.object(verification, "_execute", return_value=42):
                        self.assertEqual(self.check(second, True)["status"], "failed")
                return 0

            with patch.object(verification, "_execute", side_effect=finish_older):
                self.assertEqual(self.check(db, True)["status"], "passed")
            self.assertEqual(self.check(db)["status"], "failed")
            self.assertEqual(len(store.read_run(db, self.run_id)["test_attempts"]), 2)

    def test_isolated_child_and_private_persistence(self):
        original_run = subprocess.run
        observed = []

        def observe(argv, **kwargs):
            if argv[0] == sys.executable:
                observed.append(kwargs["cwd"])
                self.assertEqual(kwargs["env"], {})
                self.assertEqual(list(Path(kwargs["cwd"]).iterdir()), [])
                self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
                self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
            return original_run(argv, **kwargs)

        with patch.dict(os.environ, {"EXAMPLE_TOKEN": "PRIVATE_ENV_CANARY"}):
            with patch.object(subprocess, "run", side_effect=observe), store.open_store(self.state) as db:
                self.assertEqual(self.check(db, True)["status"], "passed")
                self.assertNotIn("PRIVATE_", json.dumps(store.read_run(db, self.run_id)))
        self.assertEqual(len(observed), 1)
        self.assertFalse(Path(observed[0]).exists())
        for file in self.state.iterdir():
            self.assertNotIn(b"PRIVATE_", file.read_bytes())

    def test_version_two_migration_and_cli(self):
        # Reconstruct the preceding schema with its existing association.
        with sqlite3.connect(self.state / "evidence.sqlite3") as db:
            for table in ("approved_requests", "review_attempts", "review_runs", "reviews"):
                db.execute(f"DROP TABLE {table}")
            db.execute("DROP TABLE test_attempts")
            db.execute("PRAGMA user_version = 2")
        for command, status, code in [("verify-test", "missing", 1), ("run-test", "passed", 0),
                                      ("verify-test", "passed", 0)]:
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "aibb", "--state-dir", self.state, command,
                 self.run_id, "--repo", self.repo, "--check", "blob-sha256",
                 "--input", self.name, "--expected-sha256", self.expected],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["status"], status)
        with store.open_store(self.state) as db:
            self.assertEqual(len(store.read_run(db, self.run_id)["test_attempts"]), 1)
