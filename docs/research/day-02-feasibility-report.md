# Day 2 · Technical feasibility

**Actual execution date: December 1, 2026 · Stage: Understand.** Day 1, Day 2 and Day 3 are planned work units executed on the same date. This report was assembled manually from the investigation and subsequent developer review.

**Decision.** A test result can be tied to immutable Git input. The developer accepted Experiment B within its fixture scope. Experiment A produced no live events. Live opt-in Codex capture remains essential to the MVP and is the first unresolved Build task. The developer closed further startup diagnosis for Understand after reporting that the normal Ubuntu terminal preflight also stopped at `sandbox_isolation`. [Experiment evidence](../../evidence/understand/day-02.md)

## What the evidence sources can establish

| Source | Observation or documented capability | Limit |
|---|---|---|
| Installed CLI 0.172.0 | Local help advertises stdin prompts, `exec --json`, explicit model and configuration overrides, ephemeral execution and experimental App Server stdio. Git 2.51.0 and Python 3.10.12 were available. | No live JSONL was obtained. Tool availability does not establish account entitlement. |
| Tagged exec schema | Thread-start carries a thread ID. Items have IDs and start/update/completion events. Command items can report status and a nullable exit code. Patch items report path, change kind and status. Completed turns define usage fields. | Turn-start has no original prompt or turn ID. Shell writes may lack patch events. Model selection, effective effort and an immutable Git association are absent from the ordinary lifecycle schema. [Tagged event definitions](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/exec/src/exec_events.rs) |
| Launcher | Can label the deliberately submitted request, model, effort, rationale, local run ID and subsequent process outcome. | A shareable request excerpt represents only the disclosed input. A requested setting, reasoning summary or token count cannot confirm effective runtime settings. |
| Git and independent test process | Comparing full object IDs identifies a change. B read committed bytes and observed the test exit for each revision. | A working-tree test may depend on dirty, ignored, generated or external inputs. Git history alone cannot determine human or AI authorship. |
| Developer | An explicit disposition and reason can refer to a reviewed revision and selected runs and attempts. | A thread, a timestamp or a passing test cannot stand in for human acceptance. The decision used in B was synthetic. |

## Correlation and failure handling

Use a recorder-assigned run ID per launch, and keep event order and thread/item aliases within it. The same item can appear several times as its state changes. For import, identify events by run and ordinal, detect conflicting duplicates, and give an actual retry a new run ID. Store process termination and stream completeness separately. A failed command can belong to a successful turn. A missing terminal event leaves capture incomplete.

At review, have the developer explicitly associate relevant runs with a base commit and reviewed commit. A run that ended before a commit can still be referenced. Preserve earlier associations after amend, rebase or squash. A test attempt needs a revision, test-definition identifier, input provenance and observed outcome. Show stale, missing, incomplete, assertion failure and runner/input error separately. Keep prior attempts visible.

## Experiments and recovery

| Work | Result | Interpretation |
|---|---|---|
| B · local synthetic Git repository | **PASS, developer accepted.** Exact pass, stale selection, missing check, exact failure, input and runner errors, idempotent in-memory import and decision association were observed. | Validated one immutable blob and one deterministic check. Whole repository suites and durable concurrent imports remain unverified. |
| A · one authorized personal Codex invocation | **BLOCKED.** Requested `gpt-6.2-sol` and `low`, verified against the bundled catalog. Exit 1, zero JSONL records and unchanged marker. | No observed thread, patch, command execution, terminal turn, usage or effective runtime settings. |
| A · offline replay | **PASS on synthetic input.** Importing five events twice retained five. Removing the terminal event yielded incomplete. | Verifies the replay logic on those events only. |
| Configuration recovery | Original CLI overrides reproduced a filesystem-permission deserialization error. The corrected inline TOML value passed no-model validation. | The versioned override parser splits dotted keys at each period. Quoting a literal period on the key side failed. [Override implementation](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/config/src/overrides.rs) |
| Local sandbox preflight | **BLOCKED.** The shared daemon socket directory appeared owned by the current user but mode 000 on a read-only mount. The nested sandbox rejected a trivial command. A private mode-0700 runtime directory did not resolve it. | The versioned socket check uses a fixed per-user location and requires mode 0700. The read-only PATH-alias warning also appeared on successful help/version/config checks. [Socket directory implementation](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/uds/src/daemon_directory.rs) |
| Normal Ubuntu terminal preflight | **BLOCKED, developer-reported** at `sandbox_isolation`. | The host diagnostic, failing subcheck and cause are unknown. The nested finding cannot be assigned to the host from the stage label. |

## Privacy and interactive support

A future capture must keep the established personal account boundary, accept only an explicitly launched project run, filter fields before persistence and keep arbitrary prompts, outputs, paths and identifiers out of the default export. For interactive work, a developer-approved manual excerpt is the available fallback and must be labeled. A dedicated consenting App Server client is a future investigation. History discovery and attachment to unrelated threads are outside scope. [Non-interactive execution](https://developers.openai.com/codex/noninteractive) · [App Server](https://developers.openai.com/codex/app-server)

**Build gate.** Before claiming live traceability, obtain an authorized, isolated real run with a terminal event, observable patch and command outcomes, independent fixture verification, filtered evidence and explicit gaps. Link a genuine reviewed change and actual human disposition later. The [recovery harness](../../experiments/day02_codex_capture.py) is an experiment, with no passing live result. No stack decision follows from the probe language.
