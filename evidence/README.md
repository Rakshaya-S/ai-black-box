# AI Black Box · Codex Evidence Pack index

**Current scope · December 13, 2026.** Start with the [approved competition MVP and acceptance criteria](../docs/plan/competition-mvp.md), [genuine project dogfood record](build/dogfood.md) and [model and reasoning-effort register](plan/model-decisions.md). The developer approved the [Release Evidence Summary scope](../docs/plan/release-evidence-summary.md). [Working-tree implementation and synthetic checks](build/release-summary.md) passed the focused and full regression suites. The [release verification workflow](automate/release-verification.md) passed on the committed summary baseline. Verification of a candidate containing the automation is pending. Feature freeze is December 19. Internal submission is targeted for December 26.

The earlier research, architecture decision and failed live experiments retain their original dates and conclusions. The current capture decision supersedes the historical live gate. This index links development evidence. The private application pack is separate and awaits disclosure review.

**Manually assembled review copy.** Understand work units Day 1, Day 2 and Day 3 each have the actual execution date **December 1, 2026** (Asia/Kolkata). Plan approval and initial Build evidence are dated **December 2, 2026**.

| Work unit | Report | Evidence and outcome |
|---|---|---|
| Day 1 · Understand the problem | [Original research and sources](../docs/research/day-01-research-report.md) | [Original prompt and execution record](understand/day-01.md). Developer accepted the recommendation to refine and retain the project. |
| Day 2 · Technical feasibility | [Feasibility report](../docs/research/day-02-feasibility-report.md) | [Experiment and recovery record](understand/day-02.md). Revision-specific verification accepted within a synthetic Git fixture. Live Codex capture blocked. |
| Day 3 · Privacy, integrity and MVP scope | [Validation report and release gates](../docs/research/day-03-validation-report.md) | [Executed check and measured output](understand/day-03.md). Synthetic privacy and integrity checks passed within their documented bounds. Understand findings accepted. |
| Capture architecture follow-up | [Comparison and official sources](../docs/research/codex-capture-alternatives.md) | [Original prompt and decision](understand/capture-alternatives.md). Developer retained `codex exec --json` for the MVP. Both proposed execution environments remain untested. |

**Supporting artifacts:** [Repository agent instructions](../AGENTS.md) and [Day 2 recovery harness](../experiments/day02_codex_capture.py). Reading the evidence requires no execution. The synthetic source embedded in the Day 3 evidence intentionally contains the privacy test markers; the zero-occurrence result applies to that experiment’s three generated pack files.

## Lifecycle coverage

| Stage | Current evidence |
|---|---|
| Understand | The developer accepted the findings, including the live capture blocker. Earlier records preserve their status at the time of writing. |
| Plan | [December 2 approval](plan/architecture.md) and [original plan](../docs/plan/mvp.md). [December 13 revision](../docs/plan/competition-mvp.md) adopts explicit interactive import and defers live capture. |
| Build | [Initial CLI and SQLite foundation](build/foundation.md). [Synthetic JSONL processing](build/jsonl.md). [Explicit Git revision integration](build/revision.md). [Independent committed-input verification](build/verification.md). [December 3 personal preflight](build/capture-preflight.md) reproduced the host helper failure on CLI 0.173.0. [Developer-confirmed review records](build/review.md). [Independent synthetic software testing](build/behavior.md). [Prompt-to-diff integration and CLI walkthrough](build/change.md). [Browser dashboard and synthetic demo](build/dashboard.md). [Portable Evidence Pack](build/pack.md). [Explicit interactive session import](build/session-import.md) passed on a genuine disposable fixture. [December 13 project dogfooding](build/dogfood.md) links two of five imported VS Code turns to the dashboard change. Automatic live-stream capture remains unverified and deferred. [Release Evidence Summary and synthetic demo](build/release-summary.md) implemented. |
| Test | [Developer-reported manual checks and nine passing automated tests on synthetic inputs](build/foundation.md). [Developer manual checks and 13 automated tests passed on synthetic JSONL](build/jsonl.md). [Developer manual checks and 17 automated tests passed with revision integration](build/revision.md). [Developer manual checks and 26 passing recorder regression tests for committed file integrity](build/verification.md). [29 tests passed after review integration](build/review.md#observed-build-verification). [34 recorder regression tests passed after behavioral verification integration](build/behavior.md#observed-build-results). [Developer independently confirmed the Module 7 walkthrough and 36 passing regression tests](build/change.md#independent-developer-verification--december-5-2026). [39 recorder regression tests and a browser demo verified](build/dashboard.md#observed-build-verification). [42 tests and portable pack verification](build/pack.md#observed-build-verification). [Developer-confirmed genuine fixture import, Chrome dashboard, pack verification and 52 passing tests](build/session-import.md#independent-developer-verification--december-12-2026). [December 13 independent developer verification](build/session-import.md#independent-developer-verification--december-13-2026) confirmed 15 passing synthetic importer tests and 57 passing regression tests. [Independent developer verification of dashboard turn summaries](build/session-import.md#independent-verification-of-turn-summaries--december-13-2026) confirmed 19 passing focused tests and 61 passing regression tests. [Independent developer verification of CLI and VS Code source compatibility](build/session-import.md#independent-source-compatibility-verification--december-13-2026) confirmed 23 passing importer tests and 65 passing regression tests on synthetic fixtures. [Developer-confirmed 0.177.4 import, deduplication, file integrity, pack consistency and Chrome inspection](build/dogfood.md). General-purpose behavioral verification is outside the MVP. [Release summary verification](build/release-summary.md#observed-verification) passed 12 focused tests and 77 tests in full discovery. [Independent developer verification](build/release-summary.md#independent-developer-verification) confirmed both suites, whitespace validation, 11 changed files, Chrome inspection and pack consistency. [Release verification tests](automate/release-verification.md#test) passed on the working tree. [Independent developer verification](automate/release-verification.md#independent-developer-verification) confirmed 10 focused and 87 full working-tree tests, plus 77 tests on the committed baseline. Final candidate testing is pending. |
| Review | [Developer approved the dashboard change](build/dogfood.md) from `a229ea0` to `36d874f`, citing the passing committed-file integrity check. [Focused release summary code review](build/release-summary.md#final-focused-code-review) found no blocking issues and recorded one citation classification limitation. [Focused automation review](automate/release-verification.md#final-focused-review) found no release blockers for trusted local revisions. Independent reader evaluation and public disclosure review pending. |
| Document | [Setup and runnable demo](../README.md), [decision register](plan/model-decisions.md) and [updated roadmap](../docs/plan/competition-mvp.md#execution-roadmap). Final release instructions and competition pack pending. |
| Ship | [Synthetic release rehearsal](automate/release-verification.md#ship) verified the pack and rejected tampering on `443800d`. Final revision, human release decision and shipment pending. |
| Automate | [December 13 workflow execution](automate/release-verification.md#automate) and [machine-readable baseline result](automate/443800d.json). Exit 0 on `443800d`. Repeat after the workflow is committed. |

## File fingerprints for the repository snapshot

SHA-256 over the exact file bytes, with paths relative to the repository root. These hashes support later comparisons to a separately kept copy. Editing both the documents and this index can replace the reference. The index excludes itself.

```text
2dd2683d0b60261ce862c8b6ec8384950dd4e8ac2a45c3ac5d623fe5d8deeb90  docs/research/day-01-research-report.md
b4c62f243ac04b48532517ea6ff4e53ed7bb690d1b97f5113b1d0c0d16b6fc64  docs/research/day-02-feasibility-report.md
43c918b5a5186940ec4d078c5ed9944ca992d4c0a7568b1d96d2dc8197a18dea  docs/research/day-03-validation-report.md
a17bfbe3a400c035015989b4bb8d55cf7935a5f4b17f38bc66299a23264ebec1  docs/research/codex-capture-alternatives.md
53c239ebf7c4de47db9711472ecaf6d277b559f3421332f16f051ff249c7211c  evidence/understand/day-01.md
bcdb77ca5e2d89a5d18e949013e1feabcce22bcd5a12fd5812b46ded5c518d4b  evidence/understand/day-02.md
038a439129fb4db6c9e0adecd2e6d887b461db6fdf7f7efd2db711b8defd9c3c  evidence/understand/day-03.md
5d040858e203caaa14ffebd468f37e938fc633815d888a896a01f9c8f19e60ee  evidence/understand/capture-alternatives.md
ae9013c123fdd1f11f4a7e63af70ce5afc5af53e9da82cfe95d68c8044bd2c0c  experiments/day02_codex_capture.py
7b0e15b43797ac0cd2ffcf7ee88db65e61a65dc63323235fb54a6bc7136b419d  AGENTS.md
2cb0a93b583cb340c248c1624d0261b8a3b5e776fbd8df4ce81bcec5fac17123  README.md
639acebe697dc8dcb9ad9c61d0a7e9cd17f54829f666e4c3d311a83978f6d7d6  docs/plan/competition-mvp.md
7085e599f1bea6272600fdbcedd23d6202b8c1dc6d2bdfe6885e84499874cd93  docs/plan/release-evidence-summary.md
d0d52adce833f9a24c396594d7b02f63e98088f03250f914ac5b67c882d1059b  evidence/plan/model-decisions.md
398aa2a3d0d9daacf0b00db51f6bf8ecccb083e7481fe441f701814233cb44f6  evidence/build/dogfood.md
794ad52569602c22ada693082aa8555ebfced690343392b2f7c9350237d710d8  evidence/build/release-summary.md
f053684ac0eb76c85dc59ce4ccb36177763230cbcdd50f1d9259ec525cc3feff  scripts/verify_release.py
5468b137bc690105029ec09034bd170d9f291c22206d192b6d5f5ed23faa715d  scripts/release_suite.py
6022dccc9d5f0649fd6101699313fcd9857ecc266448dc0fe24e8cff4f4419ef  tests/test_release_verification.py
11eb69da93cfedb5d383bd1a5d73a0da50c519cfb5f3483b06f42062f683eedd  evidence/automate/release-verification.md
0a132183bf956c07d057257adddf480e43b3f36372be849338f079ec13814d7d  evidence/automate/443800d.json
e3c56f8a9d9246903703df8c05381beb41199d836ffec33b2c66ddac21cf2d03  docs/plan/mvp.md
7365af80c73e21872229d476968ac19a6fe82d3cdbe309e311f6ab5376ef1e01  evidence/plan/architecture.md
71286b065fd70ab9b16c2b9de015479bc894cf6de4157a0a07994203a30b7b51  evidence/build/foundation.md
f2db0ab9d7b9ad0fc3465cb26a16a5406107e11a24d41cbe26e420e85ed8a7b3  evidence/build/jsonl.md
4cf54ef2a8ded5d476cbc8c2560ce10fd0f5fe4cfd577aa7e5cca38ed580c511  evidence/build/revision.md
1f4259f2c78f3d2966ea2d78c17701d9da1e9123df02c074a5c5d2f5fec9de5d  evidence/build/verification.md
497ba31c8486ccc985b450f730837474a626c3a56a5411b653c28fe86f6a39cd  evidence/build/capture-preflight.md
a7a0c875384ab212b7cd7adab4948afe25b20796ec932d6b9e5456e2c78cac10  evidence/build/review.md
eff1923efeb13c6bc28b9cc0dcf595a1302355dcfd1f51dd42c070dd5e26901b  evidence/build/behavior.md
32db74b6343f9fac8100d2d4458ef2b3443044c7e7c4876e47d1f7ce7c391328  evidence/build/change.md
7727483e1147ed8edf1768882afff067ba0f023f22217a2e277885028c090cab  evidence/build/dashboard.md
6a68bebc803b6b02791e99ce3225d6239d6e6146b1500a0e336413af1d72415c  evidence/build/pack.md
05dce044e85271e81717405ed020d370a670735cdc6e0bbf06f97cde843c0d65  evidence/build/session-import.md
```

## Experiment A host preflight follow-up · December 1, 2026

The developer reported exit 1 at `sandbox_isolation`, empty diagnostics, zero model executions and verified cleanup. A host reproduction using the [instrumented harness](../experiments/day02_codex_capture.py) on base revision `3f0f1a3c9d84bf5c64ea3f2015d05408a6dd4ae0` identified Bubblewrap's failed exec of the Linux sandbox helper under the personal Codex home. It returned ENOENT before the shell assertions ran. The final `--check` returned `sandbox_helper_exec_enoent`, exit 1, zero exec launches and verified fixture cleanup. The harness emits only fixed diagnostic labels for known failures and keeps raw subprocess output and private paths out of the report. The isolation profile remains enforced.

Five synthetic no-model checks passed for marker unreadability, sibling readability, fixture write failure, probe success and suppression of unrecognized output. Host isolation assertions and live event capture remain unverified. The developer accepted the findings and stopped further investigation for the day.

The original review-copy harness SHA-256 was `aa1b6c487c42097a63c419af69e32d418169f9314477f264831493c5950097e5`. The December 1 instrumented harness SHA-256 was `8e1a5e13e57d4bb71f73d9c45d8fbd0ceb43f998784ab1e624766f8ef1c7da78`.
