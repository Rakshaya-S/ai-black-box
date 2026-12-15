"""Read-only gate preflight on synthetic Git, SQLite and imported-turn fixtures."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import behavior, change, check, gate, policy, review, revision, session_import, store, verification

PRIVATE = "PRIVATE_GATE_CANARY"


class GateFixture(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, HOME=str(self.root)))
        self.repo = self.root / PRIVATE
        self.repo.mkdir()
        self.git("init", "-q", "--template=")
        self.git("commit", "-qm", "base", "--allow-empty")
        self.base = self.git("rev-parse", "HEAD")
        fixture = Path(__file__).parent / "fixtures/clamp/a.py"
        self.file = self.repo / behavior.INPUT
        self.file.write_bytes(fixture.read_bytes())
        self.git("add", behavior.INPUT)
        self.git("commit", "-qm", "target")
        self.target = self.git("rev-parse", "HEAD")
        self.state = self.root / (PRIVATE + " ?#state")
        self.db = stack.enter_context(store.open_store(self.state))
        self.path = self.root / (PRIVATE + ".json")
        self.write_policy()

    def git(self, *args):
        return revision._git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                             *args, error="fixture Git failed").decode().strip()

    def write_policy(self, linked=False):
        self.path.write_text(json.dumps({"schema_version": 1, "requirements": {
            "clean_worktree": True, "clean_index": True, "block_untracked": True,
            "human_approval": True, "repository_regression": True, "linked_interactive_run": linked}}))

    def link(self, base=None, interactive=False):
        if interactive:
            raw = {"id": "turn", "status": "completed", "items": [
                {"id": "item", "type": "commandExecution", "command": PRIVATE,
                 "status": "completed", "exitCode": 0}]}
            turn = session_import._turn(raw, PRIVATE, self.repo)
            turn.update(session_source="vscode", cli_version="0.177.4")
            imported, = session_import._save_turns(self.db, PRIVATE, "build", [turn])
            run = imported["run_id"]
        else:
            run = store.start_run(self.db, "build")
        revision.associate(self.db, run, self.repo, base or self.base, self.target)
        return run

    def decide(self, run, decision="approved", attempts=()):
        return review.record(self.db, self.base, self.target, decision, PRIVATE, [run], attempts)

    def evaluate(self, **kwargs):
        options = dict(repo=self.repo, state_dir=self.state, base=self.base,
                       target=self.target, policy_path=self.path)
        return check.evaluate(**{**options, **kwargs})

    def expect(self, result, exit_code, *codes):
        self.assertEqual(result["exit_code"], exit_code)
        self.assertEqual([f["code"] for f in result["findings"]], list(codes))
        self.assertNotIn(PRIVATE, json.dumps(result) + check.render(result))

    def cli(self, *extra, full=True):
        args = ["--state-dir", str(self.state), "check", "--repo", str(self.repo)]
        if full:
            args.extend(["--base", self.base, "--target", "HEAD", "--policy", str(self.path)])
        result = subprocess.run([sys.executable, "-B", "-m", "aibb", *args, *extra],
                                text=True, capture_output=True)
        self.assertNotIn(PRIVATE, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        return result.returncode, result.stdout


class GateTests(GateFixture):
    def test_unenrolled_production_never_passes_or_exposes_private_fields(self):
        self.write_policy(linked=True)
        run = self.link(interactive=True)
        change.record_request(self.db, run, PRIVATE.encode())
        decision = self.decide(run)
        code, raw = self.cli("--json")
        self.assertEqual((code, raw), self.cli("--json"))
        self.assertEqual(code, 2)
        result = json.loads(raw)
        self.expect(result, 2, "reference_missing")
        self.assertEqual(result["candidate"]["target_commit"], self.target)
        self.assertEqual(result["evidence"]["human_review"], "approved")
        self.assertEqual(result["evidence"]["interactive_runs"], 1)
        self.assertEqual(result["repository_regression"], "not_run")
        self.assertEqual(result["policy_identity"], "unconfirmed")
        self.assertEqual(result["policy_sha256"], policy.load_policy(self.path).fingerprint)
        code, human = self.cli()
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", human)
        self.assertIn("reference_missing", human)
        for value in (run, decision, str(self.root)):
            self.assertNotIn(value, raw + human)

    def test_missing_duplicate_or_unrecognized_arguments(self):
        for options, full in (([], False), (["--base", PRIVATE], True),
                              (["--skip-verification", PRIVATE], True), (["--policy"], True)):
            code, raw = self.cli(*options, "--json", full=full)
            self.assertEqual(code, 2)
            self.expect(json.loads(raw), 2, "invalid_arguments")

    def test_dirty_and_missing_review_skip_verification(self):
        self.file.write_text("staged")
        self.git("add", behavior.INPUT)
        self.file.write_text("unstaged edit")
        (self.repo / PRIVATE).touch()
        with patch.object(check, "_verify") as verify:
            result = self.evaluate()
            self.expect(result, 1, "staged_changes", "unstaged_changes", "untracked_files", "review_missing")
            self.assertEqual(result["checkout"], dict(head=self.target, staged=1, unstaged=1, untracked=1))
            self.assertEqual(result["repository_regression"], "not_run")
            verify.assert_not_called()
        code, raw = self.cli("--json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(raw), result)

    def test_policy_required_and_validated_before_checks(self):
        self.path.unlink()
        self.expect(self.evaluate(), 2, "policy_unavailable")
        self.path.write_text(PRIVATE)
        self.expect(self.evaluate(), 2, "policy_invalid")
        self.path.write_text('{"schema_version": 42, "requirements": {}}')
        self.expect(self.evaluate(), 2, "unsupported_policy_version")

    def test_store_missing_corrupt_unsupported_and_unsafe(self):
        state = self.root / "missing"
        self.expect(self.evaluate(state_dir=state), 2, "store_missing")
        self.assertFalse(state.exists())
        state.mkdir(mode=0o700)
        self.expect(self.evaluate(state_dir=state), 2, "store_missing")
        self.assertEqual(list(state.iterdir()), [])
        path = state / "evidence.sqlite3"
        path.write_text(PRIVATE)
        path.chmod(0o600)
        self.expect(self.evaluate(state_dir=state), 2, "store_invalid")
        path.unlink()
        path.symlink_to(self.state / "evidence.sqlite3")
        self.expect(self.evaluate(state_dir=state), 2, "store_unsafe")
        for version in (1, 6, 8):
            self.db.execute(f"PRAGMA user_version={version}")
            self.expect(self.evaluate(), 2, "store_unsupported")
            self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], version)

    def test_read_only_no_journals_or_migrations(self):
        self.decide(self.link())
        def snapshot():
            return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.state.iterdir()}
        before = snapshot()
        with store.read_store(self.state) as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM reviews")
        self.expect(self.evaluate(), 2, "reference_missing")
        self.assertEqual(before, snapshot())

    def test_disallow_wal_without_creating_sidecars(self):
        state = self.root / "wal"
        with store.open_store(state) as db:
            db.execute("PRAGMA journal_mode=WAL")
        self.expect(self.evaluate(state_dir=state), 2, "store_unsupported")
        self.assertEqual([p.name for p in state.iterdir()], ["evidence.sqlite3"])

    def test_incomplete_precedes_blocked_interrupt_precedes_both(self):
        self.file.write_text("dirty")
        self.expect(self.evaluate(state_dir=self.root / "missing"), 2, "unstaged_changes", "store_missing")
        with patch.object(store, "read_store", side_effect=KeyboardInterrupt):
            self.expect(self.evaluate(), 130, "unstaged_changes", "interrupted")

    def test_related_decisions_and_superseded_approval(self):
        run = self.link()
        self.expect(self.evaluate(), 1, "review_missing")
        self.decide(run, "rejected")
        self.expect(self.evaluate(), 1, "review_rejected")
        self.decide(run)
        self.decide(run, "changes_requested")
        self.expect(self.evaluate(), 1, "review_changes_requested", "approval_superseded")
        self.decide(run)
        self.expect(self.evaluate(), 2, "reference_missing")
        self.link()
        self.expect(self.evaluate(), 1, "review_partial")

    def test_unlinked_latest_decision_no_fallback(self):
        run = self.link()
        self.decide(run)
        newest = self.decide(run, "rejected")
        with self.db:
            self.db.execute("DELETE FROM review_runs WHERE review_id=?", (newest,))
        self.expect(self.evaluate(), 1, "review_inapplicable")

    def test_unrelated_same_target_and_interactive_source(self):
        self.write_policy(linked=True)
        other = self.link(base=self.target, interactive=True)
        review.record(self.db, self.target, self.target, "approved", PRIVATE, [other], [])
        self.expect(self.evaluate(), 1, "interactive_run_missing", "review_unrelated")
        self.decide(self.link())
        self.expect(self.evaluate(), 1, "interactive_run_missing")

    def test_missing_interactive_record_is_invalid(self):
        run = self.link(interactive=True)
        self.decide(run)
        with self.db:
            self.db.execute("DELETE FROM imported_turns")
        self.expect(self.evaluate(), 2, "store_invalid")

    def test_review_cannot_cite_an_attempt_from_another_pair(self):
        other = self.link(base=self.target)
        attempt = verification.check(self.db, other, self.repo, check_name=behavior.CHECK, execute=True)
        decision = self.decide(self.link())
        with self.db:
            self.db.execute("INSERT INTO review_attempts VALUES (?,?)", (decision, attempt["attempt_id"]))
        self.expect(self.evaluate(), 1, "review_citation_missing")

    def test_unavailable_store_errors_do_not_echo_diagnostics(self):
        with patch.object(store, "read_store", side_effect=sqlite3.OperationalError(PRIVATE)):
            self.expect(self.evaluate(), 2, "store_unavailable")
        self.state.chmod(0o755)
        self.expect(self.evaluate(), 2, "store_unsafe")

    def test_new_or_amended_candidate_needs_new_evidence(self):
        self.decide(self.link())
        for options in ([], ["--amend"]):
            self.git("commit", "--allow-empty", "-qm", "changed" + str(options), *options)
            self.expect(self.evaluate(), 1, "target_not_head")
            self.expect(self.evaluate(target="HEAD"), 1, "review_unrelated")

    def test_file_and_synthetic_pass_cannot_satisfy_repository_verification(self):
        run = self.link()
        verification.check(self.db, run, self.repo, behavior.INPUT, behavior.REVIEWED_DIGESTS[0], execute=True)
        attempt = verification.check(self.db, run, self.repo, check_name=behavior.CHECK, execute=True)
        self.decide(run, attempts=[attempt["attempt_id"]])
        result = self.evaluate()
        self.expect(result, 2, "reference_missing")
        self.assertEqual(result["evidence"]["file_integrity"], "historical")
        self.assertEqual(result["evidence"]["synthetic_behavior"], "passed")
        with patch.object(behavior, "PROGRAM", "changed"):
            self.expect(self.evaluate(), 1, "review_citation_superseded")

    def test_verification_boundary_requires_identity_and_consistency(self):
        self.decide(self.link())
        inputs = check.trust.Inputs("a" * 64, "b" * 64, ())
        def verified(report, repo, trusted):
            report.repository_regression = "passed"
            report.verification = {"checks": dict.fromkeys(check.trust.verify_release.CHECKS, "passed"),
                                   "definition_sha256": trusted.definition_sha256, "tests_run": 5,
                                   "privacy_passed": 4, "cleanup": "passed"}

        with patch.object(check.trust, "confirm", return_value=(inputs, ())), \
                patch.object(check, "_verify", side_effect=verified):
            self.expect(self.evaluate(), 0)
            with patch.object(check, "_final"):
                self.expect(self.evaluate(), 2, "verification_incomplete")
            with patch.object(check.trust, "confirm", side_effect=[(inputs, ()), ValueError("reference_missing")]):
                self.expect(self.evaluate(), 2, "reference_missing")
            with patch.object(check.trust, "confirm", side_effect=[(inputs, ()), (inputs, (1,))]):
                self.expect(self.evaluate(), 2, "reference_changed")

    def test_checkout_changed_after_selection(self):
        with patch.object(gate, "inspect_checkout", return_value=gate.Checkout(self.base, 0, 0, 0)):
            self.expect(self.evaluate(), 2, "head_changed")
