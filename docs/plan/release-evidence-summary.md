# Release Evidence Summary · implementation plan

**December 13, 2026 · Scope approved by the developer · Implementation pending · Estimated 4½ hours including tests**

Answer one question for a reviewer. Which recorded checks and decisions apply to this exact change, and what still needs attention? Show evidence available at export time. Leave the release decision to the developer.

## Selection and output

Add optional paired `--release-base` and `--release-target` selectors to `dashboard` and `export-pack`. Require `--repo` for selection and resolve both selectors once with `revision.resolve_pair`. Reject partial or invalid selection before writing. Show both full commit IDs. Never default to HEAD, the newest run or the last passing attempt. A valid pair with no associations gets a missing-evidence summary.

Use the exact pair to gather explicitly associated runs. An optional `--prior-run ID` lets the developer identify one earlier version of the change for comparison. Require an associated run with a different target. Without this explicit link, do not infer continuity from shared files, dates, ancestry or a common base.

Render one compact section above the existing timeline and use the same allowlisted object for an optional top-level `release_summary` in `evidence.json`. Include linked run counts by source and state, approved-request presence, separate integrity and behavior rows, the latest linked human disposition, and a short ordered list of gaps with actions. Keep full history below. Selection scopes the summary only. It does not filter the rest of the exported pack.

## Classification rules

Keep relevance separate from the recorded outcome. An applicable attempt can have failed. Retain its attempt ID, target, check name and reason so the reader can locate it.

| Relevance or outcome | Rule and reviewer action |
|---|---|
| Applicable | Require an in-scope attempt and exact target, current definition and committed input match. Within the exact scope, use the latest started attempt in database insertion order. A later failed, incomplete or unverified attempt cannot expose an older pass as current. |
| Historical | Keep superseded attempts and earlier decisions visible with their original outcomes. A recorded file digest match is historical when current applicability cannot be evaluated. |
| Stale | A known check's definition or input changed, or evidence belongs to the explicitly identified prior target. Name the mismatch. Request a fresh check or review on the selected pair. A stale prior result can coexist with missing current evidence. |
| Failed | Show the actual failure and the relevant attempt. Suggest investigating and rerunning the check. Never promote a successful turn, approval or pack verification to a passing test. |
| Missing | No scoped record for this evidence type. Suggest linking the intended run, recording the approved request, performing the check or requesting review as appropriate. |
| Unrelated | Exclude other pairs and unlinked evidence from the assessment. Report an excluded count separately. Their existence cannot turn missing evidence into stale evidence. |
| Incomplete, interrupted or unverified | Preserve the reported state and reason. Missing inputs or unavailable checks leave applicability unknown. Suggest completing the import or supplying the needed verification inputs. |

**File integrity.** Show scoped `blob-sha256` attempts with recorded outcomes only. The original path and expected digest are unavailable as separate stored fields. Direct the developer to `verify-test` with the original parameters for a current assessment. Never guess them or combine distinct definitions into one pass.

**Software behavior.** Only `synthetic-clamp` has a built-in behavioral check. Label its fixture scope. A real project without applicable behavioral evidence needs a separately recorded release test. The summary must never execute test code or infer behavior from file hashes.

**Human review.** Deduplicate by review ID and use recorded order for the exact pair. Require an explicit link to a selected run. Show the latest disposition, linked run coverage and cited attempt IDs. Flag missing review, changes requested, rejection, and absent or superseded supporting attempts separately. Keep decisions independent of test outcomes. No score, automatic sign-off or “safe to ship” badge.

## Implementation budget

| Time | Work |
|---|---|
| 30 min | Add selector validation and resolution in `aibb/cli.py`. Document opt-in use in README. |
| 90 min | Compute the summary from the same in-memory SQLite snapshot in `aibb/dashboard.py` using a small helper. Reuse the committed-input and definition logic in `aibb/verification.py` with execution disabled. Scope lookup to selected runs before ranking attempts. Do not reuse the global stale fallback or database-wide review status as evidence of a related change. Keep existing unscoped lookup semantics unchanged. |
| 45 min | Render escaped HTML and pass the same object to `aibb/pack.py`. Preserve current privacy flags, pack inventory, verifier and version. No selection means no additional fields or markup. No database migration, new dependencies or capture changes. |
| 90 min | Add table-driven synthetic tests in `tests/test_release_summary.py` and focused dashboard and pack integration checks. |
| 15 min | Run focused tests and full unittest discovery, inspect the synthetic output and record the tested revision or working-tree fingerprint and any failures. |

## Acceptance checks

- Select a historical target while HEAD moves. Cover invalid selection, no linked run, two runs for one pair, deduplicated review and a different base for the same target.
- Verify an exact pass, newer failure or interruption, changed definition or input, explicit previous target and unrelated database activity. Check that an older pass never masks the later result.
- Confirm that file integrity alone leaves behavior unverified or missing. Preserve separate synthetic and imported scope. An approval without a cited test must not manufacture a test result.
- Compare HTML and JSON on the same synthetic snapshot. Check seeded private markers, escaping, deterministic repeat exports, existing pack verification and unchanged output without selectors.

The planned feature adds a read-only assessment. Release automation, external test ingestion, automatic matching of rewritten commits and selective disclosure of individual runs are separate work.
