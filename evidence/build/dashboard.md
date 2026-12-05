# Module 8A · Browser dashboard · December 5, 2026

The Python CLI generates a self-contained HTML snapshot from the Module 7 change reports, run records and existing verification logic. The browser's timeline selects a run by URL fragment. Requests and committed patches appear side by side on wide displays and stack on narrow displays. Patch lines retain their Git markers and use distinct colors for additions and removals. The summary counts runs, distinct target revisions, attempts and review records from SQLite.

- The selected target and base show full commit IDs. A separate label compares the selected target with repository HEAD at export time. The committed patch and verification history remain tied to the stored revisions.
- Software behavioral applicability uses the same current-definition and committed-input check as `verify-test`, with execution disabled. It can show missing, stale, incomplete, failed or unverified evidence. A pass at an earlier target applies to that scope only. The attempted outcome, exact target, definition fingerprint and input fingerprint remain visible independently.
- File integrity attempts retain their recorded results. Applicability for those attempts requires the original input path and expected digest, which the database does not store as separate fields. Use `verify-test` with those parameters to resolve current applicability. Recorder regression tests are tracked in Build documentation outside the run database.
- Runs are synthetic. Requests and review decisions are developer-confirmed records. The demo supplies synthetic review decisions and reasons. The dashboard attributes no authorship.
- Default export omits approved request text, diffs and review reasons. `--include-sensitive` explicitly approves those fields for this HTML file. New files are owner-only and an existing destination is rejected. Stored text is escaped, control characters are displayed inertly, and the page policy restricts scripts to the fixed in-page script. The HTML has no network dependencies. Revision and attempt identifiers remain present in the default export.

## Demonstration

From the project root, run `bash scripts/dashboard-demo.sh` and open the printed HTML path in a browser. The script runs the Module 7 synthetic clamp workflow on disposable Git commits, records approved requests, runs the behavioral check and records the linked reviews. It generates the page with HEAD at C and with a dirty working-tree file, then cleans up the temporary repository and database. The generated HTML remains in its separate private temporary directory.

The dashboard is a point-in-time snapshot. Generate a new file to reflect later evidence. A repository is required to check software behavioral applicability and recover the committed patches. Genuine Codex capture remains an unresolved release gate. The developer's targets are December 8 for the browser dashboard, December 14 for the working MVP and December 26 for final submission.

[Module 7 change reports](change.md) · [CLI usage](../../README.md)

## Observed Build verification

On December 5, 2026, the assistant ran `python3 -B -m unittest discover -v` on the dashboard working tree based on `17c1a9b57d48424d596adba3bda640b4b52c3d55`. All 39 tests passed in 14.780 seconds, including three dashboard tests covering empty state, sensitive-content redaction and escaping, file permissions and the A/B/C fixture workflow.

The assistant generated `/tmp/tmp.mJEsLPnTvQ/dashboard.html` and opened the file in headless Chrome at a requested width of 430 pixels. The browser selected B from the URL fragment, exposed its failed assertion and changes-requested review, and retained A and C as selectable panels. The rendered DOM contained each approved request, matching tested and target commits, and both patch highlight classes. The dirty worktree marker was absent. The snapshot directory and file had modes 0700 and 0600 respectively.

| Synthetic revision | Target | Behavioral outcome | Review |
|---|---|---|---|
| A | `0c346673b7ae70b7ace28ea534f9753ca3b98dcb` | Passed | Approved |
| B | `36ee3651e5ce3a8f4cb62db0cb3ef1334f09b56a` | Assertion failed | Changes requested |
| C | `866b9d869382e1946f55e08d41d7bf787fd5f1b3` | Passed | Approved |

## Developer-confirmed browser review

The developer independently opened the generated dashboard in Google Chrome and Firefox. Chrome displayed the development timeline, approved request, committed patch, verification details and human review. Firefox initially could not access the file in the system temporary directory. It opened the dashboard after the developer copied the HTML into their home directory. The README documents how to generate the demo directly under a private home-directory folder without changing browser settings.

## Final scoped verification

The assistant reran the complete regression suite. All 39 tests passed in 23.758 seconds, including fresh SQLite initialization, migration from schema versions 1 through 4, default redaction and injection protection. A freshly generated demo passed headless Chrome checks for timeline selection, matching tested revisions, linked review attempts and committed patch highlights.
