# Fresh repository verification · Milestone 3

**December 15, 2026 · Asia/Kolkata · Build and Test**

## Authorization and starting point

The developer accepted [Milestone 2](gate-evaluator.md). The developer reported working help, structured invalid arguments with exit 2, 18/18 evaluator tests, all 12 expected files, matching application, script and test fingerprint and clean Git whitespace validation. Codex previously observed 134/134 in full discovery. The developer authorized Milestone 3 and selected GPT-6.3-Astra / High. Effective runtime model and effort remain unknown. See the [decision register](../plan/model-decisions.md).

Codex observed a clean checkout at `fdbf0c9f22989119f548f551283e67b0ef560b5d` and reproduced the prior 39-file fingerprint `06b89e3d64473f03ecfeae18302680d2ddb21cf79389a987f8839a50c6f43485`. The implementation and verification below concern uncommitted work on that base. The developer's project has no new enrollment, review, commit or release decision from this work.

## What the gate requires

1. The [CLI](../../aibb/cli.py) accepts an explicit full pair or literal target HEAD, one policy and the intended checkout and store. [Preflight](../../aibb/check.py) checks eligibility, including latest applicable developer approval for every run in the pair. Earlier decisions and attempts remain historical. A missing, rejected, partial or superseded approval cannot be rescued by a passing test. A blocked preflight skips verification.
2. [Enrollment](../../aibb/trust.py) requires a separate invocation, an independently reviewed canonical policy SHA-256 and a reviewed full commit ID supplying the verification definition. It checks the invoking driver, worker and demo against regular Git blobs. The store must exist. The reference filename hashes the canonical repository and database paths. Its contents include a binding to those paths and their device and inode identities, the policy digest, driver digest and definition digest. Creation is exclusive. An interrupted write may require private inspection and manual archival. Checks only read this reference and compare the complete expected encoding. See [operator commands](../../README.md#check-release-prerequisites).
3. The [driver](../../scripts/verify_release.py) fetches the pinned commit into an isolated temporary Git checkout. The invoking copy supplies the [fixed worker](../../scripts/release_suite.py). The gate compares the definition before launch, the driver compares it again before executing the worker, and the gate validates the report and final inputs. Standalone verification remains available. It cannot supply a cached gate result.
4. The updated definition hashes compact JSON containing the flags, interpreter implementation and version tuple, 300-second worker timeout, worker SHA-256 and SHA-256 over selected NUL-terminated records from `git ls-tree -rz COMMIT`. Selected paths cover scripts, tests and fixtures, test modules, package initializers, Git attributes and the pack implementation and CLI entry points. Only regular blobs are supported for these inputs. This supersedes the [earlier index-based definition](../automate/release-verification.md) for new runs. Other verifier subprocesses retain individual 30-second limits.
5. The gate checks the start time, exact revision, driver, interpreter, definition, status sequence, worker exit, aggregate counts, privacy coverage, clean manifest digest, expected tamper rejection and cleanup. Successful discovery, run and pass counts must agree with no skips or errors and all four named privacy tests passed. Valid failures distinguish regression, privacy, pack generation, clean verification and tamper rejection. Malformed, incomplete, stale, contradictory and unavailable results cannot pass. Precedence is interruption (130), incomplete (2), blocked (1), then configured requirements satisfied (0).
6. The gate resolves the original full pair again and repeats [checkout inspection](../../aibb/gate.py), policy loading, read-only evidence classification and trust checks. It compares the associated runs, review history and attempts privately, plus index, database, policy, reference and invoking script metadata. A second approval with the same visible disposition still invalidates the first observation. SQLite changes can conservatively require a retry even if unrelated to the pair. No review, migration, verification attempt or Evidence Pack schema change is made by the gate.

## Observed verification

Codex used Python 3.10.12 and Git 2.51.0 on Linux. All repositories, enrolled references, imported turns, approval records and packs used in these tests were disposable synthetic fixtures. No private Codex history or dogfood store was consulted. The [integration suite](../../tests/test_gate_fresh.py) runs the actual enrollment and check commands. Its nonrecursive target includes the real capture, session import, pack and release summary test modules, application, scripts and clamp fixtures. The test checks privacy-safe output, unchanged reference and database bytes and metadata, clean source and final consistency. Injected reports and controlled edits exercise individual failures and races. The [preflight scenarios](../../tests/test_gate_check.py) now expect missing enrollment at the earlier pending boundary.

| Check | Codex observation |
|---|---|
| Initial integration | 14 passed, 6 failures and 4 errors. The sandbox maps the filesystem root owner. Trust path validation was updated to recognize the mapped root for ancestors while retaining current-user ownership for the home, directory and reference. The rerun passed 24/24. |
| Expanded focused selection | 61/61 passed before adding two additional binding and definition checks. |
| Concurrent runs | A later focused run passed 62/63. The production scenario returned `verification_timeout`, exit 2, while other suites ran concurrently. No timeout was relaxed. Separate full discovery passed 152/152 in 174.495 seconds. |
| Path review | The verifier fetches from the temporary checkout. The gate now resolves relative repository paths before launching it. The production scenario exercises a relative selection. |
| Final focused selection | 63/63 passed in 66.725 seconds, including the actual production gate with a relative checkout path. |
| Final full discovery | 152/152 passed in 105.607 seconds. All 134 prior scenarios retained, plus 18 new tests. |

### Production CLI rehearsal

**Final working tree.** Codex reran the production integration scenario using the relative repository path and recorded the returned fields. The gate passed with exit 0 and no findings for synthetic base `dbeca22c0a245f224b5d62b363214a9aa7f0ef3c` and target `a9eb4804c97eee2e3fccc87e226b7988fc564deb`. All 52 tests in the selected four modules passed, including 4/4 privacy checks. Policy identity, checkout, regression, generation, verification, tamper rejection, cleanup and final consistency passed. No file integrity or synthetic behavior attempt was used to establish regression success. The definition was `8959a217d4b01d3d30538ab48ddd480a9eec9b8e98b468faf8386b29e70d4d9c` and the clean temporary manifest digest was `2f5999371a0c7fc58867057b5c94488f90715d090ef56fd6bdfe5f533cc6962d`. Policy and driver digests matched the separate run below. Cleanup of the outer fixture was confirmed.

**Earlier full-suite rehearsal.** In a separate disposable repository, Codex copied the entire 41-file application, scripts and tests snapshot into the synthetic gate fixture. The fixture supplied its own test module, clamp input, simulated interactive linkage and explicit synthetic disposition. A real production check on this fixture before the relative-path correction returned **PASS (0)**. The fingerprint for that earlier snapshot was `2391c0cc29f3b271b6401b0a078f16743ff2342979f759cf7d69b5539929b7bd`.

| Field | Observed value |
|---|---|
| Synthetic base | `57252641c1997916e12bfe85a80398be89f595f5` |
| Synthetic target | `a131e6604465102c7604a1e4ca7a5893eb6794d2` |
| Approved policy | `7d5c76217f212ee2f70eb40639290ea4cf16aa4c2bb3682ed045e08f9a2091d7` |
| Driver | `3ab899220cef18dd3985b82cbc89cd567e437b24a5190fd2e71f738334bfa8bb` |
| Definition | `2c49bb95d75cba79270b84bc61ab026934ecc9fbc83a535b6caf04989386c4fa` |
| Fresh results | 152/152 regression tests, 4/4 required privacy tests, generation, manifest verification, expected tamper rejection, cleanup and final consistency passed. |
| Temporary clean manifest | `e11ed51722420d259f0bebf753e7525426ccafccd38b0e78fdef20974a5e1f9f` |

The source checkout stayed clean and the evidence dump was unchanged. The test harness removed its temporary root. The driver confirmed its own checkout and pack cleanup. This exercise demonstrates the gate on a synthetic revision. The project release candidate still requires its own committed revision, trusted enrollment, fresh run and human decision.

## Reproduce the working-tree checks

Run sequentially from the project root. The dedicated production test is also included in both suites. Each invocation creates fresh synthetic IDs and pack contents.

```bash
python3 -B -m aibb enroll-policy --help
python3 -B -m aibb check --help
python3 -B -m aibb check --json
test "$?" -eq 2
python3 -B -m unittest -v tests.test_gate_fresh.FreshTests.test_production_complete_gate
python3 -B -m unittest -v tests.test_gate_fresh tests.test_gate_check tests.test_gate_foundation tests.test_release_verification
python3 -B -m unittest discover
git diff --check
git status --short
git ls-files -z --cached --others --exclude-standard -- aibb scripts tests |
  LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
```

Final ordered checksum list for 41 application, script and test files including untracked additions — `3ed08a3d430bc4ba9505733cea6d79c48b719d04f280ea65a2f4d6d58c6a0039`. No separate trusted reference was available for the new fingerprint or temporary pack. The local manifest confirms consistency only.

## Local limits and next demonstration

A trusted invoking tool, interpreter, environment including HOME, Git installation and local configuration, filesystem and owner-controlled database are assumptions. Run only reviewed revisions. The checkout and reduced environment do not sandbox malicious tests or application code. A same-user adversary can alter tools, results, references and evidence. Local records cannot authenticate a human or prove completeness of imported activity. Concurrent changes reversed between observations or after the final reads may escape detection. Host failure or hard termination can leave temporary files. PASS reports satisfaction of configured requirements at the observed time. It supplies no deployment authorization or guarantee of correctness.

For Milestone 4, seek separate authorization for a timed developer walkthrough. Use disposable public-safe data. Demonstrate explicit enrollment, clean PASS, dirty BLOCKED, and a new or amended clean target with no inherited review. Show the original decision still in history. Require a new explicit decision and fresh verification for the changed pair. Record elapsed times, errors and interpretation. Independent external human evaluation is unavailable. Developer acceptance, disclosure review and final release remain pending.
