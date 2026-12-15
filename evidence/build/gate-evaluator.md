# Release gate evaluator and CLI · Milestone 2

**December 14, 2026 · Asia/Kolkata · Plan, Build and Test**

## Authorization and baseline

The developer accepted [Milestone 1](gate-foundation.md) and independently confirmed 17/17 focused tests, all eight expected files, the exact application, script and test fingerprint and Git whitespace validation. The previous 116/116 full result was Codex-observed. The initial clean checkout at `2d8a556aa9c9b5c9d20319af2ed98b62e96ebe01` reproduced the foundation's 37-file fingerprint. The developer selected **GPT-6.3-Astra / High** for Milestone 2. Effective runtime model and effort are unknown.

The developer authorized structured evaluation, CLI output, read-only evidence access and a boundary for future fresh verification. No verifier launch from the gate, policy enrollment, external report input, hooks, skills, automated import, dashboard change or release action was authorized.

## Implemented behavior

- The [CLI](../../aibb/cli.py) requires one explicit base, target and policy. The [preflight](../../aibb/check.py) validates the policy and candidate before inspecting the checkout. It compares observed HEAD with the pinned target and reports staged, unstaged and untracked counts independently. A changed checkout leaves committed records intact.
- [Read-only storage](../../aibb/store.py) checks owner-only permissions and regular file identity, rejects missing or unsupported storage and uses SQLite read-only URI mode, query-only mode and a read transaction. It checks the schema version, required tables, basic database integrity and foreign keys. WAL is unsupported because SQLite can create shared memory files even on a read-only connection. The gate never calls the initializing or migrating opener.
- [Release classification](../../aibb/release.py) is shared with the dashboard. The [review reader](../../aibb/review.py) omits reasons for preflight. Only exact-pair run IDs, structured decisions, links and check classifications are needed. No thread access is involved.
- The evaluator uses fixed reason codes and actions. It reports separate file integrity, synthetic behavior, interactive link, human review and repository regression fields. Neither presentation contains private paths, raw policy content, excerpts, reasons, session identifiers, commands or tool payloads. Full commit IDs and the policy digest are intentional. See the [usage guide](../../README.md#check-release-prerequisites).

## Decisions and boundaries

The following conservative interpretations of v1 are implementation choices. The latest exact-pair decision must approve all associated runs. An unlinked or cross-pair latest decision blocks fallback to earlier approval. A newer rejection or change request supersedes an older approval. A partial approval blocks. Citations are optional. If supplied, missing or superseded citations block pending reassessment, including a changed synthetic test definition. Approval alone never satisfies the repository verification requirement.

When required, at least one exact-pair run must have imported-interactive provenance with a matching stored turn and session. This rule checks linkage only. It does not establish success, command effects or authorship. An unrelated run or synthetic replay cannot meet it. The absence of a check for the built-in synthetic fixture does not block a real project by itself.

Findings follow checkout, import, review and verification order. Interruption (130) outranks incomplete evaluation (2), which outranks known blockers (1). For example, a dirty checkout with unreadable evidence returns 2. With readable evidence, a dirty checkout blocks and skips verification. Invalid selections stop dependent evaluation. No costly verification occurs if preflight fails.

A clean preflight returns `regression_pending` with exit 2 and repository regression marked `not_run`. The production boundary always reports this outcome when reached. Only tests replace it with controlled results. The successful contract requires a matching candidate target, explicitly confirmed consistency and matching approved policy identity. No CLI override or stored result can supply those conditions. A future exit 0 will indicate satisfaction of configured checks only.

## Milestone 3 handoff

Use the [approved policy identity design](../../docs/plan/competition-mvp.md#release-gate) before enabling PASS. The digest printed by this CLI is a consistency identifier. A separate, explicit developer-controlled enrollment outside the checkout must bind the reviewed policy to the trusted project and evidence store. Reject missing, mismatched or changed enrollment. Run the fixed trusted verifier once per eligible invocation against the full target, validate its execution and output, then recheck candidate, working tree, index, policy and relevant evidence including review and attempt identities. Current observations are a snapshot, without an atomic lock across Git and SQLite. Local storage validation cannot authenticate a database copied by its owner.

## Verification

Codex used disposable synthetic repositories and recorder stores, including fabricated imported-turn fixtures. The cases exercise launch of the actual CLI, stable output and privacy, exact pair and approval rules, amended candidates, read-only storage, policy errors, multiple findings, interruption and the future verifier contract. Temporary fixture cleanup runs through the test harness. No private session or dogfood data was read.

```bash
python3 -B -m unittest tests.test_gate_check tests.test_gate_foundation tests.test_review tests.test_release_summary
python3 -B -m unittest discover
git ls-files -z --cached --others --exclude-standard -- aibb scripts tests |
  LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
```

The ordered 39-file checksum list including untracked source and test additions has SHA-256 `06b89e3d64473f03ecfeae18302680d2ddb21cf79389a987f8839a50c6f43485`. No independently trusted reference was available for this new snapshot.

| Observed check | Result |
|---|---|
| Initial evaluator tests | 16/16 passed. Added cross-pair citation and storage diagnostics cases before final verification. |
| Final focused selection | 60/60 passed in 40.345 seconds. |
| Complete discovery | 134/134 passed in 61.339 seconds. All 116 baseline scenarios retained plus 18 new tests. |
| Production CLI with a clean approved synthetic candidate and required import link | Exit 2, `regression_pending`, unchanged output on repeat. |
| Production CLI with staged, unstaged and untracked changes and no review | Exit 1 with all four reasons. No verification attempted. |
| Missing selectors | Exit 2, `invalid_arguments`. |

These results concern the uncommitted working tree. Independent developer verification of Milestone 2, fresh candidate verification and release approval remain pending.
