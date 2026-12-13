# Interactive session import · December 12, 2026

**PASS for the approved genuine fixture session.** The developer selected a personal Codex thread from a disposable AI Black Box fixture. The production CLI read the thread over private App Server stdio on the approved personal host. It verified the returned ID, project directory, interactive CLI source and recorded version 0.174.0 before collecting turns.

| Source | Observation |
|---|---|
| Codex-reported snapshot, imported by the CLI | One completed turn, one completed file-change item with an update, and two command items in order. The first command completed with exit 0. The second failed with exit 1. |
| Developer-confirmed independent observation | The developer separately checked the final marker bytes during the feasibility probe. |
| Recorder validation | The first import added one run. The second returned the same local ID and an unchanged result. Zero independent test attempts were created. |
| Rendered and exported evidence | The standalone dashboard, pack dashboard and evidence JSON retained imported provenance and tool outcomes. The pack passed manifest consistency verification. A scan of the disposable recorder database and generated files found zero occurrences of the selected session ID, fixture path, marker filename or checked command-text markers. |

**Regression definition and result.** The assistant ran `python3 -B -m unittest discover -q` on the uncommitted working tree based on `ed5b31028af86573b512cf3911c5601f55924a35`. All 52 tests passed, including 42 prior cases and 10 importer cases. Two existing migration assertions now expect schema version 6. Pagination, multi-turn boundaries, interrupted or incomplete turns, concurrent re-import, privacy and conflicts were exercised with labeled protocol fixtures. The genuine thread exercised a single turn and a single page.

The following fingerprint identifies the tested application, tests, fixtures and demo runner. It can be recomputed in the working tree. No separately held reference was supplied.

```sh
git ls-files --cached --others --exclude-standard -- aibb tests scripts/dashboard-demo.sh | LC_ALL=C sort | xargs sha256sum | sha256sum
# ac9faed863396c3d914790e40a6c7f62d37a813a03f6ea00f36cd1d3133da175
```

The validation used temporary recorder state and exports, removed on completion. Real-project dogfooding is pending. Automatic live-stream capture remains unverified.

## Independent developer verification · December 12, 2026

The developer independently verified the genuine fixture contents. The first import returned `added`. The second returned `unchanged` with the same local run ID.

In Chrome, the developer confirmed that the dashboard showed imported interactive provenance, a completed file change, and command exit codes 0 and 1. It also correctly showed the missing revision association, independent verification attempts, and human reviews. The developer's fixture check and regression run were separate from those recorder records.

The developer verified the Evidence Pack against its manifest and reported all 52 regression tests passing in 23.828 seconds.

[Independent verification commands](../../README.md#import-a-personal-interactive-codex-session)

## Phase 1 compatibility · December 13, 2026

**Schema review and synthetic regression checks passed.** Genuine runtime verification
of 0.177.4 and cross-version reads remains pending. The December 12 fixture directory
was absent and was not recreated. No Codex process or real session was used for these tests.

The tagged [0.174.0 response schema](https://raw.githubusercontent.com/openai/codex/rust-v0.174.0/codex-rs/app-server-protocol/schema/json/v2/ThreadTurnsListResponse.json)
and [0.177.4 response schema](https://raw.githubusercontent.com/openai/codex/rust-v0.177.4/codex-rs/app-server-protocol/schema/json/v2/ThreadTurnsListResponse.json)
both specify `move_path` on updates. The importer checks the destination against the
approved project and stores only its alias. It accepts the earlier replay spelling
`movePath` and rejects conflicting destinations. Older completed snapshots that
omitted a move destination may conflict on re-import. Existing evidence stays intact.

The assistant ran these checks on the uncommitted tree based on
`5e3d435273819e91426c3e4f0446b5db6db67ce2`.

| Check | Observed result |
|---|---|
| `python3 -B -m unittest -q tests.test_session_import` | 15 passed. An initial fixture incorrectly used the project root as an outside path. The corrected test uses a sibling directory. |
| `python3 -B -m unittest discover -q` | 57 passed in 26.880 seconds. |

Temporary synthetic npm manifests and a Python stdio peer exercised both installed
versions with both recorded versions. Re-import preserved the run ID and the
recorded version. Unsupported installations were rejected before launch and
unsupported thread versions before turn access. Test fixtures used automatic
temporary directory cleanup.

The application and test fingerprint using the December 12 command above was
`9fbee5190186fd103090980c586ad79b6d01875c3288ea955ac101932d36d240`.
No separately held reference was supplied.

### Independent developer verification · December 13, 2026

The developer independently ran the Phase 1 checks on the working tree based on
`5e3d435273819e91426c3e4f0446b5db6db67ce2` and reported the following results.

| Check | Developer-reported result |
|---|---|
| Importer suite (`tests.test_session_import`) | All 15 tests passed in 0.775 seconds. |
| Full regression suite (unittest discovery) | All 57 tests passed in 23.925 seconds. |
| `git diff --check` | Passed. |
| Working tree | Only the five expected files were modified. |

The importer checks used synthetic protocol inputs. Genuine Codex CLI 0.177.4
runtime verification remains pending for the real-project dogfood session.

## Dashboard turn summaries · December 13, 2026

The standalone and portable dashboards summarize each imported turn under
**Codex-reported activity**. A failed command status or nonzero exit counts as
failure. Otherwise, in-progress and declined commands count as incomplete.
Success requires a completed command with exit 0. Remaining outcomes are unknown.
The turn status has no effect on these counts.

Completed file changes count each turn-local file alias once per operation.
An update with a destination counts as a move. Other item statuses and missing
details are shown separately. These counts describe reported activity. Independent
verification still requires its own recorded attempts.

The assistant tested the uncommitted tree based on
`a229ea05b9ccb4e24bf9645c7cfb0a505a7f3a94`. The application and test fingerprint
using the December 12 command above was
`428d76b74cd923cc5c1d1ab226f98b37f82adea254a647a4d3f4ec2e2a62c9bb`.

| Check | Observed result |
|---|---|
| `python3 -B -m unittest -q tests.test_session_import` | 19 passed in 1.181 seconds, including both dashboard exports, pack verification and privacy checks. |
| `python3 -B -m unittest discover -q` | 61 passed in 27.248 seconds. |

The assistant parsed a synthetic dashboard preview and observed **2 commands ·
1 succeeded · 1 failed · 1 file updated** for a completed turn with two updates
to the same alias. Temporary recorder state was removed. An owner-only synthetic
HTML preview was retained outside the repository for local inspection. Browser
review and import of the genuine development session remain pending.

### Independent verification of turn summaries · December 13, 2026

The developer independently verified the dashboard changes on the working tree
based on `a229ea05b9ccb4e24bf9645c7cfb0a505a7f3a94` and reported these results.

| Check | Developer-reported result |
|---|---|
| Focused suite (`tests.test_session_import`) | All 19 tests passed in 0.826 seconds. |
| Full regression suite (unittest discovery) | All 61 tests passed in 24.044 seconds. |
| `git diff --check` | Passed. |
| Working tree | Exactly the four expected files were modified. |

During final review, the assistant recomputed the application and test fingerprint.
It matched the value recorded above. The four files were `aibb/dashboard.py`,
`tests/test_session_import.py`, `evidence/build/session-import.md` and
`evidence/README.md`. Genuine Codex CLI 0.177.4 runtime verification and visual
browser review of the turn summaries remain pending.

## Interactive source compatibility · December 13, 2026

**Genuine import blocked before turn retrieval.** The developer reported that
the CLI-only check rejected the selected dogfood thread. In an earlier approved
metadata-only lookup, the assistant matched the selected thread and project
and observed source `vscode` and recorded version `0.177.4`. The
[tagged protocol](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/app-server-protocol/src/protocol/v2/thread_data.rs#L30-L55)
distinguishes CLI and VS Code origins. The developer approved those two sources.

The importer now requires exactly `cli` or `vscode` before requesting turns.
SQLite version 7 records the source once per session. Each imported turn exposes
`session_source` in `show` and portable JSON, and both dashboards display it.
Version 6 required CLI but omitted the field. Migration leaves it unknown until
a matching CLI replay succeeds. A source conflict rolls back the transaction.

The assistant ran the following checks on the uncommitted tree based on
`36d874f98cd4564c07447af5be0dab761e6080da`. The application and test SHA-256
using the December 12 command above was
`6b5e4c3a985e04df443d413e989a4ac9f484890c5cd8d8999feb87594115ebae`.

| Check | Observed result |
|---|---|
| `python3 -B -m unittest -q tests.test_session_import` | 23 passed in 1.347 seconds. |
| `python3 -B -m unittest discover -q` | 65 passed in 30.293 seconds. |

The assistant also used the baseline commit's store and importer in a temporary
directory to create a version 6 database with two synthetic turns. After upgrade,
all original run fields matched, both sources were initially unknown, and SQLite
integrity, foreign keys and pack verification passed. CLI replay preserved both
run IDs and returned `unchanged` for each. Fixture removal was confirmed.

Synthetic protocol tests covered both sources through a disposable stdio peer,
repeat imports, export and pack verification, early rejection of invalid sources,
source conflicts and version 6 migration. Temporary fixtures used automatic
cleanup. No genuine session was accessed during implementation.

### Independent source compatibility verification · December 13, 2026

The developer independently verified the working tree based on
`36d874f98cd4564c07447af5be0dab761e6080da` and reported the following results.

| Check | Developer-reported result |
|---|---|
| Focused importer suite (`tests.test_session_import`) | All 23 tests passed in 1.193 seconds. |
| Full regression suite (unittest discovery) | All 65 tests passed in 25.873 seconds. |
| `git diff --check` | Passed. |
| Working tree | Exactly the nine expected files were modified. |

The assistant recomputed the application and test fingerprint during final review.
It matched the value above. The review found no blocking issues in the schema
upgrade, source validation or replay handling. Genuine 0.177.4 runtime verification
and visual browser review remain pending.
