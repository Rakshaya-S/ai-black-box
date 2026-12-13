# Competition MVP · approved December 13, 2026

**Decision source** — The developer approved explicit interactive Codex session import as the primary capture mechanism on December 13 (Asia/Kolkata). This decision replaces the capture method, live-capture release gate and schedule in the [December 2 plan](mvp.md) and the live requirement in the [December 1 criteria](../research/day-03-validation-report.md). The remaining safeguards and acceptance thresholds continue to apply. Approval changes the scope. Release validation is still pending.

## Why the decision changed

The [original decision](../../evidence/plan/architecture.md) called for launching a controlled `codex exec --json` run. [Experiment A](../../evidence/understand/day-02.md) exited with zero JSONL records. [December 3 preflight](../../evidence/build/capture-preflight.md) failed before the host shell assertions ran. The original startup sequence remains unknown. These failures stand. Automatic live capture and further startup work are deferred until after the competition.

The [December 12 genuine fixture](../../evidence/build/session-import.md) demonstrated a completed turn containing both successful and failed commands. The [December 13 developer report](../../evidence/build/dogfood.md) connects genuine VS Code turns to a change in this project. Explicit import supports the developer's existing workflow and lets them choose what to inspect. It can establish what Codex reported in the selected snapshot. It cannot establish completeness of live execution, command effects, the starting worktree or authorship.

## Capture and evidence flow

1. The developer approves one personal thread, its exact project directory and a lifecycle stage. Keep the isolated personal runtime, installation and recorded version checks, sandbox protections and private stdio. Validate the thread ID, directory and supported CLI or VS Code source before requesting turns. No history discovery, background collection, model launch or global configuration changes.
2. Read a bounded, paginated App Server snapshot. Normalize approved command and file-change fields to ordered statuses, exit codes, change kinds and local aliases. Keep internal lookup digests private. Save one run per turn in owner-only SQLite in one import transaction. Preserve reported source, recorded CLI version and import time separately from the developer-supplied stage and any reported start time. Unknown fields stay unknown.
3. The developer explicitly links relevant runs to full base and target commit IDs. Worktree observations are made at association time. Record only an approved request excerpt, named check attempts against committed inputs and an explicit human disposition for the pair, with links to the selected runs and any cited attempts. Record confirmed model choices separately in the [decision register](../../evidence/plan/model-decisions.md).
4. Generate offline HTML and JSON from one snapshot. Default exports omit request text, patches and review reasons. Sharing sensitive content requires separate approval. The application pack records run evidence. The [competition index](../../evidence/README.md) also needs dated decisions, capability use, settings, outcomes and release artifacts across all eight stages.

## Competition release acceptance

| Area | Required result | Evidence as of December 13 |
|---|---|---|
| Genuine interactive capture | Import a specifically approved genuine thread from the expected project. Preserve reported outcomes, including a failed command within a completed turn. Link selected genuine turns to a reviewed change. Reject unsupported sources, versions and project mismatches. | Genuine fixture and developer-reported project chain cover complementary cases. Recheck the release build with scoped fixtures. |
| Replay and interruption | Identical replay adds zero runs, items or attempts. Compatible updates may extend incomplete turns. Conflicts and malformed or partial reads leave prior evidence intact. Preserve failed, interrupted and incomplete outcomes. A real retry has its own identity. | Developer confirmed deduplication. [Importer tests](../../tests/test_session_import.py) cover additional cases on synthetic inputs. |
| Revision and review | Zero unsupported passes in clean, dirty-start, multi-run, post-test-edit and amend cases. Match the exact revision, check definition and committed input. Retain every attempt and distinguish assertion failure, runner error, unavailable input and interruption. Never transfer approval to a different pair. | The [developer-confirmed approval](../../evidence/build/dogfood.md) covers the dashboard pair only. Recheck the selected release. |
| Test scope | Report committed-file integrity, behavioral tests, Codex-reported commands and pack consistency separately. Run the reviewed regression suite on a clean release revision and record its definition, revision and outcome separately. | Genuine file integrity reported. Built-in behavior testing covers [reviewed synthetic fixtures](../../evidence/build/behavior.md) only. General-purpose behavioral verification is outside this release. |
| Privacy | Zero seeded marker occurrences in recorder-maintained persistent data and default exports across the supported test matrix. Exclude raw prompts, command output, private paths, account identifiers and arbitrary payloads. Escape reviewed text and review all proposed public files and history for disclosure. | Prior checks are fixture-scoped. Public disclosure review is pending. |
| Pack integrity | Identical inputs yield byte-identical exports. Verify the clean pack offline. Reject changed, missing, unexpected or symlinked files. Compare the manifest digest against a separately obtained trusted reference to detect replacement. | The verifier checks inventory and local digests. Independent reference comparison is a separate release step. Origin remains unauthenticated by a local manifest alone. |
| Reader and overhead | An independent reader identifies request, diff, tested revision, result and decision correctly within three minutes. Compare time and accuracy with a comparable PR or journal. Measure median extra recording time of at most one minute across five genuine runs. | Pending. Five imported turns do not establish five timed workflows. |
| Lifecycle and shipment | Each of Understand, Plan, Build, Test, Review, Document, Ship and Automate has a dated artifact, source and outcome. Link a shipped change to a real run, revision, test and human review. Record an actual automation execution and result. | Release, independent evaluation and automation evidence remain pending. |

## Competition priorities

The [developer-supplied rubric](../../evidence/understand/day-01.md) informs the work order. The weights have not been independently verified against the organizer's detailed rules.

1. Make the product's value visible through the Release Evidence Summary. Show where a real change has evidence gaps and test whether an independent reader can identify them (problem and originality, 10%).
2. Automate release verification and make the demo runnable without a private account. Record the exact tested revision, failures and final outcome (working result and engineering craft, 15%).
3. Throughout this work, link the eight stages to real outputs (lifecycle, 30%). Show where Codex capabilities changed an engineering decision (capability fit, 25%) and how task-specific model and effort choices were made (discipline, 20%). Keep early manual records and synthetic demonstrations labeled.

## Execution roadmap

The developer supplied the contest brief, December 28 deadline and 20–30 hour budget. The exact cutoff is unverified. Prioritize a runnable release, a public GitHub repository with reviewed history, source, tests and AGENTS.md, and a curated Codex Evidence Pack. The Model & Reasoning Advisor is deferred.

| December 2026 | Planned work and exit condition |
|---|---|
| 13–14 | Decision and dogfood evidence recorded. The developer approved the [Release Evidence Summary scope](release-evidence-summary.md) on December 13. Arrange an independent reader. |
| 15–17 | Spend 4–5 hours on the selected revision summary and focused tests. Keep model decisions current as work proceeds. |
| 18–19 | Build and exercise repeatable release checks for this repository. Integrate the runnable demo. **Freeze features at the end of December 19.** |
| 20–21 | Test a clean candidate, including revisions, replay, privacy, reproducibility, tamper rejection and browser usability. Run the reader comparison and report actual overhead measurements or remaining gaps. |
| 22–23 | Finish setup instructions, architecture and limitations. Assemble reviewed lifecycle evidence and model decisions. |
| 24–25 | Complete disclosure review before publication. Prepare the public repository and runnable release, verify the final revision, record automation results and rehearse the demo. Retest after any release-critical fix. |
| 26 | Check public links, setup and pack verification from a fresh environment. **Internal submission target.** Retain confirmation. |
| 27–28 | Reserve for submission recovery only. Confirm organizer timing before relying on this buffer. |
