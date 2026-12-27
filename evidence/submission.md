# AI Black Box · Codex Evidence Pack

**December 26, 2026 · Submission draft · Individual project**
[Run the synthetic demonstration](../README.md#quick-start) · [Supporting records](README.md) · [Model decisions](plan/model-decisions.md)

A solo developer needs to know which change passed which test and who accepted it. AI Black Box links selected Codex turns, Git revisions, verification attempts and human review. The project used its own recorder to document a dashboard change. The final public release is pending.

## Eight stages and the role of Codex

Dates below are in December 2026. The linked records identify who observed each result. The developer chose the scope and made review decisions.

| Stage | Codex capability and result | Supporting evidence |
|---|---|---|
| Understand | Dec 1 · Web research and competitor comparison narrowed the question to a single release. A live capture attempt failed with zero JSONL records. | [Research](understand/day-01.md) · [Failed experiment](understand/day-02.md) |
| Plan | Dec 2–14 · Architecture analysis compared capture methods. The developer approved explicit session import on Dec 13 and a release gate on Dec 14. | [Initial approval](plan/architecture.md) · [Revised plan](../docs/plan/competition-mvp.md) |
| Build | Dec 12–15 · Codex implemented scoped import and a CLI gate with trusted enrollment and fresh verification. | [Importer](build/session-import.md) · [Gate](build/gate-verification.md) |
| Test | Dec 19 · Codex expanded historical-report tests, encountered 22 errors, corrected the finding-code projection and recorded 37/37 focused and 159/159 full working-tree passes. | [Commands, input fingerprint and limits](build/historical-gate.md) |
| Review | Dec 13–14 · Codex compared the dashboard against its baseline. Separately, the developer approved the earlier dashboard change citing a committed-file check. | [UX review](build/dashboard-ux.md) · [Human decision](build/dogfood.md) |
| Document | Dec 26 · Codex prepared setup instructions, a guided synthetic example, this lifecycle summary and a metadata inventory. Fresh-clone validation is pending. | [README](../README.md) · [Agent handoff](../AGENTS.md) |
| Ship | Dec 13–15 · Codex rehearsed offline packaging and tamper rejection on a baseline and the production gate on a synthetic candidate. Publication and the final release decision remain pending. | [Rehearsal](automate/release-verification.md#ship) · [Synthetic gate](build/gate-verification.md#production-cli-rehearsal) |
| Automate | Dec 13 · Codex implemented and ran a local verification driver. Revision `443800d` passed 77 tests including four required privacy checks. Pack checks and cleanup passed. | [Workflow](automate/release-verification.md) · [Machine result](automate/443800d.json) |

## Project chats and responses

These two exchanges were preserved manually. The descriptions below summarize the linked material. Neither establishes continuous capture.

| Date | Developer request | Codex response and consequence |
|---|---|---|
| Dec 1 | [Assess the problem, competition and originality before coding](understand/day-01.md#original-research-prompt) | [Research report](../docs/research/day-01-research-report.md) recommended refining the idea around the request, diff, tests and acceptance for one release. The developer accepted the narrower direction. |
| Dec 1 | [Compare supported capture alternatives after a sandbox failure](understand/capture-alternatives.md#original-research-prompt) | [Technical comparison](../docs/research/codex-capture-alternatives.md) found no evidence that changing transport would fix startup. The initial launcher choice was superseded by the Dec 13 import decision. |

**Real project use, Dec 13.** The [developer report](build/dogfood.md) records five imported VS Code turns using Codex 0.177.4. Two were linked to `a229ea0` → `36d874f`. The cited file integrity check passed. The developer approved that pair. The private request and responses are outside this record. Later build reports document work and results without supplying complete chat transcripts.

## Time, models, reasoning effort and usage

| Field | Available evidence | Limits |
|---|---|---|
| Time | Work dates in the records. All three initial research units ran Dec 1, Asia/Kolkata. The [automation result](automate/443800d.json) records a Dec 13 start at 15:19:19.328370 UTC. | That timestamp belongs to verification. Exact chat times and durations for the two research exchanges are unknown. Commit dates and test durations cannot supply them. |
| Developer selections | GPT-6.2-Astra / High for both research exchanges. The developer cited research complexity for the first. GPT-6.3-Astra / High for release automation due to execution isolation and evidence integrity risks. GPT-6.3 Astra / Medium for Dec 19 historical reporting, rationale unrecorded. | See the [register](plan/model-decisions.md) for task-specific confirmations. Selections for the five imported turns and this preparation turn are unknown. |
| Requested settings | [Experiment A](understand/day-02.md) requested `gpt-6.2-sol` / low for a bounded edit and two commands. | The attempt failed. A launcher setting cannot establish inference. |
| Observed runtime | The records identify CLI versions and some execution outcomes. | Effective model and reasoning effort are unknown for the cited exchanges. No independent runtime confirmation was found. |
| Token usage | No attributable real project-turn token counts were found in the reviewed records. | Unknown. The [privacy experiment](understand/day-03.md) uses fabricated usage fields. No totals or costs are inferred. |

The dashboard demo uses synthetic data. The developer's project use is self-reported. Independent external human evaluation and a five-workflow timing result are unavailable. The December 19 tests describe the recorded working tree based on `0fa3b0f`. They do not verify a subsequent release.
