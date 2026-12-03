"""Recorder-owned behavioral test for the reviewed synthetic clamp fixtures."""

CHECK = "synthetic-clamp"
INPUT = "clamp.py"
# Reviewed sources in tests/fixtures/clamp, in A/B/C order.
REVIEWED_DIGESTS = (
    "7f4583c79be83aeb68f8a9afdac3f39b85a65dc5a8d2d8f0849302a7eee0036d",
    "ab83f3ea53bd1431ce25833f369737955ece4f6e8566a687e4e68ba4c4499d1f",
    "38c1231c2e651b3a69bcf7313cee2673619dcb95c246e739971df6f4ab050d84",
)

EXITS = {
    42: ("failed", "assertion_failed"),
    43: ("unverified", "zero_tests"),
    44: ("passed", "behavior_matched"),
}

# Only the reviewed bytes may reach this program. The exit protocol requires
# the runner to reach its completion checks, even when the child exits cleanly.
PROGRAM = """import sys
import unittest

fixture = {}
exec(compile(sys.stdin.buffer.read(), 'clamp.py', 'exec'), fixture)
clamp = fixture['clamp']

class ClampTest(unittest.TestCase):
    def test_lower_bound(self):
        self.assertEqual(clamp(-5), 0)
        self.assertEqual(clamp(0), 0)

    def test_interior(self):
        self.assertEqual(clamp(37), 37)

    def test_upper_bound(self):
        self.assertEqual(clamp(100), 100)
        self.assertEqual(clamp(105), 100)

suite = unittest.defaultTestLoader.loadTestsFromTestCase(ClampTest)
result = unittest.TextTestRunner().run(suite)
if result.testsRun == 0:
    sys.exit(43)
if (result.testsRun != 3 or result.skipped or result.errors
        or result.expectedFailures or result.unexpectedSuccesses):
    sys.exit(1)
sys.exit(42 if result.failures else 44)
"""
