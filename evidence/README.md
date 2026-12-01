# AI Black Box · Codex Evidence Pack index

**Understand-stage review copy · manually assembled.** Day 1, Day 2 and Day 3 each have the actual execution date **December 1, 2026** (Asia/Kolkata). The numbers indicate planned work units. The automated recorder does not yet exist.

| Work unit | Report | Evidence and outcome |
|---|---|---|
| Day 1 · Understand the problem | [Original research and sources](../docs/research/day-01-research-report.md) | [Original prompt and execution record](understand/day-01.md). Developer accepted the recommendation to refine and retain the project. |
| Day 2 · Technical feasibility | [Feasibility report](../docs/research/day-02-feasibility-report.md) | [Experiment and recovery record](understand/day-02.md). Revision-specific verification accepted within a synthetic Git fixture. Live Codex capture blocked. |
| Day 3 · Privacy, integrity and MVP scope | [Validation report and release gates](../docs/research/day-03-validation-report.md) | [Executed check and measured output](understand/day-03.md). Synthetic privacy and integrity checks passed within their documented bounds. Understand findings accepted. |

**Supporting artifacts:** [Repository agent instructions](../AGENTS.md) and [Day 2 recovery harness](../experiments/day02_codex_capture.py). Reading the evidence requires no execution. The synthetic source embedded in the Day 3 evidence intentionally contains the privacy test markers; the zero-occurrence result applies to that experiment’s three generated pack files.

## Lifecycle coverage

| Stage | Current evidence |
|---|---|
| Understand | The developer accepted the findings, including the live capture blocker. Earlier records preserve their status at the time of writing. |
| Plan | Pending approval to transition. |
| Build | Pending. Highest priority is a genuine, safely isolated live JSONL capture. |
| Test | Future application tests. The Understand feasibility probes establish fixture results only. |
| Review | Future product review. Existing human research decisions are recorded in the Understand entries. |
| Document | Future product/user documentation. Research reports and repository guidance are available now. |
| Ship | Pending release artifact and revision. |
| Automate | Pending an actual automation execution and its result. |

## File fingerprints for this review copy

SHA-256 over the exact file bytes, with paths relative to the repository root. These hashes support later comparisons to a separately kept copy. Editing both the documents and this index can replace the reference. The index excludes itself.

```text
2dd2683d0b60261ce862c8b6ec8384950dd4e8ac2a45c3ac5d623fe5d8deeb90  docs/research/day-01-research-report.md
b4c62f243ac04b48532517ea6ff4e53ed7bb690d1b97f5113b1d0c0d16b6fc64  docs/research/day-02-feasibility-report.md
43c918b5a5186940ec4d078c5ed9944ca992d4c0a7568b1d96d2dc8197a18dea  docs/research/day-03-validation-report.md
53c239ebf7c4de47db9711472ecaf6d277b559f3421332f16f051ff249c7211c  evidence/understand/day-01.md
bcdb77ca5e2d89a5d18e949013e1feabcce22bcd5a12fd5812b46ded5c518d4b  evidence/understand/day-02.md
038a439129fb4db6c9e0adecd2e6d887b461db6fdf7f7efd2db711b8defd9c3c  evidence/understand/day-03.md
aa1b6c487c42097a63c419af69e32d418169f9314477f264831493c5950097e5  experiments/day02_codex_capture.py
d3f0d3b013d1e7e3e4417a0502f2148c37596b41416ff6bff7449e4ed2f281fb  AGENTS.md
```
