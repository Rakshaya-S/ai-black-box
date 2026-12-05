"""Portable pack snapshots, disclosure, reproducibility and verification."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aibb import change, pack, revision, review, store


class PackTests(unittest.TestCase):
    def test_default_and_approved_exports_are_reproducible(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            repo.mkdir()

            def git(*args):
                return revision._git(repo, "-c", "user.name=Fixture",
                                     "-c", "user.email=fixture@example.invalid", *args,
                                     error="fixture Git failed").decode().strip()

            git("init", "-q", "--template=")
            git("commit", "--allow-empty", "-qm", "base")
            payload = "<script>PRIVATE_CANARY</script>"
            (repo / "note.txt").write_text(payload + "\n")
            git("add", "note.txt")
            git("commit", "-qm", "target")
            with store.open_store(root / "state") as db:
                run = store.start_run(db, "build")
                revision.associate(db, run, repo, "HEAD~1", "HEAD")
                pair = store.read_run(db, run)["revision"]
                change.record_request(db, run, payload.encode())
                review.record(db, pair["base_commit"], pair["target_commit"],
                              "approved", payload, [run], [])
                for name, approved in (("default", False), ("approved", True), ("repeat", True)):
                    pack.generate(db, root / name, repo=repo, sensitive=approved)
                    pack.verify(root / name)
                    self.assertEqual((root / name).stat().st_mode & 0o777, 0o700)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    pack.generate(db, root / "approved", repo=repo, sensitive=True)
            for file in (root / "approved").iterdir():
                self.assertEqual(file.read_bytes(), (root / "repeat" / file.name).read_bytes())
                self.assertEqual(file.stat().st_mode & 0o777, 0o600)
            for file in (root / "default").iterdir():
                self.assertNotIn(b"PRIVATE_CANARY", file.read_bytes())
            data = json.loads((root / "default/evidence.json").read_text())
            self.assertEqual(data["lifecycle"]["ship"]["status"], "missing")
            self.assertEqual(data["lifecycle"]["build"]["runs"], [{"id": run, "state": "incomplete"}])
            self.assertEqual(data["runs"][0]["change_report"]["request"]["source"], "developer_confirmed")
            approved_data = json.loads((root / "approved/evidence.json").read_text())
            self.assertEqual(approved_data["runs"][0]["change_report"]["request"]["excerpt"], payload)
            html = (root / "approved/dashboard.html").read_text()
            self.assertNotIn(payload, html)
            self.assertEqual(html.count("&lt;script&gt;PRIVATE_CANARY&lt;/script&gt;"), 3)

    def test_snapshot_excludes_writes_after_collection_begins(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            state = root / "state"
            with store.open_store(state) as db:
                run = store.start_run(db, "build")
                original_report = change.report

                def report(copy, *args, **kwargs):
                    with store.open_store(state) as writer:
                        change.record_request(writer, run, b"Added after snapshot")
                    return original_report(copy, *args, **kwargs)

                with patch("aibb.dashboard.change.report", side_effect=report):
                    pack.generate(db, root / "pack")
                self.assertIsNotNone(change.report(db, run)["request"])
            for name in ("dashboard.html", "evidence.json"):
                self.assertNotIn("Added after snapshot", (root / "pack" / name).read_text())
            data = json.loads((root / "pack/evidence.json").read_text())
            self.assertIsNone(data["runs"][0]["change_report"]["request"])

    def test_demo_integrity_and_inventory(self):
        with TemporaryDirectory() as temp:
            result = subprocess.run(
                ["bash", "scripts/dashboard-demo.sh", "--pack"], capture_output=True, text=True,
                env={**os.environ, "TMPDIR": temp}, check=True,
            )
            output = Path(result.stdout.strip())
            data = json.loads((output / "evidence.json").read_text())
            page = (output / "dashboard.html").read_text()
            for entry, outcome, decision in zip(data["runs"], ("passed", "failed", "passed"),
                                                ("approved", "changes_requested", "approved"),
                                                strict=True):
                report = entry["change_report"]
                attempt, = report["verification_history"]
                review_entry, = report["reviews"]
                self.assertEqual(attempt["outcome"], outcome)
                self.assertEqual(attempt["target_commit"], report["revision"]["target_commit"])
                self.assertEqual(review_entry["decision"], decision)
                self.assertEqual(review_entry["attempt_ids"], [attempt["id"]])
                self.assertIn(attempt["id"], page)
                self.assertIn(attempt["target_commit"], page)
            command = [sys.executable, "-B", "-m", "aibb", "--state-dir", Path(temp) / "unused",
                       "verify-pack", output]
            subprocess.run(command, capture_output=True, check=True)
            self.assertFalse((Path(temp) / "unused").exists())
            readme = output / "README.md"
            original = readme.read_bytes()
            readme.write_bytes(original + b"changed")
            result = subprocess.run(command, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"fingerprint mismatch: README.md", result.stderr)
            readme.unlink()
            with self.assertRaisesRegex(ValueError, "missing files"):
                pack.verify(output)
            readme.write_bytes(original)
            extra = output / "extra"
            extra.touch()
            with self.assertRaisesRegex(ValueError, "unexpected files"):
                pack.verify(output)
            extra.unlink()
            readme.rename(extra)
            readme.symlink_to(extra)
            with self.assertRaisesRegex(ValueError, "unexpected files"):
                pack.verify(output)
            extra.rename(Path(temp) / "outside")
            with self.assertRaises(OSError):
                pack.verify(output)
