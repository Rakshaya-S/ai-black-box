# Day 2 · Feasibility evidence

**Manually recorded · Actual execution date: December 1, 2026 · Understand.** Sources are the project conversation, observed tool summaries, the recovery harness, and the developer’s subsequent terminal report. Raw private output was not retained. [Interpretation and public sources](../../docs/research/day-02-feasibility-report.md)

## B · genuine processes, synthetic repository

Executed first via an inline isolated Python harness. It created a disposable working repository with synthetic contents, set synthetic identity locally, disabled global/system Git configuration and terminal prompting, and made two fixture-only commits. The test definition read stdin and returned 0 exactly for the bytes `after\n`. No Codex model or tokens were used for B.

| Evidence | Observed value |
|---|---|
| Passing revision A | `a0afb785dc3c04d08f000ca89a5f6c1f3eefc49b` |
| Failing revision B | `5e7c686aa3699f8eadcc8e3075a7feea473a0e92` |
| Test definition SHA-256 | `09269ec8005c6ce76ec949b4dfc8c127a12ecdce941e427380653316006664dc` |
| Test inputs | `marker.txt` was the only diff path. Git resolved each revision and supplied the committed blob to the test process. |
| Sequence | A before any test → missing. A after test → passed, exit 0. Select B before testing → stale. Test B → failed, exit 1. Select a different definition → missing. A still returned passed. |
| Import and rerun | Reimporting `a-1` left one record. Actually rerunning A as `a-2` produced a second passing attempt. |
| Errors | Missing blob → input error. Absent executable → runner error. Neither had a test exit code. |
| Decision | Synthetic acceptance of A referenced `a-1`. Query on A returned that attempt; query on B returned none. |
| Cleanup and review | The temporary root was verified absent. The immutable IDs document what ran; the disposable objects were not retained. Developer subsequently accepted **PASS within fixture scope**. |

The harness used `git init -q --template= -b fixture`, repository-local `git config`, `git add` and `git commit` inside the fixture, `git rev-parse --verify`, `git cat-file blob`, a separate `python3 -I -c` test process, and `git diff --name-only`. The project repository received no fixture commits.

## A · one genuine launcher attempt

| Field | Recorded value |
|---|---|
| Tool and account scope | `codex-cli 0.172.0`; existing personal Codex home explicitly selected. No account identifier recorded. |
| Requested settings | `gpt-6.2-sol`, low effort. Developer rationale: a simple edit and two shell commands were bounded mechanical work. The bundled model catalog listed this selection. |
| Invocation | `codex -a never exec --ephemeral --skip-git-repo-check --json`, fixture cwd, explicit model, effort and per-invocation permission overrides, prompt on stdin. |
| Synthetic request | Patch the sole line of `marker.txt` from before to after, execute `false`, then `grep -qx after marker.txt`. |
| Observed result | Child exited 1 after approximately 0.1 s. Zero JSONL records, zero observed thread or item IDs, marker unchanged. No reported patch or command exit codes. |
| Diagnostics at the time | Allowlisted categories indicated configuration loading, read-only filesystem and PATH-alias setup. Exact original stderr was discarded. |
| Unknown | Effective model, effective effort, token usage, monetary charge and exact original startup sequence. |
| Cleanup | Temporary fixture and runtime root verified absent. No second live invocation. |

## Replay and recovery · distinct evidence sources

- **Synthetic replay.** A five-event constructed sequence imported twice retained five events and classified as completed. The prefix without the terminal event classified as incomplete. No provider process produced those events.
- **No-model inspection.** The original configuration failed validation. A sandbox command reproduced `FilesystemPermissionToml` deserialization failure. Baseline and corrected inline-table configuration validation exited 0. PATH-alias warnings appeared in successful commands too.
- **Nested environment.** Directory metadata showed a read-only personal home and a fixed, user-owned daemon directory with mode 000 on a read-only mount. A new, user-owned mode-0700 runtime directory did not change the sandbox rejection. No directory permissions were changed.
- **Recovery harness.** Local `--check` stopped at `sandbox_isolation` with exit 1, zero exec launches and verified cleanup. An offline synthetic Python subprocess exercised sanitization, marker checks, command results and replay. These are harness checks. [Harness](../../experiments/day02_codex_capture.py)
- **Developer report.** The manual Ubuntu terminal preflight also failed at `sandbox_isolation`. Detailed host diagnostics, cause and cleanup were not supplied. No successful host run was reported.
- **Human decision.** Stop diagnosing during Understand. Carry live capture forward as a **high-priority unresolved Build task**. Day 3 synthetic validation and documentation were authorized. Production implementation and additional model runs were outside that authorization.
