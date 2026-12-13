"""Disposable Git fixtures for the repository workflow. Never verify this suite recursively."""

from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import release_suite, verify_release as workflow


class ReleaseVerificationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "--template=")
        self.test = self.repo / "test_fixture.py"

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
            cwd=self.repo, text=True, env=dict(PATH=os.defpath, GIT_CONFIG_GLOBAL=os.devnull,
                                                GIT_CONFIG_NOSYSTEM="1")).strip()

    def commit_fixture(self, body):
        self.test.write_text("import unittest, os, time\nclass Case(unittest.TestCase):\n"
                             f"    def test_fixture(self):\n        {body}\n")
        self.git("add", ".")
        self.git("commit", "-qm", "synthetic fixture")
        return self.git("rev-parse", "HEAD")

    def include_privacy_stubs(self):
        # Stand in for named checks to test coverage accounting on a tiny synthetic suite.
        tests = self.repo / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        for name in release_suite.PRIVACY:
            _, module, case, method = name.split(".")
            (tests / f"{module}.py").write_text(
                f"import unittest\nclass {case}(unittest.TestCase):\n    def {method}(self): pass\n")

    def verify(self, selector="HEAD"):
        roots = []

        def temporary(**kwargs):
            kwargs["dir"] = self.repo.parent
            temp = TemporaryDirectory(**kwargs)
            roots.append(Path(temp.name))
            return temp

        with patch.object(workflow, "TemporaryDirectory", side_effect=temporary):
            report = workflow.verify(self.repo, selector)
        self.assertEqual(report["cleanup"], "passed")
        self.assertEqual(len(roots), 1)
        self.assertFalse(roots[0].exists())
        for private in (str(self.repo), str(roots[0]), "PRIVATE_CANARY"):
            self.assertNotIn(private, json.dumps(report) + workflow.summary(report))
        return report

    def test_exact_revision_real_pack_and_dirty_source_untouched(self):
        self.include_privacy_stubs()
        for name in ("scripts/dashboard-demo.sh", "aibb/dashboard.html"):
            target = self.repo / name
            target.parent.mkdir()
            shutil.copyfile(workflow.ROOT / name, target)
        modules = ("__init__ __main__ behavior capture change cli dashboard pack release "
                   "review revision session_import store verification")
        for module in modules.split():
            name = f"aibb/{module}.py"
            shutil.copyfile(workflow.ROOT / name, self.repo / name)
        for variant in "abc":
            name = f"tests/fixtures/clamp/{variant}.py"
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(workflow.ROOT / name, self.repo / name)
        oid = self.commit_fixture("self.assertNotIn('PRIVATE_CANARY', os.environ)")
        head = self.commit_fixture("self.fail()")
        self.test.write_text("dirty")
        (self.repo / "test_untracked.py").write_text("raise RuntimeError")
        before = self.git("status", "--porcelain")
        with patch.dict(os.environ, {"PRIVATE_CANARY": "value", "GIT_DIR": "invalid"}):
            report = self.verify(oid[:10])
        self.assertEqual(report["revision"], oid)
        self.assertEqual(report["outcome"], "passed")
        self.assertEqual(set(report["checks"].values()), {"passed"})
        self.assertEqual(report["tests"]["counts"]["run"], 5)
        self.assertEqual(report["tests"]["exit_code"], 0)
        self.assertRegex(report["manifest_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertEqual(self.test.read_text(), "dirty")
        self.assertEqual(len(self.git("worktree", "list").splitlines()), 1)

    def test_failure_real_counts_and_definition_changes(self):
        first = self.commit_fixture("print('OK'); self.fail('PRIVATE_CANARY')")
        self.commit_fixture("raise RuntimeError('PRIVATE_CANARY')")
        failed = self.verify(first)
        error = self.verify()
        for report in (failed, error):
            self.assertEqual(report["outcome"], "failed")
            self.assertEqual(report["checks"]["regression"], "failed")
            self.assertEqual(report["tests"]["exit_code"], 1)
            self.assertEqual(report["tests"]["counts"]["passed"], 0)
            self.assertEqual(report["checks"]["generate"], "not_run")
        self.assertEqual(failed["tests"]["counts"]["failures"], 1)
        self.assertEqual(error["tests"]["counts"]["errors"], 1)
        digest = failed["tests"]["definition_sha256"]
        self.assertEqual(digest, self.verify("HEAD~1")["tests"]["definition_sha256"])
        self.assertNotEqual(digest, error["tests"]["definition_sha256"])

    def test_zero_tests_skips_missing_privacy_and_missing_result(self):
        self.commit_fixture("pass")
        report = self.verify()
        self.assertEqual(report["checks"]["privacy"], "incomplete")
        self.assertEqual(report["checks"]["generate"], "not_run")
        self.assertEqual(report["outcome"], "incomplete")
        self.commit_fixture("self.skipTest('PRIVATE_CANARY')")
        report = self.verify()
        self.assertEqual(report["tests"]["counts"]["skipped"], 1)
        self.assertEqual(report["outcome"], "incomplete")
        self.commit_fixture("os._exit(0)")
        report = self.verify()
        self.assertIsNone(report["tests"]["counts"])
        self.assertEqual(report["tests"]["exit_code"], 0)
        self.assertEqual(report["outcome"], "incomplete")
        self.test.unlink()
        self.git("commit", "-qam", "no tests")
        report = self.verify()
        self.assertEqual(report["tests"]["counts"]["run"], 0)
        self.assertEqual(report["outcome"], "incomplete")

    def test_interrupted_suite_and_timeout(self):
        self.commit_fixture("raise KeyboardInterrupt")
        report = self.verify()
        self.assertEqual(report["outcome"], "interrupted")
        self.assertEqual(report["tests"]["exit_code"], 130)
        self.assertEqual(report["tests"]["counts"]["run"], 1)
        self.assertEqual(report["checks"]["generate"], "not_run")
        self.commit_fixture("time.sleep(60)")
        with patch.object(workflow, "TIMEOUT", 0.1):
            report = self.verify()
        self.assertTrue(report["timed_out"])
        self.assertEqual(report["outcome"], "incomplete")
        self.assertIsNone(report["tests"]["counts"])
        self.assertLess(report["tests"]["exit_code"], 0)

    def test_cancel_running_worker_reaps_child(self):
        self.commit_fixture("time.sleep(60)")
        children = []
        communicate = subprocess.Popen.communicate

        def cancel(process, *args, **kwargs):
            if process.args[0] == sys.executable:
                children.append(process)
                raise KeyboardInterrupt
            return communicate(process, *args, **kwargs)

        with patch.object(subprocess.Popen, "communicate", cancel):
            report = self.verify()
        child, = children
        self.assertLess(child.returncode, 0)
        self.assertEqual(report["tests"]["exit_code"], child.returncode)
        self.assertEqual(report["checks"]["regression"], "interrupted")
        self.assertEqual(report["outcome"], "interrupted")

    def test_missing_cleanup_blocks_success(self):
        # Simulate a context manager leaving its directory behind. setUp owns cleanup.
        leftover = self.repo.parent / "leftover"
        leftover.mkdir()
        with patch.object(workflow, "TemporaryDirectory", return_value=nullcontext(leftover)), \
                patch.object(workflow, "run_checks", return_value=True):
            report = workflow.verify(self.repo, "HEAD")
        self.assertEqual(report["cleanup"], "incomplete")
        self.assertEqual(report["outcome"], "incomplete")

    def test_failed_privacy_check_and_checkout_mutation(self):
        self.include_privacy_stubs()
        self.commit_fixture("open('unexpected', 'w').close()")
        report = self.verify()
        self.assertEqual(report["checks"]["regression"], "incomplete")
        self.assertEqual(report["checks"]["generate"], "not_run")
        stub = self.repo / "tests/test_capture.py"
        stub.write_text(stub.read_text().replace(": pass", ": self.fail()"))
        self.commit_fixture("pass")
        report = self.verify()
        self.assertEqual(report["checks"]["privacy"], "failed")
        self.assertEqual(report["tests"]["counts"]["privacy_failed"], 1)
        self.assertEqual(report["outcome"], "failed")

    def test_invalid_or_non_commit_revision_never_starts_tests(self):
        self.commit_fixture("pass")
        for selector in ("", "--help", "PRIVATE_CANARY", "HEAD:test_fixture.py", "HEAD^{tree}"):
            with self.subTest(selector=selector):
                report = self.verify(selector)
                self.assertEqual(report["checks"]["resolve"], "failed")
                self.assertIsNone(report["revision"])
                self.assertIsNone(report["tests"]["exit_code"])
                self.assertEqual(report["checks"]["checkout"], "not_run")

    def test_cli_requires_revision_and_rejects_commands(self):
        command = [sys.executable, "-I", "-B", workflow.__file__]
        for args in ([], ["--revision", "HEAD", "--command", "true"]):
            result = subprocess.run([*command, *args], capture_output=True)
            self.assertEqual(result.returncode, 2)
        result = subprocess.run([*command, "--revision", "HEAD:PRIVATE_CANARY"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["outcome"], "failed")
        self.assertIn(b"unresolved", result.stderr)
        self.assertNotIn(b"PRIVATE_CANARY", result.stdout + result.stderr)

    def test_unrelated_verifier_error_does_not_prove_tamper_rejection(self):
        self.include_privacy_stubs()
        self.commit_fixture("pass")

        def synthetic_pack(work, env, root):
            path = root / "fake"
            path.mkdir()
            (path / "manifest.json").write_bytes(b"{}")
            (path / "README.md").touch()
            return path

        original = workflow.command
        for response in ((0, b"", b""), (1, b"", b"unrelated error")):
            results = iter([(0, b"", b""), response])

            def command(args, *rest, **kwargs):
                if "verify-pack" in args:
                    return next(results)
                return original(args, *rest, **kwargs)

            with patch.object(workflow, "generate_pack", synthetic_pack), \
                    patch.object(workflow, "command", command):
                report = self.verify()
            self.assertEqual(report["checks"]["tamper"], "failed")
            self.assertEqual(report["outcome"], "failed")
