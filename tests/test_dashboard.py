"""Offline dashboard export, sensitive content and real fixture history."""

from base64 import b64encode
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from aibb import change, dashboard, review, revision, store


class DashboardTests(unittest.TestCase):
    def test_cli_redaction_and_safe_approved_export(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            repo.mkdir()

            def git(*args):
                return revision._git(repo, "-c", "user.name=Fixture",
                                     "-c", "user.email=fixture@example.invalid", *args,
                                     error="fixture Git failed").decode().strip()

            git("init", "-q", "--template=")
            git("commit", "--allow-empty", "-qm", "baseline")
            base = git("rev-parse", "HEAD")
            payload = "<script>PRIVATE_CANARY</script>"
            (repo / "note.txt").write_text(payload + "\n")
            git("add", "note.txt")
            git("commit", "-qm", "markup fixture")
            target = git("rev-parse", "HEAD")
            state = root / "state"
            with store.open_store(state) as db:
                run = store.start_run(db, "build")
                revision.associate(db, run, repo, base, target)
                change.record_request(db, run, payload.encode())
                review.record(db, base, target, "approved", payload, [run], [])

            def export(path, *options):
                return subprocess.run(
                    [sys.executable, "-B", "-m", "aibb", "--state-dir", state,
                     "dashboard", "--output", path, *options], capture_output=True, text=True,
                )

            default = root / "default.html"
            self.assertEqual(export(default, "--repo", repo).returncode, 0)
            self.assertNotIn("PRIVATE_CANARY", default.read_text())
            self.assertIn('data-status="incomplete"', default.read_text())
            self.assertIn('data-status="unverified"', default.read_text())
            approved = root / "approved.html"
            self.assertEqual(export(approved, "--include-sensitive").returncode, 2)
            result = export(approved, "--repo", repo, "--include-sensitive")
            self.assertEqual(result.returncode, 0, result.stderr)
            page = approved.read_text()
            self.assertEqual(page.count("&lt;script&gt;PRIVATE_CANARY&lt;/script&gt;"), 3)
            self.assertNotIn(payload, page)
            self.assertIn('class="add">+&lt;script&gt;', page)
            self.assertEqual(approved.stat().st_mode & 0o777, 0o600)
            self.assertEqual(export(approved).returncode, 1)
            self.assertEqual(approved.read_text(), page)

    def test_demo_generates_real_pass_fail_pass_reports(self):
        with TemporaryDirectory() as temp:
            result = subprocess.run(
                ["bash", "scripts/dashboard-demo.sh"], capture_output=True, text=True,
                env={**os.environ, "TMPDIR": temp}, check=True,
            )
            page = Path(result.stdout.strip()).read_text()
            runs = page.split('<section id="run-')[1:]
            self.assertEqual(len(runs), 3)
            for run, outcome, decision in zip(
                runs, ("passed", "failed", "passed"), ("approved", "changes_requested", "approved"),
            ):
                self.assertEqual(run.count(f'data-status="{outcome}"'), 2)
                self.assertIn(f'data-status="{decision}"', run)
                self.assertIn("Clamp the value to 0 through 100.", run)
                self.assertIn("Tested revision", run)
                self.assertIn("Cited attempts", run)
            self.assertIn("Assertion failed", runs[1])
            self.assertIn('class="remove">-    return max(0, value)', runs[2])
            self.assertIn('class="add">+    if value &gt; 100:', runs[2])
            self.assertNotIn("dirty worktree content", page)

    def test_offline_timeline_script_matches_content_security_policy(self):
        page = dashboard.render_snapshot([])
        script = page.split("<script>")[1].split("</script>")[0]
        digest = b64encode(sha256(script.encode()).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}'", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("Release Evidence Summary", page)
        self.assertIn("Development timeline", page)
        self.assertNotIn("https://", page)

    def test_redacted_demo_keeps_decision_without_private_fields(self):
        with TemporaryDirectory() as temp:
            result = subprocess.run(
                ["bash", "scripts/dashboard-demo.sh", "--release", "--redacted"],
                capture_output=True, text=True, env={**os.environ, "TMPDIR": temp}, check=True,
            )
            page = Path(result.stdout.strip()).read_text()
            for text in ("Clamp the value", "clamp.py", "Synthetic fixture reviewed.", "return max("):
                self.assertNotIn(text, page)
            for text in ("Request text omitted", "Diff omitted", "Reason omitted", "Changes requested",
                         "failed behavior test", "Current integrity is unconfirmed"):
                self.assertIn(text, page)

    def test_empty_database(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "dashboard.html"
            with store.open_store(root / "state") as db:
                dashboard.generate(db, output)
            self.assertIn("No runs recorded", output.read_text())
