# Build foundation · December 2, 2026

**Manually assembled evidence of an executed synthetic test suite.** The developer authorized the foundation following [Plan approval](../plan/architecture.md). The implementation adopts the Day 2 run-and-ordinal identity and bounded status/alias fields. The historical harness remains a separate experiment.

**Tested input.** Uncommitted working tree based on Git revision `977a680fef13ddab69c41eb8b199b32ea516686b`. The SHA-256 values below identify the exact application bytes and test definition. The base revision alone does not contain this implementation. These are local comparison fingerprints.

```text
37f05e6cf8c07a28546198fea7cab3a4f71a35af35703899bd6b65952630d775  aibb/__init__.py
307299fda7b77d22c64cb51430ec75e5f59d78e9c948786afb3b2544fe45e4b7  aibb/__main__.py
6919783f759dd4d22ac719b02f27ccae6baf1bf2d3e2f7d593e452a8cf9d619b  aibb/cli.py
8bd91dfa07951b2009428f8e648a62c76cfb1dd661716ab95ed8f31afd9e6691  aibb/store.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  tests/__init__.py
de04247c9a4c67c8f292b9acba11f9a753783ad846924adb5cd7530f992a5f49  tests/test_foundation.py
```

**Observed result.** With Python 3.10.12, `python3 -B -m unittest discover -v` ran nine tests in 0.723 seconds and exited 0. An earlier eight-test run passed before the unrelated-database preservation check was added. The final run used a fresh temporary parent and verified that it was empty on completion. [Test definitions](../../tests/test_foundation.py)

| What ran | Observed outcome in the fixtures |
|---|---|
| Package CLI and restart | Separate CLI processes initialized SQLite, created a labeled synthetic run, added and replayed an event, rejected a conflict and read the incomplete run. A separate retry received a distinct ID. |
| Event ordering and outcome | Missing run and ordinal gap were rejected. Terminal failure survived as failed. A failed command remained visible in a completed turn. Identical replay after completion added zero rows. A conflict preserved the original record. |
| Transaction behavior | Two connections submitting identical evidence produced one insert and one duplicate. A forced failure during the terminal state update rolled back the event as well. Reopen and retry succeeded. |
| Local privacy and storage | Invalid fields and a synthetic privacy marker were rejected before storage. Inspection found zero marker occurrences in the closed fixture store. The test verified private creation modes, rejected a shared or symlinked state directory, and preserved an unrelated unversioned database. |

**Review and limits.** Implementation review covered the CLI entry point, allowlist, transaction boundaries, replay keys, tests and working-tree diff. No additional Codex launch or sandbox investigation took place. The fixture store accepts normalized synthetic inputs. Live JSONL, process exit, independently tested Git revisions, explicit human decisions and offline exports remain Build work. Safe live capture remains the first unresolved release gate.

## Developer verification · December 2, 2026

Source is the developer's report of checks performed in an Ubuntu terminal using disposable SQLite storage and synthetic events.

- **Manual checks passed.** SQLite initialized with owner-only database permissions. Synthetic runs received unique IDs. Events were stored and retrieved in order. Identical replay added no event, and a conflict left the original evidence intact. A failed command remained visible after the synthetic run reached its completed state.
- **Automated suite passed.** The developer reported all nine unit tests passing in 0.883 seconds. This was a separate execution of the foundation suite linked above. The developer did not supply independent file fingerprints for that execution.
- **Cleanup succeeded.** The developer reported removing the temporary database successfully.

This verifies the synthetic foundation. Genuine live Codex capture remains unverified and is mandatory for release.
