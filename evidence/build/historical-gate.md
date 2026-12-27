# M4.1 · Historical release gate evidence

**December 19, 2026 · Asia/Kolkata · Build and Test.** Developer-selected GPT-6.3 Astra / Medium reasoning effort. Effective runtime model and effort are unknown. Developer review and public disclosure review remain pending.

The developer reported that the M4 gate passed with 57 regression tests and four privacy checks while the dashboard showed missing run-level attempts. Codex did not inspect private M4 evidence or reconstruct its report. [Export instructions](../../README.md#include-a-historical-gate-result) cover attaching an existing v1 result. Both outputs use the same field allowlist, exact resolved revisions and canonical policy digest. Early reports lacking either identity cannot be attached.

The latest stored review and synthetic clamp and file attempts remain separate. A supplied report can be fabricated. Validation and manifest consistency cannot authenticate execution, enrollment, authorship or the evidence store. No independent checksum reference was available. Only a fresh gate can evaluate current requirements. No report timestamps or durations are inferred.

## Codex-observed verification

Working tree based on `0fa3b0f67a5c9f6446741c028457725c47f71360`. The ordered checksum list for 43 application, script and test files, including untracked additions, hashed to `b54c24077b406642f34b0a92981a25887548c285654c759b7075810a9185ce04`.

```bash
git ls-files -z --cached --others --exclude-standard -- aibb scripts tests |
  LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
python3 -B -m unittest tests.test_gate_report tests.test_pack tests.test_dashboard tests.test_release_summary
python3 -B -m unittest discover
git diff --check
```

- Initial focused run passed 36 tests. After expanding non-PASS validation, the 37-test run produced 22 errors from an out-of-scope variable. Correcting the finding-code projection restored 37/37 in 31.407 seconds. No existing assertions changed.
- One sequential full discovery passed 159/159 in 121.026 seconds. Whitespace check passed. These are development tests of the working tree, separate from candidate verification.
- Synthetic shipping-like export with a supplied fixture PASS and 12 reported tests passed offline HTML parsing and manifest verification. Checked gate placement, provenance, privacy count, approval, absent attempts, fixture wording, local references and content security policy. No browser layout or interaction check. Temporary fixture and pack cleaned up.
- Automated cases cover mismatched revisions and policies, malformed files, contradictory outcomes, omitted private text, later rejection, historical non-PASS results, legacy export and tampering. No gate execution or approval occurs during export.
