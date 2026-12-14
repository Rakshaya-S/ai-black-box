"""Release foundation checks use disposable repositories and policies only."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import gate, policy, revision, store, verification


class CandidateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "PRIVATE_REPO"
        self.repo.mkdir()
        self.git("init", "-q", "--template=", "-b", "fixture")
        self.file = self.repo / "PRIVATE_TRACKED"
        self.file.write_text("first")
        (self.repo / ".gitignore").write_text(".aibb/\n")
        self.git("add", ".")
        self.base = self.commit()
        self.file.write_text("second")
        self.git("add", ".")
        self.target = self.commit()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", self.repo, "-c", "user.name=Fixture", "-c",
             "user.email=fixture@example.invalid", *args],
            env=dict(PATH=os.defpath, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"),
            stderr=subprocess.PIPE, text=True).strip()

    def commit(self, *args):
        self.git("commit", "-q", "-m", "fixture", *args)
        return self.git("rev-parse", "HEAD")

    def test_exact_candidate_including_detached_head(self):
        expected = gate.Candidate(self.base, self.target)
        self.assertEqual(gate.select_candidate(self.repo, self.base, "HEAD"), expected)
        self.git("checkout", "--detach", "-q", self.target)
        self.assertEqual(gate.select_candidate(self.repo, self.base, self.target), expected)
        self.assertEqual(gate.inspect_checkout(self.repo), gate.Checkout(self.target, 0, 0, 0))

    def test_new_and_amended_commits_cannot_reuse_target(self):
        original = gate.select_candidate(self.repo, self.base, "HEAD")
        new = self.commit("--allow-empty")
        amended = self.commit("--amend", "--allow-empty", "-m", "different message")
        self.assertNotEqual(new, amended)
        for target in (self.target, new):
            with self.assertRaisesRegex(ValueError, "target_not_head"):
                gate.select_candidate(self.repo, self.base, target)
        self.assertEqual(original.target_commit, self.target)
        self.assertEqual(gate.inspect_checkout(self.repo).head, amended)

    def test_rejects_ambiguous_and_noncommit_inputs(self):
        self.git("tag", "-a", "fixture", "-m", "tag", self.target)
        for bad in (None, "", "--all", self.target[:12], "fixture", "HEAD~1", "0" * 40,
                    self.git("rev-parse", "HEAD^{tree}"), self.git("rev-parse", "refs/tags/fixture")):
            with self.subTest(selector=bad), self.assertRaises(ValueError):
                gate.select_candidate(self.repo, self.base, bad)
        for bad in ("HEAD", "HEAD~1", self.base[:12], self.target, "0" * 40):
            with self.subTest(base=bad), self.assertRaises(ValueError):
                gate.select_candidate(self.repo, bad, self.target)

    def test_observation_is_read_only_and_independent_of_selection(self):
        index = self.repo / ".git/index"
        self.file.write_text("staged")
        self.git("add", ".")
        before = index.read_bytes()
        self.assertEqual(gate.inspect_checkout(self.repo), gate.Checkout(self.target, 1, 0, 0))
        self.file.write_text("edited again")
        (self.repo / "PRIVATE_UNTRACKED\n?").touch()
        nested = self.repo / "nested"
        nested.mkdir()
        (nested / "one").touch()
        (nested / "two").touch()
        self.git("config", "status.showUntrackedFiles", "no")
        observed = gate.inspect_checkout(self.repo)
        self.assertEqual(observed, gate.Checkout(self.target, 1, 1, 3))
        self.assertNotIn("PRIVATE", repr(observed))
        self.assertEqual(gate.select_candidate(self.repo, self.base, "HEAD").target_commit, self.target)
        self.assertEqual(index.read_bytes(), before)
        self.assertEqual(self.file.read_text(), "edited again")
        self.assertFalse((self.repo / ".aibb").exists())

    def test_ignored_untracked_unstaged_and_rename(self):
        (self.repo / ".aibb").mkdir()
        (self.repo / ".aibb/private").touch()
        self.assertEqual(gate.inspect_checkout(self.repo), gate.Checkout(self.target, 0, 0, 0))
        self.file.write_text("unstaged")
        self.assertEqual(gate.inspect_checkout(self.repo), gate.Checkout(self.target, 0, 1, 0))
        self.git("mv", self.file.name, "moved\tfile")
        self.assertEqual(gate.inspect_checkout(self.repo), gate.Checkout(self.target, 2, 1, 0))

    def test_dirty_checkout_does_not_change_recorded_commit_evidence(self):
        with store.open_store(self.root / "state") as db:
            run = store.start_run(db, "test")
            revision.associate(db, run, self.repo, self.base, self.target)
            args = (db, run, self.repo, self.file.name, sha256(b"second").hexdigest())
            result = verification.check(*args, execute=True)
            self.assertEqual(result["status"], "passed")
            before = store.read_run(db, run)
            self.file.write_text("unverified edit")
            self.assertEqual(gate.inspect_checkout(self.repo).unstaged, 1)
            self.assertEqual(verification.check(*args, execute=False), result)
            self.assertEqual(store.read_run(db, run), before)

    def test_linked_worktree_uses_its_own_head_index_and_operation_state(self):
        linked = self.root / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked), self.base)
        (linked / self.file.name).write_text("private edit")
        self.assertEqual(gate.inspect_checkout(linked), gate.Checkout(self.base, 0, 1, 0))
        (self.repo / ".git/MERGE_HEAD").touch()
        self.assertEqual(gate.inspect_checkout(linked).head, self.base)
        with self.assertRaisesRegex(ValueError, "operation_in_progress"):
            gate.inspect_checkout(self.repo)

    def test_non_root_bare_unborn_and_environment(self):
        child = self.repo / "sub"
        child.mkdir()
        bare = self.root / "bare"
        self.git("init", "-q", "--bare", "--template=", str(bare))
        for path in (child, self.root, bare):
            with self.assertRaisesRegex(ValueError, "invalid_worktree"):
                gate.inspect_checkout(path)
        with patch.dict(os.environ, {"GIT_INDEX_FILE": "PRIVATE_INDEX"}):
            with self.assertRaisesRegex(ValueError, "git_environment_override"):
                gate.inspect_checkout(self.repo)
        self.git("checkout", "-q", "--orphan", "empty")
        with self.assertRaisesRegex(ValueError, "head_unavailable"):
            gate.inspect_checkout(self.repo)

    def test_operations_and_index_lock(self):
        for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge",
                       "rebase-apply", "sequencer", "BISECT_START", "index.lock"):
            with self.subTest(marker=marker):
                path = self.repo / ".git" / marker
                path.touch()
                with self.assertRaisesRegex(ValueError, "operation_in_progress|index_locked"):
                    gate.inspect_checkout(self.repo)
                path.unlink()

    def test_unmerged_index_without_merge_marker(self):
        self.git("checkout", "-q", "-b", "other", self.base)
        self.file.write_text("conflict")
        self.git("add", ".")
        self.commit()
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "--squash", "fixture")
        with self.assertRaisesRegex(ValueError, "unmerged_index"):
            gate.inspect_checkout(self.repo)

    def test_index_flags_sparse_checkout_and_submodules(self):
        for flag in ("assume-unchanged", "skip-worktree"):
            self.git("update-index", "--" + flag, self.file.name)
            with self.assertRaisesRegex(ValueError, "unsupported_index_flags"):
                gate.inspect_checkout(self.repo)
            self.git("update-index", "--no-" + flag, self.file.name)
        self.git("config", "core.sparseCheckout", "true")
        with self.assertRaisesRegex(ValueError, "unsupported_sparse_checkout"):
            gate.inspect_checkout(self.repo)
        self.git("config", "core.sparseCheckout", "false")
        self.git("update-index", "--add", "--cacheinfo", "160000," + self.base + ",sub")
        with self.assertRaisesRegex(ValueError, "unsupported_submodule"):
            gate.inspect_checkout(self.repo)

    def test_head_or_index_change_during_observation(self):
        with patch.object(gate, "_head", side_effect=[self.target, self.base]):
            with self.assertRaisesRegex(ValueError, "head_changed"):
                gate.select_candidate(self.repo, self.base, "HEAD")
        with patch.object(gate, "_head", side_effect=[self.target, self.base]):
            with self.assertRaisesRegex(ValueError, "head_changed"):
                gate.inspect_checkout(self.repo)
        with patch.object(gate, "_index_stamp", side_effect=[1, 2]):
            with self.assertRaisesRegex(ValueError, "index_changed"):
                gate.inspect_checkout(self.repo)

    def test_invalid_observations_never_look_clean(self):
        for raw in (b"?? truncated", b"!! ignored\0", b"R  file\0", b"UU conflict\0", b"\0"):
            with self.assertRaises(ValueError):
                gate._counts(raw)
        (self.repo / ".git/index").unlink()
        with self.assertRaisesRegex(ValueError, "index_unavailable"):
            gate.inspect_checkout(self.repo)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "PRIVATE_POLICY"
        self.rules = dict(clean_worktree=True, clean_index=True, block_untracked=True,
                          repository_regression=True, human_approval=True, linked_interactive_run=True)
        self.data = dict(schema_version=1, requirements=self.rules)

    def test_fingerprint_is_canonical_and_covers_effective_requirements(self):
        canonical = json.dumps(self.data, sort_keys=True, separators=(",", ":")).encode()
        self.path.write_bytes(canonical)
        result = policy.load_policy(self.path)
        self.assertEqual(result.fingerprint, sha256(canonical).hexdigest())
        self.assertEqual(result.requirements, frozenset(self.rules))
        self.path.write_text(json.dumps(self.data, indent=4))
        self.assertEqual(result, policy.load_policy(self.path))
        self.rules["linked_interactive_run"] = False
        self.path.write_text(json.dumps(self.data))
        changed = policy.load_policy(self.path)
        self.assertNotEqual(result.fingerprint, changed.fingerprint)
        self.assertNotIn("linked_interactive_run", changed.requirements)

    def test_policy_rejects_missing_unknown_disabled_and_wrong_types(self):
        invalid = [None, [], {}, dict(self.data, command="PRIVATE_COMMAND"),
                   dict(self.data, requirements=dict(self.rules, synthetic_behavior=True))]
        invalid.extend(dict(self.data, schema_version=v) for v in (2, True, 1.0, "1"))
        for key in self.rules:
            invalid.append(dict(self.data, requirements={k: v for k, v in self.rules.items() if k != key}))
            for value in (1, "true", None, False):
                if key != "linked_interactive_run" or value is not False:
                    invalid.append(dict(self.data, requirements=dict(self.rules, **{key:value})))
        for data in invalid:
            self.path.write_text(json.dumps(data))
            with self.subTest(data=data), self.assertRaises(ValueError) as error:
                policy.load_policy(self.path)
            self.assertNotIn("PRIVATE", str(error.exception))

    def test_malformed_duplicate_and_oversize_input(self):
        raw = json.dumps(self.data).encode()
        for data in (b"", b"\xff", b"{", b" " * policy.MAX_BYTES + raw,
                     b'{"schema_version": 2, ' + raw[1:],
                     raw.replace(b'"clean_index":', b'"clean_index": false, "clean_index":')):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                policy.load_policy(self.path)

    def test_missing_policy_not_created_and_non_regular_files_rejected(self):
        with self.assertRaisesRegex(ValueError, "policy_unavailable"):
            policy.load_policy(self.path)
        self.assertFalse(self.path.exists())
        file = self.path.with_suffix(".json")
        file.write_text(json.dumps(self.data))
        self.path.symlink_to(file)
        for path in (self.path, self.path.parent):
            with self.assertRaisesRegex(ValueError, "policy_unavailable"):
                policy.load_policy(path)
