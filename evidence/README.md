# AI Black Box · Codex Evidence Pack index

**December 26, 2026 · Functionality frozen by developer decision.** Start with the [eight-stage submission draft and Codex metadata inventory](submission.md). Internal target December 27. The developer supplied the form requirements on December 26. The official cutoff time and timezone remain unverified.

M1–M3 accepted per the prior index. [M4](build/gate-demo.md) records setup confirmation. The [December 19 report](build/historical-gate.md) adds a developer-reported M4 PASS with 57 regression tests and four privacy checks. The intermediate walkthrough and original report are unavailable here. M4.1 passed 37 focused and 159 full working-tree tests after correction. Developer review and browser interaction checks remain pending. No M5 or M6 completion record was located.

## Release checklist

- Review the intended public files, Git history, author metadata and excerpts for disclosure. Exclude credentials, employer code, customer data, private sessions, local stores and unreviewed prompts. Confirm individual ownership and new-project eligibility.
- Review M4.1 and include all intended files, including currently untracked code, tests, demo and evidence. Reconcile fingerprints after any further edits. Obtain explicit authorization before committing or publishing.
- Verify the exact committed candidate from trusted tooling and record the test definition, results and developer decision. Preserve prior outcomes. Keep the final receipt outside the tested revision so recording it does not change the candidate.
- Publish the approved history, source, tests and AGENTS.md on public GitHub. No remote is configured in this checkout. Verify anonymous access and the [quick start](../README.md#quick-start) from a fresh clone. Record the URL, full revision and actual results in the final upload. The form permits a runnable release instead of a hosted app.
- Complete the single-file upload below. Optional PR reviews, scheduled tasks, skills and GitHub Actions are outside the freeze. The developer reports no explicit video requirement.

## Single-file submission plan

Use the [submission draft](submission.md) as the source for one searchable text PDF **if PDF is supported by the form**. Confirm allowed extensions first. Target under 1 MB, with a hard form limit of 10 MB. Use the release URL and quick start on page one, then the lifecycle table, approved request/response excerpts with metadata, and a short appendix containing release verification and the human decision. Replace relative links with public GitHub links pinned to the release commit. Check text search, page breaks, public links and actual byte size before uploading. No final upload file has been produced.

For stronger chat evidence, request separate authorization for only the two linked Dec 1 research exchanges and the two Dec 13 dashboard turns associated with `a229ea0` → `36d874f`. Prefer developer-supplied, reviewed excerpts. For each, request the paired prompt and response, timestamp with timezone, reported model and effort, token fields with scope and source, and capability used. Keep selected settings separate. Leave absent values unknown. Do not discover sessions or publish raw histories. Confirm whether the form accepts missing metadata before submission.

## Earlier milestones

The earlier research, architecture decision and failed live experiments retain their original dates and conclusions. The current capture decision supersedes the historical live gate. This index links development evidence. The private application pack is separate and awaits disclosure review.

**Manually assembled review copy.** Understand work units Day 1, Day 2 and Day 3 each have the actual execution date **December 1, 2026** (Asia/Kolkata). Plan approval and initial Build evidence are dated **December 2, 2026**.

| Work unit | Report | Evidence and outcome |
|---|---|---|
| Day 1 · Understand the problem | [Original research and sources](../docs/research/day-01-research-report.md) | [Original prompt and execution record](understand/day-01.md). Developer accepted the recommendation to refine and retain the project. |
| Day 2 · Technical feasibility | [Feasibility report](../docs/research/day-02-feasibility-report.md) | [Experiment and recovery record](understand/day-02.md). Revision-specific verification accepted within a synthetic Git fixture. Live Codex capture blocked. |
| Day 3 · Privacy, integrity and MVP scope | [Validation report and release gates](../docs/research/day-03-validation-report.md) | [Executed check and measured output](understand/day-03.md). Synthetic privacy and integrity checks passed within their documented bounds. Understand findings accepted. |
| Capture architecture follow-up | [Comparison and official sources](../docs/research/codex-capture-alternatives.md) | [Original prompt and decision](understand/capture-alternatives.md). Developer retained `codex exec --json` for the MVP. Both proposed execution environments remain untested. |

**Supporting artifacts:** [Repository agent instructions](../AGENTS.md) and [Day 2 recovery harness](../experiments/day02_codex_capture.py). Reading the evidence requires no execution. The synthetic source embedded in the Day 3 evidence intentionally contains the privacy test markers; the zero-occurrence result applies to that experiment’s three generated pack files.

## Lifecycle coverage through December 15, 2026

| Stage | Current evidence |
|---|---|
| Understand | The developer accepted the findings, including the live capture blocker. Earlier records preserve their status at the time of writing. |
| Plan | [December 2 approval](plan/architecture.md) and [original plan](../docs/plan/mvp.md). [December 13 revision](../docs/plan/competition-mvp.md) adopts explicit interactive import and defers live capture. [December 14 gate scope](../docs/plan/competition-mvp.md#release-gate) approved. |
| Build | [Initial CLI and SQLite foundation](build/foundation.md). [Synthetic JSONL processing](build/jsonl.md). [Explicit Git revision integration](build/revision.md). [Independent committed-input verification](build/verification.md). [December 3 personal preflight](build/capture-preflight.md) reproduced the host helper failure on CLI 0.173.0. [Developer-confirmed review records](build/review.md). [Independent synthetic software testing](build/behavior.md). [Prompt-to-diff integration and CLI walkthrough](build/change.md). [Browser dashboard and synthetic demo](build/dashboard.md). [Portable Evidence Pack](build/pack.md). [Explicit interactive session import](build/session-import.md) passed on a genuine disposable fixture. [December 13 project dogfooding](build/dogfood.md) links two of five imported VS Code turns to the dashboard change. Automatic live-stream capture remains unverified and deferred. [Release Evidence Summary and synthetic demo](build/release-summary.md) implemented. [December 14 usability redesign](build/dashboard-ux.md) implemented on the working tree. [Candidate, checkout and policy foundation](build/gate-foundation.md) added. [Release gate preflight and CLI](build/gate-evaluator.md) implemented. [Milestone 3](build/gate-verification.md) adds policy enrollment, fresh verification and a point-in-time result. |
| Test | [Developer-reported manual checks and nine passing automated tests on synthetic inputs](build/foundation.md). [Developer manual checks and 13 automated tests passed on synthetic JSONL](build/jsonl.md). [Developer manual checks and 17 automated tests passed with revision integration](build/revision.md). [Developer manual checks and 26 passing recorder regression tests for committed file integrity](build/verification.md). [29 tests passed after review integration](build/review.md#observed-build-verification). [34 recorder regression tests passed after behavioral verification integration](build/behavior.md#observed-build-results). [Developer independently confirmed the Module 7 walkthrough and 36 passing regression tests](build/change.md#independent-developer-verification--december-5-2026). [39 recorder regression tests and a browser demo verified](build/dashboard.md#observed-build-verification). [42 tests and portable pack verification](build/pack.md#observed-build-verification). [Developer-confirmed genuine fixture import, Chrome dashboard, pack verification and 52 passing tests](build/session-import.md#independent-developer-verification--december-12-2026). [December 13 independent developer verification](build/session-import.md#independent-developer-verification--december-13-2026) confirmed 15 passing synthetic importer tests and 57 passing regression tests. [Independent developer verification of dashboard turn summaries](build/session-import.md#independent-verification-of-turn-summaries--december-13-2026) confirmed 19 passing focused tests and 61 passing regression tests. [Independent developer verification of CLI and VS Code source compatibility](build/session-import.md#independent-source-compatibility-verification--december-13-2026) confirmed 23 passing importer tests and 65 passing regression tests on synthetic fixtures. [Developer-confirmed 0.177.4 import, deduplication, file integrity, pack consistency and Chrome inspection](build/dogfood.md). General-purpose behavioral verification is outside the MVP. [Release summary verification](build/release-summary.md#observed-verification) passed 12 focused tests and 77 tests in full discovery. [Independent developer verification](build/release-summary.md#independent-developer-verification) confirmed both suites, whitespace validation, 11 changed files, Chrome inspection and pack consistency. [Release verification tests](automate/release-verification.md#test) passed on the working tree. [Independent developer verification](automate/release-verification.md#independent-developer-verification) confirmed 10 focused and 87 full working-tree tests, plus 77 tests on the committed baseline. The developer reported 87/87 at `e1f54d3`. [Dashboard redesign verification](build/dashboard-ux.md#observed-verification) passed 94/94 on the working tree and 97/97 after the overview refinement. The developer independently confirmed 97/97 in 47.665 seconds and a clean whitespace check. The subsequent file-check overview correction passed 27 focused and 99 full tests. [Gate foundation verification](build/gate-foundation.md#observed-verification) passed 17 focused and 116 full tests. Developer independently confirmed 17/17, all eight expected files, matching fingerprint and whitespace validation. [Milestone 2 tests](build/gate-evaluator.md#verification) passed 60/60 focused and 134/134 full. The developer confirmed all 18 evaluator scenarios. [Milestone 3 results](build/gate-verification.md#observed-verification) include a timeout during concurrent runs and subsequent sequential passes of 63/63 focused and 152/152 full tests. |
| Review | [Developer approved the dashboard change](build/dogfood.md) from `a229ea0` to `36d874f`, citing the passing committed-file integrity check. [Focused release summary code review](build/release-summary.md#final-focused-code-review) found no blocking issues and recorded one citation classification limitation. [Focused automation review](automate/release-verification.md#final-focused-review) found no release blockers for trusted local revisions. [Developer feedback and approved UX plan](build/dashboard-ux.md#developer-feedback-and-approval) recorded. Developer accepted the updated synthetic dashboard. Timed developer workflows and public disclosure review remain pending. Independent human evaluation is unavailable. |
| Document | [Setup and runnable demo](../README.md), [decision register](plan/model-decisions.md) and [updated roadmap](../docs/plan/competition-mvp.md#execution-roadmap). Final release instructions and competition pack pending. |
| Ship | [Synthetic release rehearsal](automate/release-verification.md#ship) verified the pack and rejected tampering on `443800d`. Final revision, human release decision and shipment pending. |
| Automate | [December 13 workflow execution](automate/release-verification.md#automate) and [machine-readable baseline result](automate/443800d.json). Exit 0 on `443800d`. The developer reported subsequent exact-revision verification at `e1f54d3`. [Production gate rehearsal](build/gate-verification.md#production-cli-rehearsal) exercised fresh verification on a disposable committed snapshot. Recheck the final committed candidate separately. |

## File fingerprints for the December 26 working snapshot

SHA-256 over the exact file bytes, with paths relative to the repository root. These hashes support later comparisons to a separately kept copy. Editing both the documents and this index can replace the reference. The index excludes itself.

```text
ea7252d3a9a61d6feed3d691c4767771f7a8e82d49bfdf11247ff6993bf4eaa3  evidence/build/gate-demo.md
b3bd00562165a7c04fa9c163b5195c0036656eabf1a189c3cef97334c22be3e5  demo/shipping/prepare.sh
1dbc255d822b4821dfba01d360094fb612ce6a6fedabc1227a4f2728d412555b  aibb/trust.py
f798e7d8e2268619572638e1892e08f3716d561a30be6d75d726cb5b8b86551c  evidence/build/gate-verification.md
5853149d2b50a834eb3f737b390c17d9304c67fda52c5b83e8127adba6fb1dfe  tests/test_gate_fresh.py
69b60782d00ec47ba4aa66e3a5fd97c13b26ea831c07db04b5917be2327e3379  evidence/build/gate-evaluator.md
05ad45adc7746296c5838100e3093366ed452251bf9ee1bdde29cb6b2780cfd1  aibb/check.py
9eef631208d557f1c3119fb3f56a970360915e0471c66e0389b3dca9452bc758  tests/test_gate_check.py
5c933511c8cc924f55e35296fa61ac65c615f4246284adca037b0b7d75afdda8  aibb/cli.py
2ef924efab0ee75948c8e2efac176218a63dbe0a2e5e34301e13a09227ee6976  aibb/release.py
466dd51e854efe87f74b16e2975acb2f5853f0ff90e34aaee7cc86297dfd46be  aibb/review.py
724d6cfc331372112a0e08d506ab8687a026fb7d2859375451ab2a25cccc8a35  aibb/store.py
3d1786c72821b47e3dc0628060ce051a94da775c5c8d30f61f0d23023f11771d  evidence/build/gate-foundation.md
627271a5778bb9e77884f7606bd2bfb5479921fa27ffb7276973cbc19e4bbd0d  aibb/gate.py
c9d3667f863a4cc8cd53b06fb4ce10f48266ee788b6afbc60bf19c7ca538a28d  aibb/policy.py
3403780651919a6eb689281ceffb7ed5939426dac3de855a5f3d0eb27f8ab47d  tests/test_gate_foundation.py
9d3a22f31b08e4e1f84da10d47e869c21e311b4a66edf370d44e8fa60ac45669  evidence/build/dashboard-ux.md
746321f2f3dc6dbc3d913572a82cb79bf408b35fdfbe4aeb35a57b354b117125  aibb/dashboard.py
3dc5e81778ee6cbcf9858f7657eec7b33f248a47275191689a2ac59be3af258e  aibb/dashboard.html
3766d9177e0ec5dc1071f3289fb1e61c09f35a328053f5b30d8707d0fbc1d3bf  scripts/dashboard-demo.sh
8b3568fa810560ad1b5ace4235a460cf6a9cafd4640b79c4252989de851af1fa  tests/test_dashboard.py
55d82ab600cb3ae149ce60d8c58a948a36be991275a490ec8c3dd3e68e11832d  tests/test_release_summary.py
2dd2683d0b60261ce862c8b6ec8384950dd4e8ac2a45c3ac5d623fe5d8deeb90  docs/research/day-01-research-report.md
b4c62f243ac04b48532517ea6ff4e53ed7bb690d1b97f5113b1d0c0d16b6fc64  docs/research/day-02-feasibility-report.md
43c918b5a5186940ec4d078c5ed9944ca992d4c0a7568b1d96d2dc8197a18dea  docs/research/day-03-validation-report.md
a17bfbe3a400c035015989b4bb8d55cf7935a5f4b17f38bc66299a23264ebec1  docs/research/codex-capture-alternatives.md
53c239ebf7c4de47db9711472ecaf6d277b559f3421332f16f051ff249c7211c  evidence/understand/day-01.md
bcdb77ca5e2d89a5d18e949013e1feabcce22bcd5a12fd5812b46ded5c518d4b  evidence/understand/day-02.md
038a439129fb4db6c9e0adecd2e6d887b461db6fdf7f7efd2db711b8defd9c3c  evidence/understand/day-03.md
5d040858e203caaa14ffebd468f37e938fc633815d888a896a01f9c8f19e60ee  evidence/understand/capture-alternatives.md
ae9013c123fdd1f11f4a7e63af70ce5afc5af53e9da82cfe95d68c8044bd2c0c  experiments/day02_codex_capture.py
e95c2430623b9409d61bb83a069f440877dbd27178c734a5c58fe053d5f5e241  AGENTS.md
07e8512495eb5acecd17266d22f3c864168e414733462b18d867d19411ddb8dc  README.md
346ffc3e99512ac52981d817bb257ab8d905043f8015956f1cdb9294bfa0565f  docs/plan/competition-mvp.md
7085e599f1bea6272600fdbcedd23d6202b8c1dc6d2bdfe6885e84499874cd93  docs/plan/release-evidence-summary.md
dbc873e1e1fe6d7e28c79d9f70f3425fd0dabd5088cb8980d557f56610ea1d41  evidence/plan/model-decisions.md
398aa2a3d0d9daacf0b00db51f6bf8ecccb083e7481fe441f701814233cb44f6  evidence/build/dogfood.md
794ad52569602c22ada693082aa8555ebfced690343392b2f7c9350237d710d8  evidence/build/release-summary.md
3ab899220cef18dd3985b82cbc89cd567e437b24a5190fd2e71f738334bfa8bb  scripts/verify_release.py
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
9308a14c508242ac4e4768c48e78658bdf452af04c2503e1a23e6241ea7efd01  aibb/gate_report.py
4414c9a27248993b38978da33c73190b8e5b211b63f7cef7336a12dd9815780f  aibb/pack.py
55c25b7f8f8a02063f5ad82a6276a96afec32b57389a85f9be36c5872750879a  tests/test_gate_report.py
8890fccfd070fc9c24a235259d16daac4068ab52fc918d03f5243636ed29795d  evidence/build/historical-gate.md
a9bde513c2fea9a7dcbdc9bbe6e0336f2711eaf1f755683ed0e9d7b3a1be48db  evidence/submission.md
```

### Superseded index entries

These values were present in the earlier working index. They are retained for historical comparison only. The demo script, CLI, dashboard and README had already diverged before the December 26 documentation update. The agent instructions and decision register were updated during preparation. The original dates of these individual fingerprints are unconfirmed.

| File | Prior SHA-256 |
|---|---|
| `demo/shipping/prepare.sh` | `e7a13acdb663ba3d9e2a02185bf7bec70924e10a59a8c501cc4c23550508b7e0` |
| `aibb/cli.py` | `430b2610b1dd4c228962ad1a909e28875f2c4ee64c4e1329159e92816e213827` |
| `aibb/dashboard.py` | `d750429429d9606adca2706e700c922fb5af44d5a5a2ae18e333dcde7f1031a4` |
| `AGENTS.md` | `8d2fa502bd660295f1b58f85426dcd90b2ce747d8249db2409b8e7518b03ccc6` |
| `README.md` | `7093f9a66f7e6fc49e3060eb8e2c02020789a9678c5cdb508bff26f2e7238471` |
| `evidence/plan/model-decisions.md` | `9dd849e4f62896cff610a762f8d6ada0cbdf16982dfcf12fd45b7e0befe19962` |


## Experiment A host preflight follow-up · December 1, 2026

The developer reported exit 1 at `sandbox_isolation`, empty diagnostics, zero model executions and verified cleanup. A host reproduction using the [instrumented harness](../experiments/day02_codex_capture.py) on base revision `3f0f1a3c9d84bf5c64ea3f2015d05408a6dd4ae0` identified Bubblewrap's failed exec of the Linux sandbox helper under the personal Codex home. It returned ENOENT before the shell assertions ran. The final `--check` returned `sandbox_helper_exec_enoent`, exit 1, zero exec launches and verified fixture cleanup. The harness emits only fixed diagnostic labels for known failures and keeps raw subprocess output and private paths out of the report. The isolation profile remains enforced.

Five synthetic no-model checks passed for marker unreadability, sibling readability, fixture write failure, probe success and suppression of unrecognized output. Host isolation assertions and live event capture remain unverified. The developer accepted the findings and stopped further investigation for the day.

The original review-copy harness SHA-256 was `aa1b6c487c42097a63c419af69e32d418169f9314477f264831493c5950097e5`. The December 1 instrumented harness SHA-256 was `8e1a5e13e57d4bb71f73d9c45d8fbd0ceb43f998784ab1e624766f8ef1c7da78`.
