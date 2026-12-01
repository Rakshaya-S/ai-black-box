# Live capture architecture assessment · evidence record

**Actual execution date: December 1, 2026.** Manually assembled from the project conversation at the developer's request. The [research report](../../docs/research/codex-capture-alternatives.md) links the official sources beside the comparison results.

| Field | Evidence and provenance |
|---|---|
| Work performed | Read-only review of project evidence, official documentation and source at Codex tag `rust-v0.172.0`. The assessment launched zero additional model executions and created no fixture requiring cleanup. |
| Developer-confirmed research selection | GPT-6.2-Astra with High reasoning effort. The developer cited the session model-change record. |
| Effective runtime model and effort | Unknown. |
| Prior observation | The host preflight failed before the shell assertions ran. The original live attempt produced zero JSONL records. Both historical outcomes remain recorded in the [Evidence Pack](../README.md). |
| Developer decision | Accepted the assessment and retained `codex exec --json` as the preferred MVP interface. App Server is an interactive candidate. SDKs wrap existing execution interfaces. Hooks and telemetry lack demonstrated coverage of the full gate. |
| Pending validation | Neither the proposed dedicated personal runtime nor remote App Server deployment was tested. Live event capture remains a mandatory Build-stage release gate. |

## Original research prompt

Developer-supplied text, reproduced by explicit request.

```text
Read AGENTS.md, the existing feasibility reports, and the Experiment A follow-up evidence.

Evaluate alternative supported approaches for capturing live Codex events without encountering the current sandbox helper execution blocker.

Compare:

- Codex CLI JSONL event streaming.
- Codex App Server.
- Codex SDK.
- Other officially supported event capture mechanisms, if applicable.

For each approach, assess feasibility, security, privacy, implementation complexity, dependencies, and suitability for AI Black Box.

Use version-compatible official documentation and source code.

Do not repeat the existing sandbox investigation.

Do not weaken security restrictions, access unrelated sessions, change system or account configurations, or launch additional model executions.

Recommend the simplest viable approach and explain the trade-offs.

This is a read-only architecture investigation. Do not modify files, implement features, commit, or push.

Timebox the investigation to 15 minutes.
```
