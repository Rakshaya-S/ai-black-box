# Experiment A personal preflight · December 3, 2026

**Build result.** Both tested execution contexts stopped before the fixture shell could establish isolation. Genuine capture remains a mandatory open release gate for December 14. The original December 1 model attempt produced zero JSONL records. Its startup sequence remains unknown. [Earlier evidence](../README.md#experiment-a-host-preflight-follow-up--december-1-2026) · [Release criteria](../../docs/research/day-03-validation-report.md)

## Observed no-model checks

The personal-home guard passed. The active CLI reported 0.173.0. The initial check used the unmodified harness at revision `89b764974e174235bb3115600746bf432ffcb96b`. For the next two checks the same harness accepted an explicit 0.173.0 **check-only** selection. The default and live-mode pins remain 0.172.0. Both candidate checks used the original deny-root, minimal-read, fixture-write, network-disabled tool policy and identical canary assertions. [Harness](../../experiments/day02_codex_capture.py)

| Execution context | Check | Observed outcome |
|---|---|---|
| Nested runner | Original `--check` | Exit 1 at the version gate. Installed 0.173.0 differed from the expected 0.172.0. |
| Nested runner | `--check 0.173.0` | Version, bundled selection and profile parsing passed. Sandbox command exited 1. Diagnostics included `socket_owner_or_mode`, `readonly_mount`, `alias_setup` and `no_probe_assertion_reported`. |
| Personal host | `--check 0.173.0` | Same three preliminary checks passed. Sandbox command exited 1. Bubblewrap's attempt to execute the Linux sandbox helper returned ENOENT before the shell ran (`sandbox_helper_exec_enoent`). This reproduces the host symptom previously observed with 0.172.0. |

All three attempts reported zero model launches and verified fixture cleanup. Runtime model and effort are unknown. Fixture reads and writes, denied sibling access, and genuine thread, patch, command and terminal evidence remain unverified. No raw command output or host paths are retained here.

The installed platform package inspected from the nested runner contained the Codex executable and Bubblewrap. No file named `codex-linux-sandbox` was found in its vendor tree. That inventory cannot distinguish a generated helper alias hidden in the child filesystem from an absent target or loader. The observed host error establishes the failure at helper execution. It does not establish which installation change would fix it.

## Delivery decision

**Recommendation.** Close this host investigation until a different supported installation layout is available. Use the approved local design with the CLI and JSONL reader together in an existing personal Linux environment where the runtime helper and its executable target are available under the original policy. Prefer the baseline 0.172.0. No alternative environment has passed preflight. Availability of another personal machine or VM is unknown. [Execution environment assessment](../../docs/research/codex-capture-alternatives.md)

**Developer action.** Identify an already available personal Linux environment with that runtime layout. In its isolated personal Codex shell, from this checkout, run `python3 -IB experiments/day02_codex_capture.py --check` for 0.172.0. The explicit `--check 0.173.0` is available for no-model diagnosis on that version. Return only the filtered status, stage, diagnostics, launch count and cleanup result. A candidate-version pass would still require a live-version compatibility decision. Any real run requires a passing preflight and separate explicit approval.

**Independent product task if blocked.** Implement the human review record on labeled synthetic fixtures. Link the developer's disposition and reason to the explicit base and reviewed revision, relevant runs, and selected verification attempts. Exercise a stale attempt after an amend. Keep the four delivered modules' existing behavior and the genuine-capture gate in the release record. The December 14 target remains at risk. [Approved sequence](../../docs/plan/mvp.md)

The initial harness SHA-256 was `8e1a5e13e57d4bb71f73d9c45d8fbd0ceb43f998784ab1e624766f8ef1c7da78`. The candidate checks used `ae9013c123fdd1f11f4a7e63af70ce5afc5af53e9da82cfe95d68c8044bd2c0c`. These local fingerprints identify the check definitions.
