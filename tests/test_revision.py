"""Git revision checks against disposable synthetic repositories."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from aibb import revision, store


class RevisionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "PRIVATE_REPOSITORY_CANARY"
        self.state = self.root / "state"
        self.git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.repo.mkdir()
        self.git("init", "--quiet", "--template=", "--initial-branch=fixture")
        self.git("config", "user.name", "Synthetic Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.file = self.repo / "PRIVATE_FILE_CANARY"
        self.base = self.commit("PRIVATE_CONTENT_CANARY")
        self.target = self.commit("second")

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], env=self.git_env,
                              capture_output=True, check=True, text=True).stdout.strip()

    def commit(self, content):
        self.file.write_text(content)
        self.git("add", "--", self.file.name)
        self.git("commit", "--quiet", "-m", "synthetic revision")
        return self.git("rev-parse", "HEAD")

    def test_cli_resolves_revisions_and_keeps_state_private(self):
        self.git("remote", "add", "origin", "https://example.invalid/PRIVATE_REMOTE_CANARY")
        (self.repo / "PRIVATE_UNTRACKED_CANARY").write_text("PRIVATE_CONTENT_CANARY")
        with store.open_store(self.state) as db:
            run = store.start_run(db, "build")
        result = subprocess.run(
            [sys.executable, "-B", "-m", "aibb", "--state-dir", self.state,
             "associate-revision", run, "--repo", self.repo, "--base", self.base[:12],
             "--target", "fixture"], capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout, "added\n")
        with store.open_store(self.state) as db:
            observed = store.read_run(db, run)["revision"]
            self.assertEqual(observed["base_commit"], self.base)
            self.assertEqual(observed["target_commit"], self.target)
            self.assertEqual(observed["observed_head"], self.target)
            self.assertIs(observed["worktree_dirty"], True)
            self.assertNotIn("PRIVATE_", json.dumps(observed))
            self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
        for path in self.state.iterdir():
            self.assertNotIn(b"PRIVATE_", path.read_bytes())

    def test_duplicate_conflict_and_head_change_keep_original(self):
        with store.open_store(self.state) as db:
            run = store.start_run(db, "build")
            self.assertTrue(revision.associate(db, run, self.repo, "HEAD~1", "HEAD"))
            original = store.read_run(db, run)["revision"]
            self.assertIs(original["worktree_dirty"], False)
            new_head = self.commit("third")
            self.file.write_text("working tree edit")
            self.assertFalse(revision.associate(db, run, self.repo, self.base, self.target))
            with self.assertRaisesRegex(ValueError, "conflicting"):
                revision.associate(db, run, self.repo, self.base, "HEAD")
            self.assertEqual(store.read_run(db, run)["revision"], original)
            other = store.start_run(db, "build")
            revision.associate(db, other, self.repo, self.target, "HEAD")
            self.assertEqual(store.read_run(db, other)["revision"]["observed_head"], new_head)
            self.assertTrue(store.read_run(db, other)["revision"]["worktree_dirty"])

    def test_invalid_repository_revision_and_run(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.git("tag", "fixture", self.base)
        with store.open_store(self.state) as db:
            run = store.start_run(db, "build")
            with self.assertRaisesRegex(ValueError, "worktree root"):
                revision.associate(db, run, self.root, self.base, self.target)
            for invalid in ("missing", "fixture", "--all", tree):
                with self.subTest(target=invalid), self.assertRaisesRegex(ValueError, "revision"):
                    revision.associate(db, run, self.repo, self.base, invalid)
            with self.assertRaisesRegex(ValueError, "unknown run"):
                revision.associate(db, "missing", self.repo, self.base, self.target)
            self.assertIsNone(store.read_run(db, run)["revision"])

    def test_version_one_database_is_migrated(self):
        self.state.mkdir(mode=0o700)
        path = self.state / "evidence.sqlite3"
        path.touch(mode=0o600)
        db = sqlite3.connect(path)
        with db:
            db.execute(store.RUN_SCHEMA)
            db.execute(store.EVENT_SCHEMA)
            db.execute("PRAGMA user_version = 1")
            db.execute("INSERT INTO runs VALUES (?, ?, 'synthetic', 'build', 'incomplete')",
                       ("existing-run", "2026-12-02T00:00:00+00:00"))
            db.execute("INSERT INTO events (run_id, ordinal, kind) "
                       "VALUES ('existing-run', 1, 'thread.started')")
        db.close()
        with store.open_store(self.state) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 5)
            run = "existing-run"
            self.assertIsNone(store.read_run(db, run)["revision"])
            self.assertTrue(revision.associate(db, run, self.repo, self.base, self.target))
            self.assertEqual(len(store.read_run(db, run)["events"]), 1)
