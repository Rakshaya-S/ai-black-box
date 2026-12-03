# Independent committed-input check · December 2, 2026

**Build decision.** The approved plan calls for one named check against identified committed inputs. The Day 2 fixture used a trusted process with a committed blob on stdin. The implementation generalizes that check to a developer-supplied expected SHA-256 digest. The independent claim is that one regular file at the associated target commit had those expected bytes, as identified by its digest. The expected digest is a developer assertion. Evaluating its suitability remains a review decision. [Approved architecture](../../docs/plan/mvp.md) · [Revision research](../../docs/research/day-02-feasibility-report.md)

**Execution boundary.** Only an explicit `run-test --check blob-sha256` invocation starts the verifier. Local Git plumbing reads an unfiltered regular blob by object ID from the selected commit. The parent checks its size and Git object hash. The fixed recorder-owned Python program runs in a fresh empty directory with isolated interpreter options, an empty child environment, discarded output and the blob on stdin. Git input resolution has a 15-second deadline per command. The independent process has a 10-second timeout. The limit is 8 MiB per file. This design trusts the local recorder, Git, Python installation and SQLite store. It provides input isolation for the fixed checker. Executing repository programs or a general test suite would require a separate execution boundary.

**Evidence.** Each invocation with an associated commit creates a fresh attempt ID. The recorder commits a pending attempt before launching the checker. It finalizes only that attempt, recording UTC timestamps, commit, run, named check, definition and input SHA-256 digests, outcome, fixed reason and available exit code. The definition fingerprint covers the verifier source, invocation flags, interpreter name and version, repository-relative selector, expected digest and execution limits for the checker. Input preparation failures can have an unknown input digest. A recorder interruption can leave an unknown finish time. The `show` command lists attempts under their originating run.

| Verification state | Rule within the single-project store |
|---|---|
| Passed / failed | With the commit, definition and current committed-input fingerprint matched, use the most recently started applicable attempt. Exit 0 means the digest matched. Dedicated exit 42 means the check ran and observed a mismatch. |
| Missing | The requested input is identifiable and the store contains no attempt for the named check. |
| Stale | Only another revision or definition has evidence, or the stored input digest differs from the currently resolved bytes. |
| Incomplete | A matching attempt is pending, timed out or terminated by a signal. A previous pass cannot mask it. |
| Unverified | Association, input identity, input preparation or trustworthy runner execution could not be established. Unexpected process exits and runner startup errors retain their own terminal evidence. |

The read-only verification decision can cite an exact matching attempt from another run associated with the same commit. A dirty working tree or a moving HEAD cannot change the selected test input. Codex-reported command events are excluded from this decision.

## Observed Build verification

On December 2, 2026, `python3 -B -m unittest discover -v` ran 26 tests in 9.404 seconds with Python 3.10.12 and Git 2.51.0. All passed. Nine new regression tests used disposable synthetic repositories. Independent verifier processes exercised digest success and mismatch, empty child environment, temporary working directory and suppressed output. Tests checked dirty files, a changed HEAD, changed definitions and inputs, exact evidence across runs, saved history, and completion ordering across SQLite connections. A controlled child hit a real timeout. Startup failures, signals, interruption and inconsistent input were also exercised using test doubles. Seeded privacy markers were absent from the checked SQLite files and readback. The version-one migration preserved an existing run and event. The version-two migration preserved an existing revision association. The temporary test parent was empty after the suite.

The assistant also executed the Bash example below and checked its six status responses. This is automated verification of the documented commands.

Tested working tree based on `01c66cd9ccd7c723b68847fad116b6bfa2ade72e`. The following local SHA-256 fingerprints identify its changed implementation and test definitions. [Regression tests](../../tests/test_verification.py)

```text
c50ce7a7d98132deb6f98adbee97e4e4f1535c114c1c14c39ed5275345e31692  aibb/cli.py
4566cb1c83a979787ff8f3998c91da72d37a64db3c852faff3d87bdb13329ab2  aibb/revision.py
99412a18e445b6bf6bf04e7d12e5af9495f10a5e09c652f6c867f55e44e13f7d  aibb/store.py
37bfe74254b54ec4214ee9dd34d5d75bc939c0fc55144e29ebbf6257ee77e670  aibb/verification.py
c77d313fd28fe2ad0b085c4d3b45f3bbe4d1853508f8e60ea41d5c112102a2bf  tests/test_revision.py
01b76481a59ce5ad2df06fbb367652f821cfaf0d99e9defc25b6aafeef91792d  tests/test_verification.py
```

## Developer verification · December 2, 2026

**Developer-reported automated results.** All 26 recorder regression tests passed in 5.497 seconds. Independent file fingerprints for that execution were unavailable.

**Developer-executed manual checks.** Both `run-test` and `verify-test` worked with the documented disposable Git fixture. The observed sequence was missing → passed → passed → stale → failed → passed. Dirty working-tree changes had no effect on the committed input. A newer revision could not reuse an older pass. Its digest mismatch produced a failed attempt while the original pass remained available. The developer confirmed distinct attempt IDs, full commit IDs, definition and input fingerprints, timestamps and outcomes. This is developer-reported manual evidence. Raw fixture output and an independent execution fingerprint are unavailable. The fixture used the documented automatic cleanup trap.

## Manual verification

Run this Bash block from the project root. It creates a disposable repository and separate SQLite directory. The printed states should be missing, passed, passed, stale and failed, in that order. Querying the first run again should return passed. Non-passing states return exit status 1.

```bash
(
  set -eu
  fixture=$(mktemp -d)
  trap 'rm -rf -- "$fixture"' EXIT
  repo="$fixture/repo"
  mkdir "$repo"
  g() { env -i PATH="$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$repo" -c user.name=Fixture -c user.email=fixture@example.invalid "$@"; }
  app() { python3 -B -m aibb --state-dir "$fixture/state" "$@"; }
  g init -q --template=
  printf 'approved\n' > "$repo/sample.txt"
  g add sample.txt
  g commit -qm first
  expected=$(printf 'approved\n' | sha256sum | cut -d' ' -f1)
  check() { app "$1" "$2" --repo "$repo" --check blob-sha256 --input sample.txt --expected-sha256 "$expected"; }
  first=$(app start --stage test)
  app associate-revision "$first" --repo "$repo" --base HEAD --target HEAD
  check verify-test "$first" || test "$?" -eq 1
  printf 'changed\n' > "$repo/sample.txt"
  check run-test "$first"
  check verify-test "$first"
  g commit -qam second
  second=$(app start --stage test)
  app associate-revision "$second" --repo "$repo" --base HEAD~1 --target HEAD
  check verify-test "$second" || test "$?" -eq 1
  check run-test "$second" || test "$?" -eq 1
  check verify-test "$first"
  app show "$second"
)
```

**Release scope.** A digest match establishes committed file integrity within the named check scope. Application software-test outcomes require separate execution evidence. Subsequent Build records document [controlled synthetic behavioral testing](behavior.md) and [human review](review.md). The dashboard and Evidence Pack export remain pending. Dashboard and export should identify file integrity checks, target application software tests, and recorder regression tests with distinct labels and scopes. Safe live Codex capture remains an unresolved mandatory release gate.
