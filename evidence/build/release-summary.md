# Release Evidence Summary · December 13, 2026

**Build and Test · Asia/Kolkata.** The developer authorized implementation and
regression testing of the [approved plan](../../docs/plan/release-evidence-summary.md).
The developer confirmed GPT-6.3-Astra with High effort for this work. Effective
runtime model and effort remain unknown. The [decision register](../plan/model-decisions.md)
records the developer's rationale.

## Implementation

Codex inspected the existing Git resolution, verification and review lookups.
The timeline looks across runs by target and can report a stale result from
outside a selected pair. The [release assessment](../../aibb/release.py)
uses the dashboard's SQLite copy, filters attempts by the linked base and
target, and orders them by insertion. It reuses the behavioral definition
and committed-input reader without executing checks. The summary uses one
pair history and requires a run link for each decision. Only the named prior
run and its linked evidence enter the optional comparison.

The [dashboard](../../aibb/dashboard.py) and [pack](../../aibb/pack.py) use
one summary object. The timeline retains all runs. The [CLI examples](../../README.md#release-evidence-summary)
show the selectors and opt-in synthetic demo.

## Observed verification

Codex ran these commands from the project root with Python 3.10.12 and Git
2.51.0. The tested working tree included uncommitted changes on
`934cbc7a9582c7d3570442ef3bf1999a0a74ce0c`. The SHA-256 of the sorted
source, script, fixture and test checksum list was
`32a4c23c49726831f5481c0c26769ba4ef82a68082a193510ef1cfea4132ae02`.

```bash
git ls-files -co --exclude-standard -z -- aibb scripts tests | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
python3 -B -m unittest -v tests.test_release_summary
python3 -B -m unittest discover -v
```

- All 12 [focused tests](../../tests/test_release_summary.py) and all 77
  discovery tests passed. They used synthetic fixtures. Cases included a
  moving HEAD, a different base with the same target, missing associations,
  interrupted and failed retries, missing inputs, explicit prior evidence,
  review linkage, mixed sources, privacy, snapshot isolation and repeat exports.
- The first headless Chrome attempt was blocked by the command sandbox.
  A permitted retry with a disposable browser profile showed the selected
  middle revision's assertion failure and changes requested above the timeline.
  After the visual check, the demo gained a matching historical digest and
  the display received wording and activity refinements. Codex inspected
  the final generated HTML for both demo modes and ran `verify-pack` successfully.
  The fixture failure was intentional. No recorder regression test failed.
- Temporary fixture repositories, stores, exports, browser profile and
  screenshot were removed. No raw session history was accessed.

## Independent developer verification

**December 13, 2026 · Developer report.** The developer independently
verified the working-tree implementation and confirmed all 11 expected
changed files. The timings below are developer-reported. The developer
did not supply a separate checksum of the tested tree.

| Check | Developer-reported result |
|---|---|
| Focused release summary regression | 12/12 passed in 9.905 seconds |
| Full regression discovery | 77/77 passed in 31.211 seconds |
| Git whitespace validation | Passed |
| Chrome inspection of the synthetic dashboard | Correctly showed the historical file integrity pass, applicable behavioral failure, changes-requested review, stale prior evidence and actionable gaps |
| Portable Evidence Pack consistency | Passed |

## Final focused code review

**December 13, 2026 · Codex review.** The implementation fingerprint matched
the one above. Codex inspected revision scope, attempt ordering, review links,
privacy and export behavior against the approved plan. All 12 focused tests
passed again in 10.742 seconds. On one synthetic snapshot, all four pack files
without selectors matched the committed implementation at `934cbc7` byte for
byte in both default and approved-sensitive modes. Temporary copies, fixtures
and packs were removed.

No release-blocking issue was found in this feature. One non-blocking
classification detail remains in [review support](../../aibb/release.py#L82).
When the behavioral definition changed with only one cited attempt, Codex
observed that the review listed the citation as superseded despite the absence
of a newer attempt. The behavior assessment correctly marked the evidence
stale and withheld the earlier pass. The recorded disposition stayed intact.

## Boundaries

Digest matches remain historical. Current integrity requires the original
parameters. The built-in behavior check covers reviewed synthetic fixtures
only. Real release tests need a separate record. The local manifest checks
consistency. No independently obtained reference was available. Clean release
verification, a human release decision, independent reader evaluation and
disclosure review remain pending.
