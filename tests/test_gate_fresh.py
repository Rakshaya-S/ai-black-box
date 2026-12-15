"""Synthetic gate scenarios. Never run discovery recursively on this entire checkout."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

from aibb import check, policy, trust, verification, behavior
from scripts import verify_release as driver
from tests.test_gate_check import GateFixture, PRIVATE


class FreshTests(GateFixture):
    def setUp(self):
        super().setUp()
        self.directory = self.root / ".aibb-trust"
        (self.repo / "scripts").mkdir()
        for name in ("verify_release.py", "release_suite.py", "dashboard-demo.sh"):
            shutil.copyfile(driver.ROOT / "scripts" / name, self.repo / "scripts" / name)
        (self.repo / "test_case.py").write_text("import unittest\n")
        self.commit("reviewed suite")
        self.digest = policy.load_policy(self.path).fingerprint

    def commit(self, label):
        self.git("add", ".")
        self.git("commit", "-qm", label)
        self.target = self.git("rev-parse", "HEAD")

    def enroll(self):
        self.inputs = trust.enroll(self.repo, self.state, self.path, self.digest, self.target)
        self.reference, = self.directory.iterdir()

    def enroll_cli(self, *options):
        result = subprocess.run([sys.executable, "-B", "-m", "aibb", "--state-dir", self.state,
                                 "enroll-policy", "--repo", self.repo, "--policy", self.path,
                                 "--approve-revision", self.target, *options],
                                text=True, capture_output=True)
        self.assertNotIn(PRIVATE, result.stdout + result.stderr)
        return result

    def test_production_complete_gate(self):
        # Run the real four privacy test modules (and their other scenarios), pack and demo.
        for pattern in ("aibb/*.py", "aibb/dashboard.html", "tests/__init__.py",
                        "tests/fixtures/clamp/*.py", "tests/test_capture.py", "tests/test_pack.py",
                        "tests/test_release_summary.py", "tests/test_session_import.py"):
            for source in driver.ROOT.glob(pattern):
                dest = self.repo / source.relative_to(driver.ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
        self.commit("synthetic repository with real privacy modules")
        self.write_policy(linked=True)
        self.digest = policy.load_policy(self.path).fingerprint
        self.decide(self.link(interactive=True))
        self.assertEqual(self.enroll_cli("--approve-policy-sha256", self.digest).returncode, 0)
        def snapshot():
            return {p: (p.read_bytes(), trust.stamp(p))
                    for directory in (self.directory, self.state) for p in directory.iterdir()}
        before = snapshot()
        with patch.object(self, "repo", Path(os.path.relpath(self.repo))):
            code, raw = self.cli("--json")
        result = json.loads(raw)
        self.assertEqual(code, 0, result)
        self.expect(result, 0)
        self.assertEqual(result["candidate"]["target_commit"], self.target)
        self.assertEqual(result["policy_identity"], "approved")
        self.assertEqual(result["final_consistency"], "passed")
        verified = result["verification"]
        self.assertEqual(verified["privacy_passed"], 4)
        self.assertGreater(verified["tests_run"], 4)
        self.assertEqual(verified["checks"], dict.fromkeys(driver.CHECKS, "passed"))
        self.assertEqual(verified["cleanup"], "passed")
        self.assertRegex(verified["manifest_sha256"], "^[a-f0-9]{64}$")
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("Configured requirements satisfied", check.render(result))

    def test_explicit_authorization_exclusive_create_and_no_auto_enrollment(self):
        self.decide(self.link())
        self.expect(self.evaluate(), 2, "reference_missing")
        self.assertEqual(self.enroll_cli().returncode, 2)
        self.assertEqual(self.enroll_cli("--approve-policy-sha256", "0" * 64).returncode, 2)
        self.assertFalse(self.directory.exists())
        self.enroll()
        before = self.reference.read_bytes(), trust.stamp(self.reference)
        self.assertEqual(self.enroll_cli("--approve-policy-sha256", self.digest).returncode, 2)
        self.assertEqual(before, (self.reference.read_bytes(), trust.stamp(self.reference)))
        self.assertNotIn(PRIVATE, self.reference.read_text())
        self.assertEqual(self.directory.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.reference.stat().st_mode & 0o777, 0o600)

    def test_unsafe_references(self):
        self.enroll()
        self.decide(self.link())
        self.directory.chmod(0o755)
        self.expect(self.evaluate(), 2, "reference_unsafe")
        self.directory.chmod(0o700)
        self.reference.chmod(0o644)
        self.expect(self.evaluate(), 2, "reference_unsafe")
        self.reference.chmod(0o600)
        copy = self.root / "link"
        os.link(self.reference, copy)
        self.expect(self.evaluate(), 2, "reference_unsafe")
        self.reference.unlink()
        self.reference.symlink_to(copy)
        self.expect(self.evaluate(), 2, "reference_unsafe")
        with patch.dict(os.environ, HOME=str(self.repo)):
            self.expect(self.evaluate(), 2, "reference_unsafe")
            with self.assertRaisesRegex(ValueError, "reference_unsafe"):
                self.enroll()

    def test_policy_weakening_and_wrong_binding(self):
        self.write_policy(linked=True)
        self.digest = policy.load_policy(self.path).fingerprint
        self.enroll()
        self.decide(self.link(interactive=True))
        with patch.object(driver, "verify") as launch:
            self.write_policy(linked=False)
            self.expect(self.evaluate(), 2, "reference_mismatch")
            self.write_policy(linked=True)
            other = self.root / "other"
            shutil.copytree(self.state, other)
            self.expect(self.evaluate(state_dir=other), 2, "reference_missing")
            ref, _ = trust._location(self.repo, other)
            shutil.copyfile(self.reference, ref)
            ref.chmod(0o600)
            self.expect(self.evaluate(state_dir=other), 2, "reference_mismatch")
            self.reference.write_text(PRIVATE)
            self.expect(self.evaluate(), 2, "reference_mismatch")
            launch.assert_not_called()

    def test_changed_committed_definition_or_scripts_never_launch(self):
        self.enroll()
        with patch.object(driver, "verify") as launch:
            for name, code in (("test_case.py", "reference_mismatch"),
                               ("scripts/release_suite.py", "verifier_untrusted"),
                               ("scripts/verify_release.py", "verifier_untrusted"),
                               ("scripts/dashboard-demo.sh", "verifier_untrusted")):
                path = self.repo / name
                original = path.read_bytes()
                path.write_text(PRIVATE)
                self.commit(name)
                self.decide(self.link())
                self.expect(self.evaluate(), 2, code)
                path.write_bytes(original)
            launch.assert_not_called()

    def test_new_or_amended_commit_cannot_inherit_enrolled_approval(self):
        self.enroll()
        run = self.link()
        attempt = verification.check(self.db, run, self.repo, behavior.INPUT,
                                     behavior.REVIEWED_DIGESTS[0], execute=True)
        self.decide(run, attempts=[attempt["attempt_id"]])
        before = list(self.db.iterdump())
        for options in ([], ["--amend"]):
            self.git("commit", "--allow-empty", "-qm", str(options), *options)
            self.expect(self.evaluate(), 1, "target_not_head")
            self.expect(self.evaluate(target="HEAD"), 1, "review_unrelated")
        self.assertEqual(before, list(self.db.iterdump()))

    def ready(self):
        self.enroll()
        self.run_id = self.link()
        self.decide(self.run_id)

    def report(self):
        counts = dict.fromkeys(driver.COUNTS, 0)
        counts.update(discovered=5, run=5, passed=5, privacy_required=4, privacy_passed=4)
        return dict(started_utc=datetime.now(timezone.utc).isoformat(), revision=self.target,
                    verifier_sha256=self.inputs.verifier_sha256, python=sys.version.split()[0],
                    tests=dict(definition_sha256=self.inputs.definition_sha256, counts=counts, exit_code=0),
                    checks=dict.fromkeys(driver.CHECKS, "passed"), manifest_sha256="c" * 64,
                    timed_out=False, cleanup="passed", outcome="passed")

    def inject(self, change):
        def launch(repo, target, *, expected_definition):
            self.assertEqual((repo, target), (self.repo, self.target))
            raw = self.report()
            change(raw)
            return raw

        with patch.object(driver, "verify", side_effect=launch) as verify:
            result = self.evaluate(target="HEAD")
            verify.assert_called_once_with(self.repo, result["candidate"]["target_commit"],
                                           expected_definition=self.inputs.definition_sha256)
            return result

    def test_fresh_every_invocation_and_no_store_writes(self):
        self.ready()
        before = list(self.db.iterdump())
        for _ in range(2):
            self.expect(self.inject(lambda raw: None), 0)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_regression_and_privacy_failures(self):
        self.ready()
        for privacy in (False, True):
            def fail(raw):
                raw.update(outcome="failed", manifest_sha256=None)
                raw["tests"].update(exit_code=1)
                raw["tests"]["counts"].update(passed=4, failures=1, privacy_failed=int(privacy),
                                              privacy_passed=4 - int(privacy))
                raw["checks"].update(regression="failed", generate="not_run", verify="not_run",
                                     tamper="not_run", privacy="failed" if privacy else "passed")

            self.expect(self.inject(fail), 1, "privacy_failed" if privacy else "regression_failed")

    def test_pack_failures_are_separate_from_regression(self):
        self.ready()
        for step, reason in (("generate", "pack_generation_failed"), ("verify", "pack_verification_failed"),
                             ("tamper", "tamper_rejection_failed")):
            def fail(raw):
                raw.update(outcome="failed")
                if step != "tamper":
                    raw.update(manifest_sha256=None)
                raw["checks"][step] = "failed"
                for name in driver.CHECKS[driver.CHECKS.index(step) + 1:]:
                    raw["checks"][name] = "not_run"

            result = self.inject(fail)
            self.expect(result, 1, reason)
            self.assertEqual(result["repository_regression"], "passed")

    def test_malformed_contradictory_stale_and_mismatched_reports(self):
        self.ready()
        for field, value in (
            ("revision", self.base), ("outcome", "failed"), ("python", PRIVATE),
            ("started_utc", "2000-01-01T00:00:00+00:00"), ("checks.verify", "failed"),
            ("checks.tamper", "not_run"), ("checks", None), ("checks.extra", PRIVATE),
            ("cleanup", "incomplete"), ("timed_out", 0), ("manifest_sha256", PRIVATE),
            ("verifier_sha256", "0" * 64), ("tests.definition_sha256", "f" * 64),
            ("tests.counts.privacy_required", 0), ("tests.counts.privacy_passed", 3),
            ("tests.counts.skipped", 1), ("tests.counts.run", 4), ("tests.counts.errors", 1),
            ("tests.counts.passed", True), ("tests.exit_code", 1), ("tests.exit_code", False),
            ("tests", {}), ("tests.counts", None), ("extra", PRIVATE),
        ):
            def corrupt(raw):
                *parents, key = field.split(".")
                for part in parents:
                    raw = raw[part]
                raw[key] = value

            with self.subTest(field=field):
                self.expect(self.inject(corrupt), 2, "verification_incomplete")

    def test_unavailable_timeout_and_interruption(self):
        self.ready()
        for error, status, code in ((OSError(PRIVATE), 2, "verification_unavailable"),
                                    (subprocess.TimeoutExpired(PRIVATE, 1), 2, "verification_timeout"),
                                    (KeyboardInterrupt(), 130, "interrupted")):
            with patch.object(driver, "verify", side_effect=error):
                self.expect(self.evaluate(), status, code)
        self.expect(self.inject(lambda raw: raw.update(outcome="interrupted")), 130, "interrupted")
        self.expect(self.inject(lambda raw: raw.update(timed_out=True)), 2, "verification_timeout")

    def test_head_movement(self):
        self.ready()
        self.expect(self.inject(lambda raw: self.git("commit", "--allow-empty", "-qm", "moved")),
                    2, "head_changed")

    def test_unstaged_staged_untracked_and_index_rewrite(self):
        self.ready()
        untracked = self.repo / "new"
        self.expect(self.inject(lambda raw: untracked.touch()), 1, "untracked_files")
        untracked.unlink()
        index = self.repo / ".git/index"
        self.expect(self.inject(lambda raw: index.touch()), 2, "index_changed")
        self.expect(self.inject(lambda raw: self.file.write_text("dirty")), 1, "unstaged_changes")
        self.git("restore", self.file.name)

        def stage(raw):
            self.file.write_text("staged")
            self.git("add", self.file.name)

        self.expect(self.inject(stage), 1, "staged_changes")

    def test_policy_reference_and_trusted_inputs_change(self):
        self.ready()
        self.expect(self.inject(lambda raw: self.reference.touch()), 2, "reference_changed")
        self.expect(self.inject(lambda raw: self.path.touch()), 2, "policy_changed")
        with patch.object(driver, "WORKER", driver.WORKER):
            self.expect(self.inject(lambda raw: setattr(driver, "WORKER", self.path)),
                        2, "verifier_untrusted")
        self.expect(self.inject(lambda raw: self.write_policy(linked=True)),
                    2, "interactive_run_missing", "policy_changed")

    def test_superseding_decision_during_verification(self):
        self.ready()
        self.expect(self.inject(lambda raw: self.decide(self.run_id)), 2, "evidence_changed")
        self.expect(self.inject(lambda raw: self.decide(self.run_id, "rejected")),
                    1, "review_rejected", "approval_superseded")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0], 3)

    def test_new_link_and_attempt_during_verification(self):
        self.ready()
        self.expect(self.inject(lambda raw: verification.check(
            self.db, self.run_id, self.repo, behavior.INPUT, behavior.REVIEWED_DIGESTS[0], execute=True)),
            2, "evidence_changed")
        self.expect(self.inject(lambda raw: self.link()), 1, "review_partial")

    def test_driver_rejects_definition_drift_before_worker_launch(self):
        with patch.object(driver, "command", wraps=driver.command) as commands:
            raw = driver.verify(self.repo, self.target, expected_definition="0" * 64)
        self.assertEqual(raw["outcome"], "incomplete")
        self.assertEqual(raw["cleanup"], "passed")
        self.assertIsNone(raw["tests"]["exit_code"])
        self.assertTrue(all(call.args[0][0] == "git" for call in commands.call_args_list))

    def test_reference_cannot_be_copied_to_different_repository(self):
        self.ready()
        other = self.root / "second"
        shutil.copytree(self.repo, other)
        ref, _ = trust._location(other, self.state)
        shutil.copyfile(self.reference, ref)
        ref.chmod(0o600)
        self.expect(self.evaluate(repo=other), 2, "reference_mismatch")
