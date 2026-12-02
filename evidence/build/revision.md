# Git revision integration · December 2, 2026

**Observed automated verification using disposable synthetic Git repositories.** The CLI explicitly links an existing run to developer-selected base and target commits. Git resolves both to full object IDs. The record also includes the HEAD, dirty flag and time observed at association. The dirty flag describes the current worktree, separately from the selected commits. An identical pair is idempotent and a conflicting pair is rejected. Moving HEAD preserves the saved pair and original observation. No authorship is inferred.

`python3 -B -m unittest discover -v` passed all 17 tests in 2.091 seconds with Git 2.51.0. Four revision tests covered CLI resolution of refs and abbreviated IDs, rejection of invalid and ambiguous revisions and unknown runs, clean and dirty worktrees, history retention, duplicate and conflicting requests, and migration of a version-one store with an existing run and event. Seeded repository paths, filenames, contents and remote URL text were absent from readback or CLI output where applicable and absent from the SQLite fixture files. The dedicated temporary parent was verified empty after testing. [Test definitions](../../tests/test_revision.py)

**Tested input.** Uncommitted changes based on `a296a9053e4647aa5cd5b8a3820e0ed4e7f3a831`, with the following exact code and test files.

```text
66be1b24d2f01c0b43215634dfbf5afb62a5d5b1640939d49293472ccbbff03c  aibb/cli.py
ba3036b8d374c3531cbe125cd2aa230046f84514c30794209ea23b5a5c2d63e8  aibb/revision.py
2cd87766a16870334efd2ffb6d12d0da8686a9e4f14e6cd45cfc95800337005d  aibb/store.py
a9b5b433d329bd9de27fee207be84d1c2c4ec79378aadeb31cb9d96506a99871  tests/test_revision.py
```

**Scope.** One immutable association per run in the approved single-project store. The dirty flag is a point-in-time summary and excludes ignored files and edits internal to submodules. The module requires a local worktree root with a resolvable HEAD. Independent revision testing and human review remain future modules. Safe live capture remains an unresolved mandatory release gate.

## Developer verification · December 2, 2026

- **Manual checks, developer-reported.** The CLI command was registered and a disposable synthetic Git repository was created. The CLI resolved the full immutable base and target hashes, explicitly associated them with a run, and detected clean and dirty worktrees.
- **History checks, developer-reported.** Duplicate association created no second record. Moving HEAD preserved the historical association. A conflicting request was rejected and the original target remained unchanged.
- **Automated suite and cleanup, developer-reported.** All 17 tests passed in 1.785 seconds and the temporary fixture was removed. Independent fingerprints for the developer's execution were unavailable.

The selected commits express the developer's association. Git does not establish Codex authorship. These fixtures provide no live capture evidence.
