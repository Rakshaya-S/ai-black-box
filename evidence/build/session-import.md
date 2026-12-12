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
