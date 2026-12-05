"""Review decisions over disposable Git and SQLite fixtures."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from aibb import review, revision, store, verification


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.repo = root / "PRIVATE_REPO_CANARY"
        self.repo.mkdir()
        self.state = root / "state"
        self.git("init", "-q", "--template=")
        (self.repo / "sample").write_text("before")
        self.git("add", "sample")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "sample").write_text("PRIVATE_CONTENT_CANARY")
        self.git("commit", "-qam", "change")
        self.target = self.git("rev-parse", "HEAD")
        with store.open_store(self.state) as db:
            self.run = self.associate(db)
            self.attempt = self.check(db, self.run)

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        return subprocess.check_output(
            ["git", "-C", self.repo, "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.invalid", *args], text=True, env=env,
        ).strip()

    def associate(self, db, base=None):
        run = store.start_run(db, "build")
        revision.associate(db, run, self.repo, base or self.base, "HEAD")
        return run

    def check(self, db, run):
        digest = sha256(b"PRIVATE_CONTENT_CANARY").hexdigest()
        return verification.check(db, run, self.repo, "sample", digest,
                                  execute=True)["attempt_id"]

    def cli(self, command, *args, target="HEAD", reason=None):
        return subprocess.run(
            [sys.executable, "-B", "-m", "aibb", "--state-dir", self.state,
             command, "--repo", self.repo, "--base", self.base, "--target", target, *args],
            input=reason or "", capture_output=True, text=True,
        )

    def test_cli_review_history_persistence_and_privacy(self):
        with sqlite3.connect(self.state / "evidence.sqlite3") as db:
            for table in ("approved_requests", "review_attempts", "review_runs", "reviews"):
                db.execute(f"DROP TABLE {table}")
            db.execute("PRAGMA user_version = 3")
        self.assertEqual(json.loads(self.cli("review-status").stdout)["status"], "missing")
        with store.open_store(self.state) as db:
            other = self.associate(db)
        ids = []
        for decision in review.DECISIONS:
            result = self.cli("record-review", "--decision", decision, "--run", self.run,
                              "--run", other, "--attempt", self.attempt, "--reason-stdin",
                              reason="Approved disclosure <fixture> & context")
            self.assertEqual(result.returncode, 0, result.stderr)
            ids.append(result.stdout.strip())
        result = json.loads(self.cli("review-status").stdout)
        self.assertEqual(result["status"], "recorded")
        self.assertEqual(result["current_review_id"], ids[-1])
        self.assertEqual([entry["id"] for entry in result["history"]], ids)
        for decision, entry in zip(review.DECISIONS, result["history"]):
            self.assertEqual(entry["decision"], decision)
            self.assertEqual(entry["source"], "developer_confirmed")
            self.assertEqual(entry["run_ids"], [self.run, other])
            self.assertEqual(entry["attempt_ids"], [self.attempt])
            self.assertEqual(entry["reason"], "Approved disclosure <fixture> & context")
            self.assertEqual(datetime.fromisoformat(entry["recorded_at"]).tzinfo, timezone.utc)
        self.assertNotIn("PRIVATE_", json.dumps(result))
        for path in self.state.iterdir():
            self.assertNotIn(b"PRIVATE_", path.read_bytes())

    def test_invalid_associations_are_atomic(self):
        with store.open_store(self.state) as db:
            unlinked = store.start_run(db, "build")
            other_base = self.associate(db, self.target)
            unrelated = self.associate(db)
            unrelated_attempt = self.check(db, unrelated)
            self.git("commit", "--amend", "-qm", "new revision")
            changed = self.associate(db)
            for runs, attempts in (
                ([unlinked], []), ([other_base], []), ([changed], []),
                ([self.run, self.run], []), ([self.run], ["unknown"]),
                ([self.run], [unrelated_attempt]), ([self.run], [self.attempt, self.attempt]),
            ):
                with self.subTest(runs=runs, attempts=attempts), self.assertRaises(ValueError):
                    review.record(db, self.base, self.target, "approved", "fixture", runs, attempts)
            for table in ("reviews", "review_runs", "review_attempts"):
                self.assertEqual(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)

    def test_amend_requires_new_review(self):
        with store.open_store(self.state) as db:
            saved = review.record(db, self.base, self.target, "approved", "fixture",
                                  [self.run], [])
        self.git("commit", "--amend", "-qm", "amended with identical tree")
        status = json.loads(self.cli("review-status").stdout)
        self.assertEqual(status["status"], "outdated")
        self.assertNotEqual(status["target_commit"], self.target)
        self.assertIsNone(status["current_review_id"])
        self.assertEqual(status["history"], [])
        prior = json.loads(self.cli("review-status", target=self.target).stdout)
        self.assertEqual(prior["current_review_id"], saved)
