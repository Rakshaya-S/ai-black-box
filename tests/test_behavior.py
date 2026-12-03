"""Behavioral verification against reviewed synthetic revisions."""

from hashlib import sha256
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import behavior, review, revision, store, verification


FIXTURES = Path(__file__).parent / "fixtures" / "clamp"


class BehaviorTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.repo = root / "fixture"
        self.repo.mkdir()
        self.state = root / "state"
        self.git("init", "-q", "--template=")

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        return subprocess.check_output(
            ["git", "-C", self.repo, "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.invalid", *args], env=env, text=True,
        ).strip()

    def commit(self, db, name, data):
        (self.repo / behavior.INPUT).write_bytes(data)
        self.git("add", behavior.INPUT)
        self.git("commit", "-qm", name)
        run = store.start_run(db, "test")
        revision.associate(db, run, self.repo, "HEAD", "HEAD")
        return run

    def check(self, db, run, execute=True):
        return verification.check(db, run, self.repo,
                                  execute=execute, check_name=behavior.CHECK)

    def test_pass_fail_pass_and_review_history(self):
        history = []
        with store.open_store(self.state) as db:
            for name, outcome, reason in (
                ("a", "passed", "behavior_matched"),
                ("b", "failed", "assertion_failed"),
                ("c", "passed", "behavior_matched"),
            ):
                data = (FIXTURES / f"{name}.py").read_bytes()
                run = self.commit(db, name, data)
                # A working-tree implementation would raise if accidentally used.
                (self.repo / behavior.INPUT).write_text("raise RuntimeError('PRIVATE_DIRTY_CANARY')")
                self.assertEqual(self.check(db, run, False)["status"],
                                 "missing" if name == "a" else "stale")
                if name == "b":
                    # A file digest match can coexist with a behavioral failure.
                    same_bytes = verification.check(db, run, self.repo, behavior.INPUT,
                                                    sha256(data).hexdigest(), execute=True)
                    self.assertEqual(same_bytes["status"], "passed")
                    self.assertEqual(self.check(db, run, False)["status"], "stale")
                result = self.check(db, run)
                self.assertEqual((result["status"], result["reason"]), (outcome, reason))
                row = store.read_run(db, run)["test_attempts"][-1]
                oid = self.git("rev-parse", "HEAD")
                self.assertEqual(row["target_commit"], oid)
                self.assertEqual(row["input_sha256"], sha256(data).hexdigest())
                self.assertEqual(row["check_name"], behavior.CHECK)
                self.assertLessEqual(row["started_at"], row["finished_at"])
                history.append((run, row))
                review_id = review.record(db, oid, oid, "approved" if outcome == "passed"
                                          else "changes_requested", "Synthetic fixture reviewed",
                                          [run], [row["id"]])
                recorded_review = review.status(db, oid, oid)
                self.assertEqual(recorded_review["current_review_id"], review_id)
                self.assertEqual(recorded_review["history"][-1]["attempt_ids"], [row["id"]])
        with store.open_store(self.state) as db:
            for run, row in history:
                self.assertEqual(self.check(db, run, False)["attempt_id"], row["id"])
        self.assertEqual(len({r["id"] for _, r in history}), 3)
        self.assertEqual(len({r["definition_sha256"] for _, r in history}), 1)
        for path in self.state.iterdir():
            self.assertNotIn(b"PRIVATE_DIRTY_CANARY", path.read_bytes())

    def test_unreviewed_blob_never_reaches_executor(self):
        with store.open_store(self.state) as db:
            run = self.commit(db, "unreviewed", b"raise RuntimeError('PRIVATE_BLOB_CANARY')\n")
            with patch.object(verification, "_run_program") as runner:
                self.assertEqual(self.check(db, run, False)["reason"], "input_not_reviewed")
                result = self.check(db, run)
                self.assertEqual((result["status"], result["reason"]),
                                 ("unverified", "input_not_reviewed"))
                self.assertEqual(self.check(db, run, False), result)
                runner.assert_not_called()
        for path in self.state.iterdir():
            self.assertNotIn(b"PRIVATE_BLOB_CANARY", path.read_bytes())

    def test_incomplete_and_zero_tests_cannot_pass(self):
        with store.open_store(self.state) as db:
            run = self.commit(db, "a", (FIXTURES / "a.py").read_bytes())
            self.assertEqual(self.check(db, run)["status"], "passed")
            for options, status, reason in (
                ({"side_effect": subprocess.TimeoutExpired("fixture", 1)}, "incomplete", "timeout"),
                ({"side_effect": KeyboardInterrupt()}, "incomplete", "interrupted"),
                ({"side_effect": OSError()}, "unverified", "runner_error"),
                ({"return_value": -15}, "incomplete", "signal"),
                ({"return_value": 0}, "unverified", "runner_error"),
            ):
                with self.subTest(reason=reason), patch.object(verification, "_run_program", **options):
                    result = self.check(db, run)
                    self.assertEqual((result["status"], result["reason"]), (status, reason))
                    self.assertEqual(self.check(db, run, False), result)
            load_suite = "unittest.defaultTestLoader.loadTestsFromTestCase(ClampTest)"
            empty_suite = behavior.PROGRAM.replace(load_suite, "unittest.TestSuite()")
            partial_suite = behavior.PROGRAM.replace(
                load_suite, "unittest.TestSuite([ClampTest('test_interior')])"
            )
            for source, reason in ((empty_suite, "zero_tests"), (partial_suite, "runner_error"),
                                   ("raise RuntimeError('runner setup failed')", "runner_error")):
                with self.subTest(reason=reason), patch.object(behavior, "PROGRAM", source):
                    result = self.check(db, run)
                    self.assertEqual((result["status"], result["reason"]), ("unverified", reason))
                    self.assertEqual(self.check(db, run, False), result)

    def test_same_bytes_on_a_new_commit_and_definition_changes_require_a_new_attempt(self):
        with store.open_store(self.state) as db:
            data = (FIXTURES / "a.py").read_bytes()
            first_run = self.commit(db, "a", data)
            first = self.check(db, first_run)
            self.assertEqual(first["status"], "passed")
            self.git("commit", "--amend", "-qm", "new commit with the same tree")
            next_run = store.start_run(db, "test")
            revision.associate(db, next_run, self.repo, "HEAD", "HEAD")
            with patch.object(verification, "_run_program") as runner:
                self.assertEqual(self.check(db, next_run, False)["status"], "stale")
                with patch.object(behavior, "PROGRAM", behavior.PROGRAM + "\n"):
                    self.assertEqual(self.check(db, first_run, False)["status"], "stale")
                self.assertEqual(self.check(db, first_run, False), first)
                runner.assert_not_called()

    def test_interrupted_input_read_preserves_history(self):
        with store.open_store(self.state) as db:
            run = self.commit(db, "a", (FIXTURES / "a.py").read_bytes())
            first = self.check(db, run)
            self.assertEqual(first["status"], "passed")

            def interrupt(*args):
                with store.open_store(self.state) as observer:
                    pending = store.read_run(observer, run)["test_attempts"][-1]
                    self.assertEqual((pending["outcome"], pending["reason"]),
                                     ("incomplete", "pending"))
                    self.assertIsNone(pending["input_sha256"])
                    self.assertIsNone(pending["finished_at"])
                raise KeyboardInterrupt

            with patch.object(verification, "_input", side_effect=interrupt):
                result = self.check(db, run)
            self.assertEqual((result["status"], result["reason"]), ("incomplete", "interrupted"))
            self.assertEqual(self.check(db, run, False), result)
            rows = store.read_run(db, run)["test_attempts"]
            self.assertEqual([row["id"] for row in rows], [first["attempt_id"], result["attempt_id"]])
            self.assertIsNone(rows[-1]["input_sha256"])
            self.assertIsNotNone(rows[-1]["finished_at"])
