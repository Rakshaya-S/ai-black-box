"""Release decisions use explicit revision pairs and disposable synthetic evidence."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import behavior, change, cli, dashboard, pack, review, revision, session_import, store, verification

MARKER = "<script>PRIVATE_RELEASE_CANARY</script>"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.state = self.root / "state"
        self.git("init", "-q", "--template=")
        self.git("commit", "--allow-empty", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        fixture = Path(__file__).parent / "fixtures/clamp/a.py"
        (self.repo / behavior.INPUT).write_bytes(fixture.read_bytes())
        (self.repo / "private").write_text(MARKER)
        self.git("add", behavior.INPUT, "private")
        self.git("commit", "-qm", "target")
        self.target = self.git("rev-parse", "HEAD")
        self.pair = (self.base, self.target)
        self.git("commit", "--allow-empty", "-qm", "advanced")
        self.head = self.git("rev-parse", "HEAD")
        (self.repo / behavior.INPUT).write_text(MARKER)
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.db = stack.enter_context(store.open_store(self.state))

    def git(self, *args):
        return revision._git(self.repo, "-c", "user.name=Fixture",
                             "-c", "user.email=fixture@example.invalid", *args,
                             error="fixture Git failed").decode().strip()

    def link(self, pair=None):
        run = store.start_run(self.db, "build")
        revision.associate(self.db, run, self.repo, *(pair or self.pair))
        return run

    def check(self, run):
        return verification.check(self.db, run, self.repo, execute=True,
                                  check_name=behavior.CHECK)["attempt_id"]

    def summary(self, prior=None, pair=None):
        with patch.object(verification, "_run_program") as runner:
            _, summary = dashboard.export_snapshot(self.db, repo=self.repo,
                                                   release_pair=pair or self.pair, prior_run=prior)
            runner.assert_not_called()
        return summary

    def command(self, command, out, *options):
        args = ["--state-dir", str(self.state), command, "--output", str(out), *options]
        with redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            try:
                return cli.main(args)
            except SystemExit as error:
                return error.code

    def test_invalid_selection_writes_no_output(self):
        other = self.link((self.head, self.target))
        unlinked = store.start_run(self.db, "test")
        repo = ("--repo", str(self.repo))
        base, target = ("--release-base", self.base), ("--release-target", self.target)
        for command in ("dashboard", "export-pack"):
            for args in (repo + base, repo + target, base + target, ("--prior-run", other),
                         repo + base + ("--release-target", "missing"),
                         *(repo + base + target + ("--prior-run", rid)
                           for rid in (other, unlinked, "unknown"))):
                with self.subTest(command=command, args=args):
                    out = self.root / "invalid"
                    self.assertIn(self.command(command, out, *args), (1, 2))
                    self.assertFalse(out.exists())

    def test_unrelated_activity_and_explicit_prior(self):
        store.start_run(self.db, "build")
        for pair in ((self.head, self.target), (self.base, self.head)):
            run = self.link(pair)
            change.record_request(self.db, run, MARKER.encode())
            attempt = self.check(run)
            review.record(self.db, *pair, "approved", MARKER, [run], [attempt])
        for prior in (None, run):
            summary = self.summary(prior)
            self.assertEqual(summary["runs"], [])
            self.assertEqual(summary["unrelated_runs"], 3 if prior is None else 2)
            self.assertEqual(summary["approved_requests"], 0)
            for key in ("integrity", "behavior", "review"):
                self.assertEqual(summary[key]["status"], "missing")
            if prior:
                old = summary["prior"]
                self.assertEqual((old["relevance"], old["reason"]), ("stale", "target_changed"))
                self.assertEqual(old["attempts"][0]["id"], attempt)
                self.assertEqual(old["reviews"][0]["decision"], "approved")
            else:
                self.assertNotIn("stale", json.dumps(summary))
        self.link()
        self.assertEqual(self.summary()["behavior"]["status"], "missing")
        self.assertEqual(self.summary()["review"]["status"], "missing")

    def test_order_across_runs_and_review_coverage(self):
        first, second = self.link(), self.link()
        old = self.check(second)
        approval = review.record(self.db, *self.pair, "approved", MARKER, [first, second], [old])
        summary = self.summary()
        self.assertEqual(summary["behavior"]["status"], "passed")
        self.assertEqual(summary["review"]["history"][0]["run_ids"], [first, second])
        for kwargs, outcome, reason in (
                ({"return_value": 42}, "failed", "assertion_failed"),
                ({"side_effect": KeyboardInterrupt()}, "incomplete", "interrupted"),
                ({"side_effect": OSError()}, "unverified", "runner_error")):
            with self.subTest(reason=reason):
                self.check(second)
                with patch.object(verification, "_run_program", **kwargs):
                    latest = self.check(first)
                # Later success at the same target with another base cannot win.
                self.check(self.link((self.head, self.target)))
                summary = self.summary()
                check = summary["behavior"]
                self.assertEqual((check["attempt_id"], check["status"]), (latest, outcome))
                self.assertEqual(check["attempts"][0]["relevance"], "applicable")
                self.assertEqual(check["attempts"][0]["reason"], reason)
                self.assertEqual(check["attempts"][-1]["relevance"], "historical")
                self.assertEqual(summary["review"]["status"], "approved")
                self.assertEqual(summary["review"]["superseded_attempt_ids"], [old])
        for decision in ("changes_requested", "rejected"):
            latest = review.record(self.db, *self.pair, decision, MARKER, [first], [])
            summary = self.summary()
            self.assertEqual(summary["review"]["status"], decision)
            history = summary["review"]["history"]
            self.assertEqual([r["id"] for r in history].count(approval), 1)
            self.assertEqual(history[0]["relevance"], "historical")
            self.assertEqual(history[-1]["id"], latest)
            self.assertIn("uncovered runs", str(summary["gaps"]))
            self.assertIn("support is missing", str(summary["gaps"]))

    def test_unknown_input_and_pending_start_block_earlier_pass(self):
        run = self.link()
        self.check(run)
        with patch.object(verification, "_input", side_effect=ValueError):
            latest = self.check(run)
        current = self.summary()["behavior"]
        self.assertEqual((current["status"], current["attempt_id"]), ("unverified", latest))
        with self.db:
            self.db.execute("UPDATE test_attempts SET outcome='incomplete', reason='pending', "
                            "finished_at=NULL WHERE id=?", (latest,))
        current = self.summary()["behavior"]
        self.assertEqual(current["status"], "incomplete")
        self.assertEqual(current["attempts"][0]["reason"], "pending")

    def test_changed_definition_input_and_unavailable_input(self):
        run = self.link()
        attempt = self.check(run)
        with patch.object(behavior, "PROGRAM", "changed"):
            check = self.summary()["behavior"]
            self.assertEqual((check["status"], check["reason"]), ("stale", "definition_changed"))
        with patch.object(verification, "_input", return_value=b"other"):
            check = self.summary()["behavior"]
            self.assertEqual((check["status"], check["reason"]), ("stale", "input_changed"))
        with patch.object(verification, "_input", side_effect=ValueError):
            check = self.summary()["behavior"]
            self.assertEqual((check["status"], check["reason"]), ("unverified", "input_unavailable"))
        self.assertEqual(check["attempt_id"], attempt)
        self.assertEqual(check["attempts"][0]["outcome"], "passed")

    def test_integrity_definitions_and_approval_cannot_supply_behavior(self):
        run = self.link()
        for digest in ("0" * 64, behavior.REVIEWED_DIGESTS[0]):
            verification.check(self.db, run, self.repo, behavior.INPUT, digest, execute=True)
        review.record(self.db, *self.pair, "approved", MARKER, [run], [])
        summary = self.summary()
        self.assertEqual(summary["integrity"]["status"], "historical")
        attempts = summary["integrity"]["attempts"]
        self.assertEqual([a["outcome"] for a in attempts], ["passed", "failed"])
        self.assertFalse(any(a["superseded"] for a in attempts))
        self.assertIn("verify-test", str(summary["gaps"]))
        self.assertEqual(summary["behavior"]["status"], "missing")
        self.assertIn("support is missing", str(summary["gaps"]))

    def test_review_citation_superseded_only_within_file_definition(self):
        run = self.link()

        def integrity(expected):
            return verification.check(self.db, run, self.repo, behavior.INPUT, expected,
                                      execute=True)["attempt_id"]

        digest = behavior.REVIEWED_DIGESTS[0]
        cited = integrity(digest)
        review.record(self.db, *self.pair, "approved", MARKER, [run], [cited])
        integrity("0" * 64)
        self.assertEqual(self.summary()["review"]["superseded_attempt_ids"], [])
        with patch.object(verification, "_execute", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                integrity(digest)
        summary = self.summary()
        self.assertEqual(summary["review"]["superseded_attempt_ids"], [cited])
        self.assertEqual(summary["integrity"]["attempts"][0]["outcome"], "incomplete")
        self.assertIn("retry incomplete", str(summary["gaps"]))

    def test_unlinked_disposition_does_not_replace_linked_review(self):
        run = self.link()
        review.record(self.db, *self.pair, "rejected", MARKER, [run], [])
        unlinked = review.record(self.db, *self.pair, "approved", MARKER, [run], [])
        with self.db:
            self.db.execute("DELETE FROM review_runs WHERE review_id = ?", (unlinked,))
        summary = self.summary()
        self.assertEqual(summary["review"]["status"], "rejected")
        self.assertNotIn(unlinked, json.dumps(summary))

    def test_mixed_sources_and_interruption(self):
        raw = {"id": "fixture", "status": "interrupted", "items": [
            {"type": "commandExecution", "id": "cmd", "command": MARKER,
             "status": "completed", "exitCode": 0}]}
        turn = session_import._turn(raw, "fixture", self.repo)
        turn.update(session_source="vscode", cli_version="0.177.4")
        imported, = session_import._save_turns(self.db, "fixture", "build", [turn])
        revision.associate(self.db, imported["run_id"], self.repo, *self.pair)
        store.append_event(self.db, self.link(), 1, "turn.failed")
        summary = self.summary()
        self.assertEqual(summary["by_source"], {"synthetic": 1, "imported_interactive": 1})
        self.assertEqual(summary["by_state"], {"failed": 1, "interrupted": 1})
        self.assertEqual(summary["behavior"]["status"], "missing")
        self.assertIn("1 command · 1 succeeded", dashboard.release_html(summary))
        self.assertNotIn("PRIVATE_RELEASE_CANARY", json.dumps(summary))
        self.assertIn("interrupted", str(summary["gaps"]))

    def test_dashboard_pack_parity_reproducibility_and_disclosure(self):
        run = self.link()
        change.record_request(self.db, run, MARKER.encode())
        attempt = self.check(run)
        review.record(self.db, *self.pair, "approved", MARKER, [run], [attempt])
        prior = self.link((self.base, self.head))
        self.check(prior)
        repo = ("--repo", str(self.repo))
        options = (*repo, "--release-base", "HEAD~2", "--release-target", "HEAD~1", "--prior-run", prior)
        out = self.root / "pack"
        with patch.object(revision, "resolve_pair", wraps=revision.resolve_pair) as resolve:
            self.assertEqual(self.command("export-pack", out, *options), 0)
            resolve.assert_called_once()
        pack.verify(out)
        data = json.loads((out / "evidence.json").read_text())
        summary = data["release_summary"]
        self.assertEqual(summary["approved_requests"], 1)
        self.assertEqual(len(data["runs"]), 2)
        self.assertEqual((summary["base_commit"], summary["target_commit"]), self.pair)
        self.assertEqual(self.command("dashboard", self.root / "page", *options), 0)
        for path in (out / "dashboard.html", self.root / "page"):
            html = path.read_text()
            self.assertIn(dashboard.release_html(summary), html)
            self.assertLess(html.index("Release Evidence Summary"), html.index("Development timeline"))
            self.assertNotIn("PRIVATE_RELEASE_CANARY", html)
        repeat = self.root / "again"
        self.assertEqual(self.command("export-pack", repeat, *options), 0)
        for file in out.iterdir():
            self.assertNotIn(b"PRIVATE_RELEASE_CANARY", file.read_bytes())
            self.assertEqual(file.read_bytes(), (repeat / file.name).read_bytes())
        approved = self.root / "approved"
        self.assertEqual(self.command("export-pack", approved, *options, "--approve-sensitive-sharing"), 0)
        approved_html = (approved / "dashboard.html").read_text()
        self.assertNotIn(MARKER, approved_html)
        self.assertIn("&lt;script&gt;PRIVATE_RELEASE_CANARY", approved_html)
        self.assertEqual(json.loads((approved / "evidence.json").read_text())["release_summary"], summary)
        legacy = self.root / "legacy"
        self.assertEqual(self.command("export-pack", legacy, *repo), 0)
        del data["release_summary"]
        self.assertEqual(json.loads((legacy / "evidence.json").read_text()), data)
        self.assertEqual((legacy / "dashboard.html").read_text(),
                         (out / "dashboard.html").read_text().replace(dashboard.release_html(summary), ""))

    def test_attempt_written_after_snapshot_excluded(self):
        run = self.link()
        original = change.report

        def write_after_copy(copy, *args, **kwargs):
            self.check(run)
            return original(copy, *args, **kwargs)

        with patch.object(change, "report", side_effect=write_after_copy):
            entries, summary = dashboard.export_snapshot(self.db, repo=self.repo, release_pair=self.pair)
        self.assertFalse(entries[0]["change_report"]["verification_history"])
        self.assertEqual(summary["behavior"]["status"], "missing")
        self.assertEqual(self.summary()["behavior"]["status"], "passed")


class ReleaseDemoTests(unittest.TestCase):
    def test_historical_failure_alongside_digest_match(self):
        with TemporaryDirectory() as temp:
            result = subprocess.run(
                ["bash", "scripts/dashboard-demo.sh", "--release", "--pack"],
                env={**os.environ, "TMPDIR": temp}, capture_output=True, text=True, check=True)
            path = Path(result.stdout.strip())
            pack.verify(path)
            data = json.loads((path / "evidence.json").read_text())
            summary = data["release_summary"]
            self.assertEqual(summary["target_commit"],
                             data["runs"][1]["change_report"]["revision"]["target_commit"])
            self.assertEqual(summary["prior"]["attempts"][0]["outcome"], "passed")
            self.assertEqual(summary["integrity"]["status"], "historical")
            self.assertEqual(summary["integrity"]["attempts"][0]["outcome"], "passed")
            self.assertEqual(summary["behavior"]["status"], "failed")
            self.assertEqual(summary["review"]["status"], "changes_requested")
            html = (path / "dashboard.html").read_text().split("Development timeline")[0]
            self.assertIn("Assertion failed", html)
            self.assertIn("Changes requested", html)
            self.assertIn("Digest matched", html)
            self.assertIn("verify-test", html)
