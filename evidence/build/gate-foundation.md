# Release gate foundation

**December 14, 2026 · Asia/Kolkata · Plan, Build and Test**

## Developer authorization

The developer approved the [competition release gate direction](../../docs/plan/competition-mvp.md#release-gate) and authorized only candidate selection, Git observations, minimal policy validation and fingerprinting, tests and project records for this milestone. The developer selected **GPT-6.3-Astra / High**. Effective runtime model and effort are unknown. See the [decision register](../plan/model-decisions.md).

The developer moved feature freeze to December 22 and retained December 26 for internal submission. Use documented developer self-evaluation and timed workflows. Independent human validation is unavailable. No new timing claim about developer performance is made here.

## Implementation decisions

The following are implementation choices for the first version. The exact policy fields and supported selector syntax were not separately prescribed.

- [Candidate selection](../../aibb/gate.py) reuses the existing isolated Git commands, worktree-root validation and commit-pair resolver. Supply a full lowercase base commit ID and either a full target commit ID or literal `HEAD`. The result pins two distinct full commit IDs. The target must match HEAD. Abbreviations, branch names, tag objects, trees, missing objects and a moving HEAD are rejected. The caller supplies the intended base. No ancestry, review, authorship or verification is inferred.
- Checkout inspection returns HEAD and separate staged, unstaged and non-ignored untracked path counts. One path can count in both tracked columns. Renames count as deletion plus addition. NUL-delimited output keeps paths out of returned observations. Detached and linked checkouts with a resolved HEAD are supported. A dirty checkout does not modify evidence for committed inputs.
- Invalid roots, unavailable HEAD, alternate Git environment selection, operation markers, locked or unavailable indexes, conflicts, sparse checkout, skip-worktree or assume-unchanged entries and indexed submodules are rejected. HEAD and index metadata are checked for changes during inspection. Errors use fixed codes. No database is opened by these functions.
- [Policy loading](../../aibb/policy.py) requires a regular UTF-8 JSON file of at most 8192 bytes. It rejects a symlink at the file itself, duplicate keys, missing or unknown fields, unsupported versions, non-boolean rules and disabled mandatory checks. It never writes a default file. The complete policy is serialized with sorted keys and compact separators, then hashed with SHA-256. Whitespace and key order do not change the digest. The digest is an identity for comparison, not evidence of approval.
- All six fields below must be explicit. The first five must be true. Only the requirement for a linked interactive run is configurable in v1. Setting it false does not disable repository regression or human approval. The policy contains no command, path or candidate selector. This is an example only. No policy has been installed.

```json
{
  "schema_version": 1,
  "requirements": {
    "clean_worktree": true,
    "clean_index": true,
    "block_untracked": true,
    "repository_regression": true,
    "human_approval": true,
    "linked_interactive_run": true
  }
}
```

## Observed verification

Codex ran [synthetic foundation tests](../../tests/test_gate_foundation.py) and full discovery on the uncommitted working tree based on `22f46615b45e7db58bc6aff89f648a103e6a68e5`, Python 3.10.12 and Git 2.51.0. All original application, script and test files were unchanged. The fingerprint below includes the three new code and test files even before staging.

```bash
python3 -B -m unittest -v tests.test_gate_foundation
python3 -B -m unittest discover
git ls-files -z --cached --others --exclude-standard -- aibb scripts tests |
  LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
```

| Check | Observed outcome |
|---|---|
| Initial focused run | 14 passed and one fixture setup error. Git refused to amend a deliberately empty synthetic commit without explicit permission for an empty commit. |
| Fixture correction | Allowed the empty amendment in the disposable fixture. All 15 then passed. Added checks for historical verification preservation and linked worktrees. |
| Final focused run | 17/17 passed in 1.236 seconds. |
| Full discovery | 116/116 passed in 54.645 seconds, including the original 99 regression scenarios. |
| Ordered checksum-list fingerprint | 37 files, `f37775a9f3ba2d3296692419762994b61f43da761aadcc3d04547ccf14754c11`. No independently trusted reference supplied. |

The historical-evidence test recorded a committed file match in a disposable store, modified the working file and observed one unstaged change. The committed check remained passed with the same attempt and unchanged run record. Another test confirmed that staging and then editing the same path produced both counts without changing the index bytes. Fixtures used temporary directories with cleanup. No private thread or dogfood artifact was used.

## Limits and handoff

These are point-in-time observations in a trusted local repository. The checks do not lock the checkout, detect every concurrent write, inspect ignored contents or authenticate a policy. Git status follows repository ignore rules. Selection and inspection are separate. The future evaluator must compare the pinned target with the observations and repeat consistency checks after verification. A fingerprint must be compared against an approved reference to detect an unintended policy change.

No `aibb check` CLI, gate verdict, regression adapter, human approval enforcement, read-only evidence database integration, skill or hook was implemented. The test results are working-tree regression evidence only. Exact-revision release verification and the release decision remain pending.
