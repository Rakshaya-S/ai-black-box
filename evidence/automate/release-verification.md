# Release Verification Automation

**December 13, 2026 · Asia/Kolkata.** Manually assembled from local Codex
execution and the [saved JSON report](443800d.json). The developer confirmed
independent verification of the Release Evidence Summary and its commit.
Local Git resolved `443800d` to
`443800dca8c1dfe8ef01076eedb7dc7743b4d178`. The working tree was clean
before implementation. Python reported 3.10.12 and Git reported 2.51.0.
The [decision register](../plan/model-decisions.md) records the developer's
model and effort selection. Effective runtime model and effort are unknown.

## Test

The new [driver](../../scripts/verify_release.py), [unittest worker](../../scripts/release_suite.py)
and [focused tests](../../tests/test_release_verification.py) were **uncommitted**
on top of the baseline. No existing application or regression files changed.
The three additions together had fingerprint
`1b91ebed2b0413912ff5e646bac82f1c74ff82d9622dbbbec66973e15bc0593e`
using the first command below. The index lists their individual SHA-256 values.

```sh
LC_ALL=C sha256sum scripts/release_suite.py scripts/verify_release.py tests/test_release_verification.py | sha256sum
python3 -B -m unittest -v tests.test_release_verification
python3 -B -m unittest discover
```

| Observed scope | Result |
|---|---|
| Working-tree workflow tests | 10 passed in 6.515 seconds, exit 0 |
| Working-tree full discovery including the new tests | 87 passed in 46.161 seconds, exit 0 |
| Working-tree worker invoked directly with its fixed flags and reduced environment | 87 discovered, 87 passed, including four required privacy tests, exit 0 |
| Separate clean checkout of the committed baseline | 77 discovered, 77 run, 77 passed, exit 0. Zero failures, errors, skips, expected failures or unexpected successes. |

Disposable Git fixtures exercised a dirty source tree with a different HEAD,
invalid selections, changed definitions, assertion failure, runner error,
missing counts despite exit 0, empty and skipped suites, missing or failed
privacy coverage and a modified checkout. Interruption, forced timeout,
child reaping and cleanup were exercised. A simulated leftover directory
blocked success. The small success fixture substitutes named test stubs for
coverage accounting and executes the real demo and pack verifier. The
baseline ran the actual privacy tests.

## Ship

**Rehearsal only.** The [synthetic demo](../../scripts/dashboard-demo.sh)
generated a Release Evidence Pack with sharing enabled for synthetic content.
The workflow confirmed a historical integrity result, failed fixture behavior
and a changes-requested review. The clean pack verified locally. Appending
bytes to its README caused exit 1 with the expected fingerprint mismatch.
The existing regression suite also covers missing, unexpected and symlinked
files, reproducibility and default disclosure controls.

The saved manifest digest identifies that one temporary pack. Fresh fixtures
have new run IDs and times. No independently trusted reference was available
to authenticate origin. The checkout, test state and generated pack were
removed. No private session or dogfood data was required. Repository test
results do not establish behavioral correctness of a developer's application,
supply a human disposition or authorize release. Public disclosure review,
final candidate verification and shipment remain pending.

## Automate

The driver used the current working-tree worker against the selected committed
inputs. It resolved the selector once, fetched by full ID into a new temporary
Git repository and checked HEAD and cleanliness before and after discovery.
These checks use ordinary local processes with a reduced environment. The
revision must be trusted. Tests and the demo execute with the caller's access.

| Local start | Baseline attempts on December 13 | Test definition SHA-256 |
|---|---|---|
| 20:44:31 | Initial driver, 77 passed, pack checks and cleanup passed, exit 0 | `a262b92015856104fa36a24ee3117b027bb0a3585e0abd0f1f4a582c6c3b74e9` |
| 20:46:17 | Expanded fingerprint inputs and checked the checkout again after tests, 77 passed, pack checks and cleanup passed, exit 0 | `14784cbc9659e6911a086cde7840e3ae7b092c48ed4b25f808cb0807e162a6e0` |
| 20:49:19 | [Saved execution](443800d.json) with explicit privacy failure counts, 77 passed, pack checks and cleanup passed, exit 0 | `24541acc116d9e752d6fc2c32fae0e3367397e09a301c7ffd842931e227bd0b1` |

The saved run used `python3 -I -B scripts/verify_release.py --revision 443800d`.
Four named tests passed within the 77. They cover synthetic stream storage,
mock interactive import, portable pack defaults and release summary disclosure.
The JSON records the full revision, driver hash, worker exit code, aggregate
counts, check outcomes, UTC start and clean manifest hash. It omits raw
selectors, test output, error text and local paths.

The saved definition hashes compact JSON containing the Python flags,
interpreter implementation and version tuple, 300-second suite timeout,
worker SHA-256 and SHA-256 of the checkout's NUL-delimited Git index entries
from `git ls-files --stage -z -- tests scripts 'test_*.py'`. The worker fixes
discovery and required privacy test IDs. Other subprocesses have 30 seconds
each. Exit 0 alone cannot establish success. Missing evidence or timeouts
remain incomplete. Handled interruption stops the active process group.
Unavailable counts remain null. A hard kill or host failure can prevent
reporting and cleanup.

**Repeat after commit.** Follow the [release commands](../../README.md#verify-a-release-revision)
with the intended committed candidate and keep a new report. The baseline
does not contain the automation or its ten tests. Any later candidate needs
its own evidence.

## Independent developer verification

**December 13, 2026 · Developer-reported results, recorded manually.**
The developer independently verified the uncommitted implementation and
repeated the separate baseline run.

| Scope | Developer result |
|---|---|
| Uncommitted automation tests | 10/10 passed in 6.619 seconds |
| Full working-tree regression suite | 87/87 passed in 39.212 seconds |
| Git whitespace validation | Passed |
| Committed baseline `443800dca8c1dfe8ef01076eedb7dc7743b4d178` | 77/77 passed, including 4/4 required privacy checks |
| Baseline automation | All eight stages passed, including cleanup. Exit 0. No failures, errors, skipped tests or timeout. |

Developer-supplied SHA-256 references for the baseline run follow.

- Test definition `24541acc116d9e752d6fc2c32fae0e3367397e09a301c7ffd842931e227bd0b1`
- Verifier `f053684ac0eb76c85dc59ce4ccb36177763230cbcdd50f1d9259ec525cc3feff`

The [saved JSON](443800d.json) remains the earlier Codex execution.
The developer's separate run supplied no independent pack manifest digest.

## Final focused review

**December 13, 2026 · Codex review of the uncommitted workflow above.**
No release-blocking issue found for trusted local revisions. Both developer
references matched local recalculation and the saved baseline report.
The focused suite passed again, 10/10 in 6.145 seconds. The Git index
matched the baseline and the changed-file list remained unchanged.

The driver pins the detached checkout to the resolved commit. The dirty
source fixture retained its HEAD and local changes. Missing counts, incomplete
coverage, timeouts, handled interruption and failed cleanup cannot produce a
pass. Review confirmed that reports use aggregate fields and tamper detection
requires the specific README mismatch. The trusted-code and hard-kill limits
above still apply. Verification of the committed automation remains pending.
