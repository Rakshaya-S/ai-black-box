# Competition MVP · revised December 14, 2026

**Decision source** — The developer approved explicit interactive Codex session import as the primary capture mechanism on December 13 (Asia/Kolkata). This decision replaces the capture method, live-capture release gate and schedule in the [December 2 plan](mvp.md) and the live requirement in the [December 1 criteria](../research/day-03-validation-report.md). The December 14 release gate decision below revises the schedule and reader evaluation method. Existing privacy and evidence safeguards still apply. Approval changes the scope. Release validation is still pending.

## Why the decision changed

The [original decision](../../evidence/plan/architecture.md) called for launching a controlled `codex exec --json` run. [Experiment A](../../evidence/understand/day-02.md) exited with zero JSONL records. [December 3 preflight](../../evidence/build/capture-preflight.md) failed before the host shell assertions ran. The original startup sequence remains unknown. These failures stand. Automatic live capture and further startup work are deferred until after the competition.

The [December 12 genuine fixture](../../evidence/build/session-import.md) demonstrated a completed turn containing both successful and failed commands. The [December 13 developer report](../../evidence/build/dogfood.md) connects genuine VS Code turns to a change in this project. Explicit import supports the developer's existing workflow and lets them choose what to inspect. It can establish what Codex reported in the selected snapshot. It cannot establish completeness of live execution, command effects, the starting worktree or authorship.

## Capture and evidence flow

1. The developer approves one personal thread, its exact project directory and a lifecycle stage. Keep the isolated personal runtime, installation and recorded version checks, sandbox protections and private stdio. Validate the thread ID, directory and supported CLI or VS Code source before requesting turns. No history discovery, background collection, model launch or global configuration changes.
2. Read a bounded, paginated App Server snapshot. Normalize approved command and file-change fields to ordered statuses, exit codes, change kinds and local aliases. Keep internal lookup digests private. Save one run per turn in owner-only SQLite in one import transaction. Preserve reported source, recorded CLI version and import time separately from the developer-supplied stage and any reported start time. Unknown fields stay unknown.
3. The developer explicitly links relevant runs to full base and target commit IDs. Worktree observations are made at association time. Record only an approved request excerpt, named check attempts against committed inputs and an explicit human disposition for the pair, with links to the selected runs and any cited attempts. Record confirmed model choices separately in the [decision register](../../evidence/plan/model-decisions.md).
4. Generate offline HTML and JSON from one snapshot. Default exports omit request text, patches and review reasons. Sharing sensitive content requires separate approval. The application pack records run evidence. The [competition index](../../evidence/README.md) also needs dated decisions, capability use, settings, outcomes and release artifacts across all eight stages.

## Release gate

**Developer decision · December 14, 2026.** Evolve AI Black Box into an evidence-driven release gate for Codex-assisted development. Keep the recorder, selected-thread import, dashboard, offline evidence packs and standalone verification usable independently. The developer accepted the [foundation milestone](../../evidence/build/gate-foundation.md) and authorized [Milestone 2 preflight and CLI](../../evidence/build/gate-evaluator.md). Milestone 3 requires separate authorization.

1. **Foundation.** Resolve the explicit full base and target commit IDs, allowing literal `HEAD` as a target selection. Require distinct commits and a target matching the checkout. Inspect staged, unstaged and non-ignored untracked paths separately. Detect unsupported Git states. Validate and fingerprint an explicit versioned JSON policy. These components return observations without making a release decision.
2. **Milestone 2 evaluation.** Use `python3 -m aibb check` with stable reason codes, next actions and deterministic exit codes. Read existing evidence without creating or migrating storage. Require the latest applicable human approval for the selected pair and explicit run links. Fail closed on missing requirements or unavailable inputs. Do not carry approval across amendments or reinterpret a dirty checkout as a failed historical test.
3. **Planned verification.** Execute the existing fixed trusted repository verifier afresh for the full candidate ID. Check the invoking driver and worker against committed inputs. Never reuse cached passes or substitute a synthetic check, a file match, pack verification or approval for real repository regression evidence. After verification, recheck the candidate, checkout, effective policy and relevant evidence for changes. A passing result covers only configured requirements at evaluation time.
4. **Planned demonstration.** Show a satisfied candidate, a dirty checkout, then a different or amended commit that cannot inherit approval. Preserve earlier results. Use disposable synthetic fixtures for the public demo. Label recorded developer decisions and genuine workflow evidence separately.

**Policy approval boundary for Milestone 3.** A developer must review the canonical requirements and independently pin their SHA-256 for the intended repository in a trusted owner-only location outside the candidate checkout. The developer controls enrollment and any replacement. Never auto-enroll the supplied policy or accept a digest supplied by the same check invocation as proof. Bind the approved identity to the canonical repository root and selected private evidence store. Require a match before verification and re-read the trusted reference and policy after it. Missing, unsafe, changed or mismatched inputs prevent PASS. Milestone 2 reports policy identity as unconfirmed and cannot grant approval.

Keep the policy data-only. No arbitrary commands, automatic approvals, staging, commits or pushes. Avoid database migrations and pack schema changes. Preserve all 116 scenarios from the accepted foundation, including the original 99.

## Competition release acceptance

| Area | Required result | Evidence and remaining checks |
|---|---|---|
| Genuine interactive capture | Import a specifically approved genuine thread from the expected project. Preserve reported outcomes, including a failed command within a completed turn. Link selected genuine turns to a reviewed change. Reject unsupported sources, versions and project mismatches. | Genuine fixture and developer-reported project chain cover complementary cases. Recheck the release build with scoped fixtures. |
| Replay and interruption | Identical replay adds zero runs, items or attempts. Compatible updates may extend incomplete turns. Conflicts and malformed or partial reads leave prior evidence intact. Preserve failed, interrupted and incomplete outcomes. A real retry has its own identity. | Developer confirmed deduplication. [Importer tests](../../tests/test_session_import.py) cover additional cases on synthetic inputs. |
| Revision and review | Zero unsupported passes in clean, dirty-start, multi-run, post-test-edit and amend cases. Match the exact revision, check definition and committed input. Retain every attempt and distinguish assertion failure, runner error, unavailable input and interruption. Never transfer approval to a different pair. | The [developer-confirmed approval](../../evidence/build/dogfood.md) covers the dashboard pair only. Recheck the selected release. |
| Test scope | Report committed-file integrity, behavioral tests, Codex-reported commands and pack consistency separately. Run the reviewed regression suite on a clean release revision and record its definition, revision and outcome separately. | Genuine file integrity reported. Built-in behavior testing covers [reviewed synthetic fixtures](../../evidence/build/behavior.md) only. General-purpose behavioral verification is outside this release. |
| Privacy | Zero seeded marker occurrences in recorder-maintained persistent data and default exports across the supported test matrix. Exclude raw prompts, command output, private paths, account identifiers and arbitrary payloads. Escape reviewed text and review all proposed public files and history for disclosure. | Prior checks are fixture-scoped. Public disclosure review is pending. |
| Pack integrity | Identical inputs yield byte-identical exports. Verify the clean pack offline. Reject changed, missing, unexpected or symlinked files. Compare the manifest digest against a separately obtained trusted reference to detect replacement. | The verifier checks inventory and local digests. Independent reference comparison is a separate release step. Origin remains unauthenticated by a local manifest alone. |
| Release gate | Separately report working-tree readiness and exact committed evidence. Block unmet requirements and return an incomplete or interrupted outcome when evaluation cannot finish. | Preflight evaluates checkout, exact linked approval and policy-required imports. Fresh verification is pending. Clean preflight returns incomplete. |
| Reader and overhead | Record developer self-evaluation of the request, change, tested revision, result, decision and next step. Time workflows and report accuracy, errors and actual samples. Keep the one-minute median recording overhead target across five genuine workflows. | [Developer accepted the refined synthetic dashboard](../../evidence/build/dashboard-ux.md#final-focused-review--december-14-2026). Timed measurements pending. External human evaluation is currently infeasible. Self-evaluation cannot satisfy the earlier independent-reader criterion. |
| Lifecycle and shipment | Each of Understand, Plan, Build, Test, Review, Document, Ship and Automate has a dated artifact, source and outcome. Link a shipped change to a real run, revision, test and human review. Record an actual automation execution and result. | Final candidate verification, disclosure review and shipment remain pending. |

## Competition priorities

The [developer-supplied rubric](../../evidence/understand/day-01.md) informs the work order. The weights have not been independently verified against the organizer's detailed rules.

- **P0** — Deliver the gate, fresh repository regression verification, exact human approval enforcement, tests, runnable demo, disclosure review and final release.
- **P1** — Demonstrate a real invocation of a reusable Codex release-review skill and test opt-in repository-local pre-push integration. Compare reasoning efforts on the same task with equivalent inputs and a fixed scoring method. Record actual timings, outcomes, failures and unknown settings without generalizing beyond the measurements.
- **P2** — Limit a separately approved Codex Stop hook feasibility experiment to two hours. Only attempt assisted import if supported by the experiment and time remains. Preserve manual selection and consent. Fully automatic capture and the Advisor remain deferred.

## Execution roadmap

The developer estimates 30–35 hours may remain including preparation. The revised December 22 freeze supersedes December 19. The internal target remains December 26. The developer-supplied December 28 contest deadline and exact cutoff need confirmation. Later stages require separate authorization.

| December 2026 | Planned work and exit condition |
|---|---|
| 14 | Foundation accepted. Implement read-only evaluation and CLI with mandatory verification pending. |
| 15–17 | After authorization, integrate approved policy identity, fresh verification and final consistency checks. |
| 18–19 | Verify human review applicability, consistency checks and failure handling. Exercise the runnable demo and preserve regression coverage. |
| 20–21 | Prioritize P1 if P0 is stable. Record timed developer workflows. Only run P2 within its time limit and authorized scope. |
| 22 | Resolve release-critical findings and freeze features. |
| 23 | Finish setup instructions, limitations, timing results, model decisions and lifecycle evidence. |
| 24–25 | Review disclosure before publication, prepare the release, verify the final committed candidate, rehearse the demo and retest any release-critical fix. |
| 26 | Check public links, setup and pack verification from a fresh environment. **Internal submission target.** Retain confirmation. |
| 27–28 | Reserve for submission recovery only, subject to confirmed organizer timing. |
