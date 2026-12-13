# Model and reasoning-effort decision register

**Started December 13, 2026 · Manually compiled from developer confirmations and the linked project records.** Dates are the actual work dates in Asia/Kolkata. “Selected” records a developer confirmation. “Requested” records an invocation setting. A runtime value requires a direct runtime report for that task. No historical runtime model or effort is established by the entries below.

| Date and stage | Task and source | Selected or requested model and effort | Recorded rationale | Runtime model / effort | Outcome |
|---|---|---|---|---|---|
| Dec 1 · Understand | [Product research](../understand/day-01.md) | Developer confirmed after the session · GPT-6.2-Astra / High | Complex research, competitor analysis, feasibility and critical evaluation | Unknown / unknown | Developer accepted a narrower project scope. |
| Dec 1 · Understand | [Experiment A](../understand/day-02.md) | Requested by the launcher · `gpt-6.2-sol` / low | Bounded edit and two shell commands | Unknown / unknown | Exit 1, zero JSONL records. No inference outcome established. |
| Dec 1 · Understand | [Capture architecture assessment](../understand/capture-alternatives.md) | Developer confirmed · GPT-6.2-Astra / High | Selection rationale unrecorded | Unknown / unknown | Developer retained the launcher at that time. |
| Dec 2 · Plan | [MVP architecture assessment](architecture.md) | Developer confirmed for this assessment only · GPT-6.2-Astra / High | Selection rationale unrecorded | Unknown / unknown | Developer approved the original plan. |
| Dec 13 · Plan | [Competition strategy and architecture reassessment](../../docs/plan/competition-mvp.md) | Developer confirmed for this reassessment only · GPT-6.3-Astra / High | Selection rationale unrecorded | Unknown / unknown | Developer adopted explicit interactive import and deferred automatic live capture and the Advisor. |
| Dec 13 · Build and Test | [Release Evidence Summary](../build/release-summary.md) · Codex implementation and regression testing | Developer confirmed during implementation · GPT-6.3-Astra / High | Incorrect classifications could mislead release decisions. The developer selected High to reason through revision scope, check applicability, stale and unrelated evidence, review boundaries, privacy and compatibility. | Unknown / unknown | Implemented on the working tree. All 12 focused tests and 77 regression tests passed. |
| Dec 13 · Test, Ship and Automate | [Release Verification Automation](../automate/release-verification.md) · Codex implementation, synthetic failure tests and baseline execution | Developer selected GPT-6.3-Astra / High for this milestone | Exact revision verification, execution isolation, failure handling and evidence integrity require careful reasoning. | Unknown / unknown | 10 focused and 87 full tests passed on the working tree. The separate committed baseline passed all 77 tests and synthetic pack checks. Final candidate pending. |

[Experiment B](../understand/day-02.md) used deterministic Git and Python checks on a synthetic repository. No Codex model was used for that check. The [December 3 preflight](../build/capture-preflight.md) reported zero model launches. Neither establishes settings for any surrounding conversation.

The [December 13 dogfood report](../build/dogfood.md) identifies the Codex version and session source. Model and effort for those turns and for other undocumented work remain unknown. Do not copy a prior selection forward.

## Keeping this register current

For each material decision, add one row with date, stage, task, capability used, source, selected or requested settings, rationale, observed runtime values and outcome. Record the choice before work when possible. Mark retrospective confirmations, changes, failures and unknowns explicitly. Link the dated evidence and keep private prompts, identifiers, paths and raw outputs out of this register. Recommendations, if any, belong in a separate labeled note.
