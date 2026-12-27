"""Synthetic historical reports and a disposable shipping-like checkout."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from unittest.mock import patch

from aibb import check, cli, gate, gate_report, pack, policy
from scripts import verify_release
from tests.test_gate_check import GateFixture, PRIVATE


class HistoricalTests(GateFixture):
    def setUp(self):
        super().setUp()
        self.git("rm", "-q", "clamp.py")
        (self.repo / "shipping.py").write_text("def fee(total): return 0 if total >= 5000 else 499\n")
        self.git("add", "shipping.py")
        self.git("commit", "-qm", "shipping threshold")
        self.target = self.git("rev-parse", "HEAD")
        self.pair = self.base, self.target
        self.write_policy(linked=True)
        self.run_id = self.link(interactive=True)
        self.decide(self.run_id)
        self.path_report = self.root / "report"
        self.report = check.Report(
            candidate=gate.Candidate(*self.pair), checkout=gate.Checkout(self.target, 0, 0, 0),
            policy_sha256=policy.load_policy(self.path).fingerprint, policy_identity="approved",
            evidence=dict(linked_runs=1, interactive_runs=1, interactive_required=True,
                          human_review="approved", file_integrity="missing", synthetic_behavior="missing"),
            repository_regression="passed", final_consistency="passed",
            verification=dict(verifier_sha256="a"*64, definition_sha256="b"*64, tests_run=12,
                              privacy_passed=4, checks=dict.fromkeys(verify_release.CHECKS, "passed"),
                              cleanup="passed", manifest_sha256="c"*64))
        self.raw = self.report.result()
        self.path_report.write_text(json.dumps(self.raw))
        self.options = ["--repo", str(self.repo), "--release-base", self.base, "--release-target",
                        self.target, "--gate-policy", str(self.path), "--gate-report", str(self.path_report)]

    def load(self, data):
        self.path_report.write_text(json.dumps(data))
        return gate_report.load(self.path_report, self.path, self.pair)

    def export(self, command, out, options=None):
        log = StringIO()
        with redirect_stderr(log), redirect_stdout(log):
            try:
                return cli.main(["--state-dir", str(self.state), command, "--output", str(out),
                                 *(self.options if options is None else options)])
            except SystemExit as exc:
                return exc.code

    def test_shipping_pack_and_standalone(self):
        self.raw["scope"] = "<script>" + PRIVATE + "</script>"
        self.path_report.write_text(json.dumps(self.raw))
        self.decide(self.run_id, "rejected")
        output, page = self.root / "pack", self.root / "view.html"
        before = self.db.execute("SELECT * FROM reviews").fetchall()
        with patch.object(check, "evaluate") as evaluate, patch.object(verify_release, "verify") as verify:
            self.assertEqual(self.export("export-pack", output), 0)
            self.assertEqual(self.export("dashboard", page), 0)
            evaluate.assert_not_called()
            verify.assert_not_called()
        self.assertEqual(self.db.execute("SELECT * FROM reviews").fetchall(), before)
        pack.verify(output)
        self.assertEqual({p.name for p in output.iterdir()}, pack.EXPECTED)
        evidence = output / "evidence.json"
        self.assertNotIn(PRIVATE, evidence.read_text())
        summary = json.loads(evidence.read_text())["release_summary"]
        historical = summary["gate"]
        self.assertFalse(historical["authenticated"])
        self.assertEqual(historical["source"], "user_supplied")
        self.assertEqual(historical["status"], "passed")
        self.assertEqual(historical["human_review"], "approved")
        self.assertEqual(summary["review"]["status"], "rejected")
        for name in ("behavior", "integrity"):
            self.assertEqual(summary[name]["attempts"], [])
        for html in (page.read_text(), (output / "dashboard.html").read_text()):
            self.assertNotIn(PRIVATE, html)
            self.assertNotIn("The committed input could not be read", html)
            for text in (*self.pair, "12 tests run", "4/4 passed", "Final consistency · Passed",
                         "Policy identity at check time · Approved", "Human review at check time · Approved",
                         "Origin not independently authenticated", "Current release readiness was not evaluated",
                         "cannot satisfy a future gate", "Change rejected", "Synthetic clamp fixture unavailable",
                         "No recorded attempt", "b"*64, self.raw["policy_sha256"]):
                self.assertIn(text, html)
            self.assertLess(html.index("Recorded release gate"), html.index("Change rejected"))
        evidence.write_text(evidence.read_text().replace('"tests_run": 12', '"tests_run": 13'))
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            pack.verify(output)

    def test_no_gate_and_argument_dependencies(self):
        for command in ("dashboard", "export-pack"):
            for i in range(0, len(self.options), 2):
                out = self.root / "invalid"
                self.assertNotEqual(self.export(command, out, self.options[:i] + self.options[i+2:]), 0)
                self.assertFalse(out.exists())
        out = self.root / "legacy"
        self.assertEqual(self.export("export-pack", out, self.options[:6]), 0)
        pack.verify(out)
        self.assertNotIn("gate", json.loads((out / "evidence.json").read_text())["release_summary"])
        self.assertNotIn("Recorded release gate", (out / "dashboard.html").read_text())

    def test_identity_and_pass_contract(self):
        for key, value in (
            ("candidate.base_commit", self.target), ("candidate.target_commit", self.base),
            ("candidate.target_commit", self.target[:9]), ("candidate", None),
            ("schema_version", True), ("schema_version", 2), ("exit_code", False),
            ("policy_identity", "unconfirmed"), ("policy_sha256", "0"*64),
            ("checkout.head", self.base), ("checkout.untracked", 1), ("checkout.staged", True),
            ("checkout.unstaged", 1), ("evidence.human_review", "rejected"),
            ("evidence.interactive_required", False), ("evidence.interactive_runs", 0),
            ("evidence.linked_runs", 0), ("evidence", None), ("repository_regression", "failed"),
            ("verification", None), ("verification.tests_run", 3), ("verification.tests_run", 5.0),
            ("verification.privacy_passed", 3), ("verification.checks.tamper", "failed"),
            ("verification.cleanup", "failed"), ("verification.definition_sha256", "<script>"),
            ("verification.manifest_sha256", None), ("final_consistency", "incomplete"),
            ("findings", [{"code": "review_missing", "severity": "blocked", "action": PRIVATE}]),
            ("private", PRIVATE)):
            obj = data = deepcopy(self.raw)
            *parts, field = key.split(".")
            for part in parts:
                obj = obj[part]
            obj[field] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.load(data)
        self.path.write_text(json.dumps(json.loads(self.path.read_text()), sort_keys=True, indent=2))
        self.assertEqual(self.load(self.raw)["status"], "passed")
        self.write_policy(linked=False)
        out = self.root / "invalid"
        self.assertNotEqual(self.export("export-pack", out), 0)
        self.assertFalse(out.exists())

    def test_bad_files(self):
        for raw in (b"{", b"\xff", b"[]", b" " * (gate_report.MAX_BYTES+1),
                    self.path_report.read_bytes().replace(b'"staged":', b'"staged": 0, "staged":')):
            self.path_report.write_bytes(raw)
            with self.assertRaises(ValueError):
                gate_report.load(self.path_report, self.path, self.pair)
        link = self.root / "symlink"
        link.symlink_to(self.path_report)
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        for path in (link, fifo, self.root):
            with self.assertRaises(ValueError):
                gate_report.load(path, self.path, self.pair)

    def test_non_pass_and_redaction(self):
        self.file.write_text(PRIVATE)
        blocked = self.evaluate()
        self.assertEqual(blocked["status"], "blocked")
        blocked["findings"][0]["action"] = "<script>" + PRIVATE + "</script>"
        result = self.load(blocked)
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn(PRIVATE, json.dumps(result))
        self.assertNotIn("verification", result)
        self.file.unlink()
        incomplete = self.evaluate()
        self.assertEqual(self.load(incomplete)["status"], "incomplete")
        self.report.repository_regression = "interrupted"
        self.report.verification = None
        self.report.final_consistency = "not_run"
        self.report.add("interrupted", "interrupted")
        result = self.load(self.report.result())
        self.assertEqual(result["status"], "interrupted")
        self.assertNotIn("verification", result)
        page = self.root / "interrupted.html"
        self.assertEqual(self.export("dashboard", page), 0)
        self.assertIn("Privacy checks · Not reported", page.read_text())

    def test_inconsistent_non_pass(self):
        self.report.add("verification_timeout", "incomplete")
        with self.assertRaises(ValueError):
            self.load(self.report.result())
        self.report.verification = None
        self.report.repository_regression = "incomplete"
        self.assertEqual(self.load(self.report.result())["status"], "incomplete")
        self.decide(self.run_id, "rejected")
        blocked = self.evaluate()
        self.assertEqual(self.load(blocked)["human_review"], "rejected")
        blocked["evidence"]["human_review"] = "approved"
        with self.assertRaises(ValueError):
            self.load(blocked)

    def test_failed_verification(self):
        self.report.repository_regression = "failed"
        data = self.report.verification
        data.update(privacy_passed=3, manifest_sha256=None)
        data["checks"].update(regression="failed", privacy="failed", generate="not_run",
                              verify="not_run", tamper="not_run")
        self.report.add("privacy_failed")
        self.assertEqual(self.load(self.report.result())["verification"]["privacy"], "failed")
        data["checks"]["verify"] = "passed"
        with self.assertRaises(ValueError):
            self.load(self.report.result())
