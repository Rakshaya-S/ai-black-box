# JSONL processing · December 2, 2026

**Observed automated tests on synthetic inputs.** The processor adapts the Day 2 probe's in-memory aliases and narrow field selection. It commits each normalized event through the SQLite foundation before reading the next record. The stdin command accepts an existing synthetic run and cannot promote its provenance. It preserves command failure, patch item status and terminal turn outcome. Unknown types use a fixed placeholder. A malformed record stops processing with a line number only. Previously saved events remain, and a run without a terminal event remains incomplete.

`python3 -B -m unittest discover -v` ran 13 tests in 1.319 seconds and exited 0. The four new tests exercised incremental visibility, replay, event ordering, interruptions, malformed input and the stdin entry point. Seeded markers in identifiers, prompts, command text and output, patch paths and diffs, and arbitrary payloads were absent from the run readback and fixture database files. The temporary test parent was empty after the suite. [New test definitions](../../tests/test_capture.py)

**Tested input.** Working tree based on `9afad091a90387d446e78f91391ac0e64372bb77`, with these three code and test changes. Fingerprints identify the exact modified files.

```text
57eb92c799d39edcbd4c856313de6103fd6f1c755b224c514105ef58ff6152ee  aibb/capture.py
540d9c61ce94373c85fa0a370e542d5cdc6b370246f95b1a2fdca7be23a26cc4  aibb/cli.py
da035d4238cc76af41c98e878820938d2363bcea4012121935e65206c3d4886f  tests/test_capture.py
```

**Limits.** Input is newline-framed and processing ends at the first terminal turn. Replay starts from the first line of the same run. Patch paths and contents, token usage and child process exit are outside this module. Safe live capture is still a mandatory release gate. This task used no live executions or sandbox investigations.

## Developer verification · December 2, 2026

- **Manual synthetic checks, developer-reported.** The CLI command was registered and incrementally stored four events in order. It preserved the failed command and its exit code, marked the run completed, and retained the synthetic source. Duplicate ingestion retained exactly four events. All three seeded privacy markers were absent from stored output and database files.
- **Malformed and incomplete input, developer-reported.** Malformed JSON was rejected at line 3. The two previously stored valid events remained, with an incomplete run state. The incomplete stream also retained two events and stayed incomplete.
- **Automated suite and cleanup, developer-reported.** All 13 tests passed in 1.349 seconds. Temporary database cleanup succeeded. Independent fingerprints for the developer's execution were unavailable.

These results cover synthetic input. Safe live Codex capture remains an unresolved mandatory release gate.

The earlier evidence update finished with Git status 1 because `git diff --no-index --check` compared a new file against `/dev/null` and found differences. The command emitted no whitespace diagnostics. The Build record's fingerprint is listed in the index. The earlier foundation fingerprints describe the foundation snapshot now preserved in commit `9afad091a90387d446e78f91391ac0e64372bb77`.
