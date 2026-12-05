# Prompt-to-diff integration · December 3, 2026

`record-request RUN --approved-stdin` records one selected UTF-8 excerpt of up to 4,096 bytes against an existing run. Explicit approval applies to local storage. An identical replay keeps the original record and timestamp. A conflicting excerpt is rejected. The request inherits the run's immutable base and target association once set. Schema version 5 adds a request table and preserves earlier evidence.

`change-report RUN` shows the developer-confirmed request, immutable revision IDs, independent verification attempts for the run, and developer-confirmed review history for the exact revision pair. Each review shows whether it links this run and which attempts it cites. Attempt outcomes are historical. A current applicability check remains available through `verify-test`. Existing runs without a request or revision show the missing information. Synthetic run provenance is visible, and there is no genuine capture evidence or authorship attribution in the report.

With `--repo REPO --include-diff`, the CLI explicitly previews sensitive files, line counts, and patch content from the two stored commits. It displays binary changes without line counts and represents renames as deletions and additions. Git external diff and text conversion are disabled. A missing object or inaccessible repository leaves the diff unavailable while preserving the local evidence report. Diffs are read on demand and kept out of SQLite. Terminal control characters in excerpts, reasons and diff text are escaped for display. The structured report can serve later local dashboard and Evidence Pack callers. Any sharing or export of sensitive content requires separate explicit approval. The CLI provides local viewing only.

The developer's targets are December 8 for the browser dashboard, December 14 for the working MVP, and December 26 for the final competition submission. The dashboard and Evidence Pack remain future work. [MVP plan](../../docs/plan/mvp.md) · [Module 6 verification](behavior.md)

## Try the synthetic A/B/C workflow

Run from the project root in Bash. This creates a disposable repository and store, records an approved excerpt for each run, checks the three revisions and records synthetic review decisions. It displays each report after HEAD has advanced to C and the working-tree file has been edited. Expected outcomes are A passed, B assertion failed, and C passed. C's patch replaces B's unbounded return with the corrected clamp.

```bash
(
  set -euo pipefail
  fixture=$(mktemp -d)
  trap 'rm -rf -- "$fixture"' EXIT
  repo="$fixture/repo"
  mkdir "$repo"
  g() { env -i PATH="$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$repo" -c user.name=Fixture -c user.email=fixture@example.invalid "$@"; }
  app() { python3 -B -m aibb --state-dir "$fixture/state" "$@"; }
  g init -q --template=
  g commit --allow-empty -qm baseline
  runs=()
  for variant in a b c; do
    cp "tests/fixtures/clamp/$variant.py" "$repo/clamp.py"
    g add clamp.py
    g commit -qm "$variant"
    run=$(app start --stage build)
    runs+=("$run")
    app associate-revision "$run" --repo "$repo" --base HEAD~1 --target HEAD
    printf 'Clamp the value to 0 through 100.\n' | app record-request "$run" --approved-stdin
    code=0
    result=$(app run-test "$run" --repo "$repo" --check synthetic-clamp) || code=$?
    expected=passed decision=approved expected_code=0
    if [ "$variant" = b ]; then
      expected=failed decision=changes_requested expected_code=1
    fi
    test "$code" -eq "$expected_code"
    attempt=$(python3 -c 'import json, sys
result = json.load(sys.stdin)
assert result["status"] == sys.argv[1], result
print(result["attempt_id"])' "$expected" <<< "$result")
    printf 'Synthetic fixture reviewed.\n' |
      app record-review --repo "$repo" --base HEAD~1 --target HEAD --run "$run" \
        --attempt "$attempt" --decision "$decision" --reason-stdin
  done
  printf 'dirty worktree content\n' > "$repo/clamp.py"
  for run in "${runs[@]}"; do
    app change-report "$run" --repo "$repo" --include-diff
  done
)
```

## Observed Build results

On December 3, 2026 (Asia/Kolkata), the assistant ran `python3 -B -m unittest discover -v` on the working tree based on `633b70f7029fd90d8ad7c38edf3c09abc29582d8`. All 36 tests passed in 14.563 seconds, including two focused report tests. They covered exact committed patches, preserved evidence after HEAD and worktree edits, default diff omission without invoking Git diff, unavailable revisions, excerpt approval and replay, terminal escaping, schema migration and review links.

The assistant separately ran the documented Bash workflow. The table records the disposable commit IDs and the observed report outcomes. The fixture's reviews were created by the script using explicitly supplied synthetic review reasons.

| Fixture | Target commit | Changes in `clamp.py` | Behavioral result | Reported review |
|---|---|---|---|---|
| A | `4e5696fad0da9056210dd1c6a8c8c7e173ff17cb` | +2 −0 | passed | approved |
| B | `81cebb112bc89a4f9008831f836192ed7d795bb4` | +1 −1 | failed / assertion_failed | changes_requested |
| C | `5fe80006ac7497970ec789a28b7bbaf79254165e` | +5 −1 | passed | approved |

The workflow used a temporary repository and SQLite directory with an exit trap for cleanup. The implementation and test fingerprints below describe the assistant-tested working copy.

```text
714bbe07e11ceb4aff5a7f1b7b010c39fbf8515f590e6d9f13ef9d1e986212fa  aibb/change.py
f7879e00d43173ce5f5d74dfdd5ec534827a0ffa3b55bf77987379f3f5473cd6  aibb/cli.py
2d13fc667dcdd2dd60d9d2086f9d9743355417b54d0ca4151fb389d034b11299  aibb/revision.py
eb5b5c1a2848c39a3447c69edc871cc06dbe9f0e4b613832d170a8a6530e6289  aibb/store.py
955ee2b947194c81761f80d9580a021f49d0ae20f12e5bf395ae4d37a73049e2  tests/test_change.py
d8bdd8c13085e2ac9d404e0826ff22b2b290d6abcf81f0ab07a2700ee9208741  tests/test_review.py
a25b07d6c6fad98412c02640ea333dee884cdf4ebc650b41cc203bd3b5a671b3  tests/test_revision.py
ca6fd2e6b571fbd7dc9eba1207fe275bfc578a50dcbc9e845b5af624be41b9f7  tests/test_verification.py
```

## Independent developer verification · December 5, 2026

The developer independently ran automated and manual verification and supplied these results. All 36 regression tests passed in 12.959 seconds.

| Revision | Target commit | Behavioral result | Review decision |
|---|---|---|---|
| A | `23656380bc13c0fd1c06b1ae729f21b43cb9e7af` | Passed | Approved |
| B | `001cf6ad7eb566567871b92be2c4f44804339d4f` | Assertion failed | Changes requested |
| C | `9e25013a597495c394abf67ff386019c93aaff66` | Corrected behavior passed | Approved |

The developer confirmed that all three synthetic reports displayed the approved request, exact committed patch, verification attempt and linked review decision. Historical reports remained available after HEAD advanced and the working tree changed. The developer's attempt IDs and test-run file fingerprints are unknown.

Genuine, safely isolated Codex capture remains an unresolved release gate.

## Final scoped verification · December 5, 2026

The assistant ran `python3 -B -m unittest discover -v` on the Module 7 working tree based on `633b70f7029fd90d8ad7c38edf3c09abc29582d8` with the implementation and test fingerprints above. All 36 tests passed in 12.301 seconds. The suite exercised upgrades from SQLite schema versions 1 through 4 to version 5 and fresh database initialization. The fingerprint checks use repository-local references. An independently held reference was unavailable.
