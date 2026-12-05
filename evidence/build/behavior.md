# Independent synthetic software test · December 3, 2026

`run-test --check synthetic-clamp` runs a recorder-owned Python test against the committed `clamp.py` at the run's associated target. Three tests check the lower bound (−5 and 0), an interior value (37), and the upper bound (100 and 105). Each assertion compares the function's returned value to the expected behavior. Reviewed revision A clamps both ends, B omits the upper bound, and corrected revision C restores it with a different implementation. The same behavioral test definition applies to all three fixture revisions. [Fixture A](../../tests/fixtures/clamp/a.py) · [Fixture B](../../tests/fixtures/clamp/b.py) · [Fixture C](../../tests/fixtures/clamp/c.py) · [Test definition](../../aibb/behavior.py)

## Execution boundary and evidence

Arbitrary user project test execution is currently unsupported. Execution is limited to the three reviewed synthetic `clamp.py` fixtures and the recorder-owned test definition.

The verifier uses the existing Git object reader for a regular committed blob. The parent computes SHA-256 over the bytes and admits only the three exact synthetic sources above. These sources define one numeric function using comparisons and built-ins, with no imports, filesystem actions, or external processes. The parent passes the same admitted bytes to the fixed runner via stdin. There is no repository import, test discovery, or arbitrary command supplied by the caller. Other bytes produce `input_not_reviewed` without a child launch. The temporary working directory, isolated Python flags, empty environment, suppressed output, and ten-second timeout control execution of trusted code. They do not provide a security sandbox for arbitrary repository code.

The existing SQLite attempt record starts as incomplete before Git input retrieval. It stores the check name, exact target commit, test definition and input SHA-256, attempt ID, UTC start and finish times, outcome, reason and available exit code. The behavioral definition digest covers the fixed program, reviewed digest list, input selector, interpreter version, exit protocol and execution limits. `verify-test` reads evidence without executing the target. A pass applies only to the named check with the exact commit, definition and input fingerprint. A later attempt can supersede an earlier pass for that scope. Interruption during input retrieval can leave the input fingerprint unknown. Abrupt recorder termination can leave an incomplete attempt with an unknown finish time. History remains available through `show`, and a finished attempt can be explicitly linked in human review. The store remains compatible with schema version 4 and its existing migrations.

| Result | Recorded status and reason |
|---|---|
| All three tests complete successfully | `passed / behavior_matched` |
| A behavioral assertion fails | `failed / assertion_failed` |
| Runner startup, exception, or unexpected exit | `unverified / runner_error` |
| No tests run | `unverified / zero_tests` |
| Deadline, keyboard interrupt, or child signal | `incomplete / timeout`, `interrupted`, or `signal` |
| Recorder stops before saving a final result | `incomplete / pending` |

The parent requires the runner's dedicated success exit after all three tests. Exit zero alone provides no behavioral pass. `blob-sha256` remains a committed-file integrity check. The recorder's own regression suite validates AI Black Box. This module supplies evidence only for the reviewed synthetic function cases. Genuine Codex capture remains an open release gate. [Integrity check](verification.md) · [Regression tests](../../tests/test_behavior.py)

## Manual verification

Run from the project root in Bash. The script creates a disposable Git repository, prints each tested commit and result, checks the expected states, and checks A's stored result again after C. `app show "$run"` inside the loop displays the attempt's fingerprints and timestamps.

```bash
(
  set -eu
  fixture=$(mktemp -d)
  trap 'rm -rf -- "$fixture"' EXIT
  repo="$fixture/repo"
  mkdir "$repo"
  g() { env -i PATH="$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$repo" -c user.name=Fixture -c user.email=fixture@example.invalid "$@"; }
  app() { python3 -B -m aibb --state-dir "$fixture/state" "$@"; }
  check() {
    local subcommand=$1 run_id=$2 expected=$3 reason=$4 code=0 result
    result=$(app "$subcommand" "$run_id" --repo "$repo" --check synthetic-clamp) || code=$?
    printf '%s\n' "$result"
    python3 -B -c 'import json, sys
status, reason, code = sys.argv[1:]
result = json.load(sys.stdin)
assert (result["status"], result["reason"]) == (status, reason), result
assert int(code) == (0 if status == "passed" else 1), code' \
      "$expected" "$reason" "$code" <<< "$result"
  }
  g init -q --template=
  for variant in a b c; do
    cp "tests/fixtures/clamp/$variant.py" "$repo/clamp.py"
    g add clamp.py
    g commit -qm "$variant"
    run=$(app start --stage test)
    app associate-revision "$run" --repo "$repo" --base HEAD --target HEAD
    printf 'Revision %s (%s)\n' "$variant" "$(g rev-parse HEAD)"
    printf 'raise RuntimeError("dirty worktree")\n' > "$repo/clamp.py"
    if [ "$variant" = a ]; then
      first_run=$run
      check verify-test "$run" missing no_attempt
    else
      check verify-test "$run" stale revision_or_definition_changed
    fi
    if [ "$variant" = b ]; then
      check run-test "$run" failed assertion_failed
    else
      check run-test "$run" passed behavior_matched
    fi
  done
  check verify-test "$first_run" passed behavior_matched
)
```

## Observed Build results

On December 3, 2026 (Asia/Kolkata), the assistant ran `python3 -B -m unittest discover -v` with Python 3.10.12 and Git 2.51.0. All 34 recorder regression tests passed in 16.985 seconds, including five focused Module 6 tests. Those tests checked committed inputs against a deliberately different worktree, exact applicability after an amend and a definition change, rejection of unreviewed source before launch, distinct attempts and review links, and a passing file integrity check alongside B's behavioral failure. Real controlled child runs exercised an empty suite, a partial suite and a runner setup exception. Test doubles exercised the timeout, signal, interruption, process startup error and unexpected zero-exit paths. The complete suite also exercised a real timeout in the shared runner via the file integrity tests and existing SQLite migrations.

The assistant separately executed the documented Bash walkthrough and observed these results on disposable synthetic commits. Querying A again after C returned A's original attempt ID. Both the suite and the walkthrough ran with disposable temporary parents that were empty after execution and removed.

| Fixture | Target commit | Before execution | Recorded result | Attempt ID |
|---|---|---|---|---|
| A | `c3835e6e49b754a9d819c2bff3a3bbf231d0d23b` | `missing` | `passed / behavior_matched` | `457c729d-9b97-406c-a333-78c882eca854` |
| B | `01ae765459f07dd25abfc42e24fbdb7121d3c745` | `stale` | `failed / assertion_failed` | `0cf56623-292d-48c9-9a82-cf033b045e6b` |
| C | `f1c464ebf4e0f90af13e3972495337ca62dbfafa` | `stale` | `passed / behavior_matched` | `464c1872-b782-4a1c-b7f8-c6795cfe868c` |

The tested working tree was based on `3fa40b83092ce373a1e539f2473b2512c28afb83`. These local fingerprints identify the implementation, regression test and fixture definitions.

```text
15ee4365d696258ef2119fda052d93fb6c08057310f2cbdb3ef2630238fe0b48  aibb/behavior.py
83575ddd7bc54f4e9769d813e840c7adcc0885e36cc56297d8e071467d9817a7  aibb/cli.py
1f1c981122ee8e9b88e7c8c7432f800654a2647c74058161c848221126bfe6f4  aibb/verification.py
9c4030f2a799d490434bf367ad28a20598bb37c13d9ff238a40ed55518b54898  tests/test_behavior.py
7f4583c79be83aeb68f8a9afdac3f39b85a65dc5a8d2d8f0849302a7eee0036d  tests/fixtures/clamp/a.py
ab83f3ea53bd1431ce25833f369737955ece4f6e8566a687e4e68ba4c4499d1f  tests/fixtures/clamp/b.py
38c1231c2e651b3a69bcf7313cee2673619dcb95c246e739971df6f4ab050d84  tests/fixtures/clamp/c.py
```

## Final scoped verification · December 3, 2026

The assistant reran all 34 recorder regression tests in 12.256 seconds with the implementation and test fingerprints above. The suite confirmed exact committed inputs, historical evidence and review links, rejection of unreviewed source, and that stale, incomplete and zero-test results cannot supply a pass. Existing file integrity, review and SQLite migration tests passed.

The assistant also replayed the documented CLI walkthrough on fresh disposable commits. A (`de1775e57f8d17df9a9757dd83e543ee641e0f10`) passed, B (`d5caa046e4c1afaa3b6c0bfb7ae2bb98730478b9`) failed with `assertion_failed`, and C (`fe4652ad93ac199707b393592e1b7b60fac0677b`) passed. B and C both reported `stale` before execution. Querying A after C returned the original passing attempt `eb222ceb-c187-4c50-a350-24307f9054ba`.

**Independent developer verification, supplied during Module 7.** The developer reported that all 34 Module 6 recorder regression tests passed in 12.418 seconds. The developer supplied manual walkthrough output confirming that A passed, B failed, C passed, and A's original attempt remained available. These are developer-supplied results, separate from the assistant executions above. The developer run's full commit IDs, attempt IDs and file fingerprints were unavailable in the supplied summary.
