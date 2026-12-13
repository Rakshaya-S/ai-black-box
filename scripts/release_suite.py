"""Fixed unittest worker. Only aggregate counts cross the process boundary."""

import json
import os
from pathlib import Path
import sys
import unittest


PRIVACY = {
    "tests.test_capture.CaptureTests.test_incremental_order_replay_outcomes_and_storage_privacy",
    "tests.test_session_import.ImportTests.test_pagination_repeat_and_default_export_privacy",
    "tests.test_pack.PackTests.test_default_and_approved_exports_are_reproducible",
    "tests.test_release_summary.ReleaseTests.test_dashboard_pack_parity_reproducibility_and_disclosure",
}


class Counts(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.passed = 0
        self.privacy_passed = set()

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1
        if test.id() in PRIVACY:
            self.privacy_passed.add(test.id())


def main():
    # Isolated Python starts without the script or checkout on sys.path.
    sys.path.insert(0, os.getcwd())
    suite = unittest.defaultTestLoader.discover(".")
    discovered = suite.countTestCases()
    result = Counts()
    try:
        suite.run(result)
    except KeyboardInterrupt:
        code = 130
    else:
        code = 0 if result.wasSuccessful() else 1
    privacy_failures = {test.id() for test, _ in result.failures + result.errors} & PRIVACY
    counts = dict(discovered=discovered, run=result.testsRun, passed=result.passed,
                  failures=len(result.failures), errors=len(result.errors),
                  skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                  unexpected_successes=len(result.unexpectedSuccesses),
                  privacy_passed=len(result.privacy_passed), privacy_failed=len(privacy_failures),
                  privacy_required=len(PRIVACY))
    Path(sys.argv[1]).write_text(json.dumps(counts))
    return code


if __name__ == "__main__":
    sys.exit(main())
