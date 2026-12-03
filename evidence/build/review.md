# Developer review records · December 3, 2026

The CLI records a developer-confirmed disposition (`approved`, `changes_requested`, or `rejected`) against a full Git base and target commit pair. Each invocation stores a new ID and UTC timestamp. It requires at least one explicitly selected run with the same base and target. Optional verification attempt IDs must belong to selected runs, match the target, and have a finish time. A finished failure can be cited. Pending attempts remain visible through `show`. A review decision and its evidence links are inserted in one transaction. SQLite schema version 4 adds three review tables to the existing private store. [Approved architecture](../../docs/plan/mvp.md) · [Implementation](../../aibb/review.py)

`review-status` reports `recorded` with the exact pair's history in insertion order and its latest review ID. It reports `missing` when the project has no reviews and `outdated` when reviews exist only for other pairs. In this single-project store, `outdated` makes no claim about ancestry or whether a previous review covered the same intended change. An amended commit with identical content still needs its own review. Supply the previous pair to inspect its history while those objects remain available to Git. Worktree edits do not change evidence about the selected commit.

Review output labels the declaration `developer_confirmed`. Inspect linked runs and automatically observed verification attempts with `show`. A decision can be recorded with an empty attempt list and does not establish a passing check, reviewer identity, or live provenance. Only the explicitly entered reason is stored as free text. Use disclosure-reviewed text on stdin. The recorder preserves that reason verbatim after trimming surrounding whitespace and does not redact secrets entered in it. Review status is local JSON. Dashboard rendering and share-reviewed export are future work. Genuine capture remains an open release gate.

## Manual verification

Run from the project root in Bash. The disposable Git fixture is synthetic. The commands report `missing`, then `recorded` with the linked approval, then `outdated` with no applicable decision, and finally the original approval by its saved commit ID.

```sh
(
  set -eu
  fixture=$(mktemp -d)
  trap 'rm -rf -- "$fixture"' EXIT
  repo="$fixture/repo"
  mkdir "$repo"
  g() { env -i PATH="$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$repo" -c user.name=Fixture -c user.email=fixture@example.invalid "$@"; }
  app() { python3 -B -m aibb --state-dir "$fixture/state" "$@"; }
  g init -q --template=
  printf 'before\n' > "$repo/sample.txt"
  g add sample.txt
  g commit -qm base
  base=$(g rev-parse HEAD)
  printf 'approved\n' > "$repo/sample.txt"
  g commit -qam change
  target=$(g rev-parse HEAD)
  run=$(app start --stage review)
  app associate-revision "$run" --repo "$repo" --base "$base" --target "$target"
  expected=$(printf 'approved\n' | sha256sum | cut -d' ' -f1)
  attempt=$(app run-test "$run" --repo "$repo" --check blob-sha256 --input sample.txt --expected-sha256 "$expected" |
    python3 -c 'import json, sys; result = json.load(sys.stdin); assert result["status"] == "passed"; print(result["attempt_id"])')
  status() { app review-status --repo "$repo" --base "$base" --target "$1"; }
  status HEAD
  printf 'Fixture change reviewed.\n' |
    app record-review --repo "$repo" --base "$base" --target "$target" \
      --decision approved --run "$run" --attempt "$attempt" --reason-stdin
  status HEAD
  g commit --amend -qm amended
  status HEAD
  status "$target"
)
```

## Observed Build verification

On December 3, 2026, `python3 -B -m unittest discover -v` passed all 29 tests in 9.849 seconds. The three review tests used disposable Git and SQLite fixtures. They exercised the CLI, all three decisions, multiple run links, selection of a real fixture verification attempt, version-three migration with existing evidence, history across reopened processes, atomic rejection of invalid links, and an amend with identical file contents. Seeded private fixture path and content markers were absent from review readback and stored files. The manual Bash fixture above also produced the documented sequence and matched the saved approval on the explicit original commit.

Tested working tree based on `de2e918f16debc992385e3742cd5c5173f337203`. Local SHA-256 fingerprints identify the implementation and changed test definitions. [Review tests](../../tests/test_review.py)

```text
7d4f5ed6614b50a6688c416e9d74c27d9d0f42aa415db4874b67cb60bfc411a6  aibb/cli.py
17a00c2721f9cdd16107dbf0cf7219a46a3f86dfed2425144711ad39a623bbcb  aibb/review.py
a88eb2d986025a2bbe45ab0ce20c96e547a05bfa34e8ec65c63a13178ca1c846  aibb/revision.py
cb987cc3ebbebc1d0470e5f1679b54e1f1507e5d609aa371836e16c287130d03  aibb/store.py
f6804da1dbcd8c337005944ff8245acfebbf23ad11a930c88f1d5dc7b22fcaf4  tests/test_review.py
d87d71e4b34f2142c7fd147ccd447631e604951808d4fb0728491d5e650a34d7  tests/test_revision.py
c6c4654edc83654a4027f95d370d4e01a58eb378ece0d61225b1a55a068a6808  tests/test_verification.py
```

## Final Module 5 verification · December 3, 2026

**Developer-reported manual verification.** The developer reported completing the manual walkthrough. Manual fixture output, per-step results, and the execution fingerprint are unavailable. The earlier assistant-run fixture above is the source for the recorded status sequence.

**Assistant-confirmed automated verification.** The assistant reran the full regression suite on the implementation fingerprints above. All 29 tests passed in 9.316 seconds. The review tests confirmed exact revision matching after an amend, atomic rejection of invalid associations, persistent developer-confirmed history and preservation of existing evidence through migration. The reason is explicitly supplied on stdin and stored in the owner-only database. An explicit local `review-status` query returns it. There is no automatic review export. Reasons are retained as provided after trimming, so the developer controls what text to submit.
