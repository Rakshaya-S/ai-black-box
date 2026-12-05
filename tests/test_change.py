"""Prompt-to-diff reports over disposable synthetic Git history."""

from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import behavior, change, review, revision, store, verification


class ChangeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.state = root / "state"
        self.repo = root / "fixture"
        self.repo.mkdir()
        self.git("init", "-q", "--template=")

    def git(self, *args):
        return revision._git(
            self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            *args, error="synthetic Git operation failed", timeout=10,
        ).decode().strip()

    def cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, "-B", "-m", "aibb", "--state-dir", self.state, *args],
            input=input_text, capture_output=True, text=True,
        )

    def test_committed_report_with_verification_and_review_history(self):
        self.git("commit", "--allow-empty", "-qm", "baseline")
        base = self.git("rev-parse", "HEAD")
        history = []
        with store.open_store(self.state) as db:
            for variant, expected in (("a", "passed"), ("b", "failed"), ("c", "passed")):
                fixture = Path(__file__).parent / "fixtures" / "clamp" / f"{variant}.py"
                (self.repo / "clamp.py").write_bytes(fixture.read_bytes())
                self.git("add", "clamp.py")
                self.git("commit", "-qm", variant)
                run = store.start_run(db, "build")
                revision.associate(db, run, self.repo, base, "HEAD")
                target = self.git("rev-parse", "HEAD")
                change.record_request(db, run, b"Clamp the value to 0 through 100.")
                attempt = verification.check(db, run, self.repo, execute=True, check_name=behavior.CHECK)
                self.assertEqual(attempt["status"], expected)
                decision = "approved" if expected == "passed" else "changes_requested"
                review_id = review.record(db, base, target, decision, "Fixture reviewed.",
                                          [run], [attempt["attempt_id"]])
                history.append((run, target, expected, review_id))
                base = target
            (self.repo / "clamp.py").write_text("PRIVATE_DIRTY_CANARY")
            for run, target, expected, review_id in history:
                with patch.object(revision, "diff") as diff:
                    self.assertEqual(change.report(db, run)["diff"], {"status": "omitted"})
                    diff.assert_not_called()
                report = change.report(db, run, diff_repo=self.repo)
                self.assertEqual(report["revision"]["target_commit"], target)
                self.assertEqual(report["verification_history"][0]["outcome"], expected)
                self.assertEqual([r["id"] for r in report["reviews"]], [review_id])
                self.assertEqual(report["diff"]["files"][0]["path"], "clamp.py")
                self.assertNotIn("PRIVATE_DIRTY_CANARY", report["diff"]["patch"])
            self.assertEqual(report["diff"]["files"][0]["deletions"], 1)
            self.assertIn("-    return max(0, value)", report["diff"]["patch"])
            self.assertIn("+    if value > 100:", report["diff"]["patch"])
            self.assertEqual(change.report(db, run, diff_repo=self.repo / "missing")["diff"],
                             {"status": "unavailable"})
        local = self.cli("change-report", run, "--repo", self.repo, "--include-diff")
        self.assertEqual(local.returncode, 0, local.stderr)
        for phrase in ("synthetic", "developer_confirmed", "Clamp the value", "behavior_matched",
                       "linked to this run", "+    if value > 100:"):
            self.assertIn(phrase, local.stdout)
        for file in self.state.iterdir():
            self.assertNotIn(b"return max(0, value)", file.read_bytes())

    def test_migrate_version_four_and_record_only_approved_excerpt(self):
        with store.open_store(self.state) as db:
            run = store.start_run(db, "build")
        with sqlite3.connect(self.state / "evidence.sqlite3") as db:
            db.execute("DROP TABLE approved_requests")
            db.execute("PRAGMA user_version = 4")
        command = ("record-request", run)
        self.assertEqual(self.cli(*command, input_text="Unapproved").returncode, 2)
        added = self.cli(*command, "--approved-stdin", input_text="Approved\x1b[31m\n")
        self.assertEqual(added.stdout.strip(), "added", added.stderr)
        with store.open_store(self.state) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 5)
            self.assertFalse(change.record_request(db, run, b"Approved\x1b[31m"))
            for unknown, excerpt in ((run, b"Unapproved"), ("missing", b"Approved"), (run, b"\xff"),
                                     (run, b"x" * 4097), (run, b"\0")):
                with self.subTest(excerpt=excerpt[:10]), self.assertRaises(ValueError):
                    change.record_request(db, unknown, excerpt)
            result = change.report(db, run)
            self.assertEqual(result["request"]["source"], "developer_confirmed")
            self.assertEqual(result["diff"], {"status": "no_association"})
            self.assertNotIn("request", store.read_run(db, run))
            rendered = change.render(result)
            self.assertIn(r"Approved\x1b[31m", rendered)
            self.assertNotIn("\x1b", rendered)
            self.assertNotIn("Unapproved", rendered)
