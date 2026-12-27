# AI Black Box

**Did the tests and the human review cover the exact change you’re about to ship?** A passing test on an earlier commit can hide a regression. Even a file that matches its recorded digest can behave incorrectly.

AI Black Box helps a solo developer review a Codex-assisted change locally. Link selected Codex turns to a Git revision pair, inspect the patch, and compare file integrity, behavior checks and human review side by side. Export an offline dashboard for another reader. Before release, use the separate [release gate](#check-release-prerequisites) to check the current candidate against an enrolled policy and fresh verification.

[How Codex helped build this project](evidence/submission.md) · [Development evidence](evidence/README.md) · [Agent instructions](AGENTS.md) · [Tests](tests/)

## Quick start

Use Linux with Python 3.10 (`python3`), Git, Bash and a browser. Clone the repository using its GitHub **Code → HTTPS** URL or extract the source archive. Open a terminal in the project root, alongside `aibb/`, `scripts/` and `tests/`. The demo runs from source with the Python standard library. It needs no package installation, Codex account, API key or personal chat history.

```bash
bash scripts/dashboard-demo.sh --release
```

Open the printed `dashboard.html` path in your browser. If your browser restricts temporary files, use the [home directory workaround](#browser-dashboard).

### What to look for

The script creates a disposable Git repository and synthetic records for a function that should keep values between 0 and 100.

1. Start with **Next step**. The selected middle revision matches its recorded file digest but fails the behavior check. Its patch handles the lower bound and misses the upper bound.
2. Expand the prior run. Its approval applies to the earlier revision. The middle revision received a request for changes.
3. Inspect the timeline for the final revision and its own passing check. The script deliberately dirties the checkout so you can distinguish committed evidence from local edits.

To generate a redacted copy and check its file inventory and hashes, run:

```bash
pack_path=$(bash scripts/dashboard-demo.sh --release --redacted --pack) &&
  python3 -B -m aibb verify-pack "$pack_path" &&
  printf 'Open %s/dashboard.html\n' "$pack_path"
```

The script removes its temporary repository and recorder state. The generated output stays available for inspection. The [portable application pack](#portable-evidence-pack) describes a change. The [competition evidence](evidence/submission.md) documents how the project was built.

## Scope and limitations

- The demo includes synthetic request text, patches and review reasons by default. Real exports omit these fields by default. Review any material before sharing.
- Personal capture requires [explicit import](#import-a-personal-interactive-codex-session) of one approved CLI or VS Code thread. The snapshot cannot establish complete activity or authorship. Automatic live capture remains unverified.
- A matching local manifest establishes consistency. Authenticating origin requires a separate trusted reference. A historical gate result can be supplied manually and cannot establish current readiness.
- Run verification only on trusted code. A gate PASS covers configured checks at that point in time. The developer decides whether to ship.

## Recorder and development tests

For a minimal synthetic event sequence followed by the repository test suite, run from the project root.

```sh
python3 -m aibb init
run_id=$(python3 -m aibb start --stage build)
python3 -m aibb event "$run_id" 1 thread.started --alias 1
python3 -m aibb event "$run_id" 2 turn.completed
python3 -m aibb show "$run_id"
python3 -m unittest discover -v
```

The default store is `.aibb/evidence.sqlite3`. Use `--state-dir DIRECTORY` before the subcommand to choose a private directory. Event ordinals start at 1. Reuse the same run ID and ordinals for replay. Each new `start` creates a distinct synthetic attempt. A stream stays incomplete until a terminal turn arrives. The stored state describes the stream. The process exit and independent checks belong to the future capture adapter.

- [Evidence Pack index](evidence/README.md)
- [Current MVP architecture, acceptance criteria and roadmap](docs/plan/competition-mvp.md)
- [December 13 project dogfood results and limits](evidence/build/dogfood.md)
- [Original December 2 plan](docs/plan/mvp.md) and [historical validation criteria](docs/research/day-03-validation-report.md)

## Check release prerequisites

Run the gate from a **separately reviewed, trusted copy** of AI Black Box on
Linux with Python 3.10, Git and Bash. Stay in that tool directory and pass the
absolute path of the candidate checkout with `--repo`. Use a trusted interpreter,
environment, home directory and Git configuration. Review the candidate code
before running it. The verifier executes its tests and application locally.
A temporary checkout isolates files from normal edits. It cannot contain
hostile code running as your user.

### Enroll a policy and verification definition

This is a separate developer decision. Use an existing private version 7
rollback-journal store. Supply all fields of the [v1 policy](evidence/build/gate-foundation.md#implementation-decisions).
Only the interactive link requirement is configurable. Keep the policy
outside the checkout or in ignored private state.

```bash
read -r -p 'Absolute candidate checkout path> ' repo
read -r -p 'Absolute recorder state directory> ' state
read -r -p 'Absolute policy path> ' policy
python3 -B - "$policy" <<'PY'
from aibb.policy import load_policy
import sys
rules = load_policy(sys.argv[1])
print("Enabled", *sorted(rules.requirements))
print("Canonical SHA-256", rules.fingerprint)
PY
```

Inspect the actual rules and compare the digest with your reviewed copy.
Separately review the test suite, worker, driver, demo and pack checks at a
known full commit in the selected repository. Only after accepting both
inputs, enter the approved values explicitly.

```bash
read -r -p 'Approved policy SHA-256> ' digest
read -r -p 'Full reviewed verification baseline ID> ' reviewed
python3 -B -m aibb --state-dir "$state" enroll-policy --repo "$repo" \
  --policy "$policy" --approve-policy-sha256 "$digest" --approve-revision "$reviewed"
```

Enrollment creates one private reference under `$HOME/.aibb-trust/` (directory
0700, file 0600). It binds the policy and verifier hashes to the canonical
checkout and database paths and local filesystem identities. No private paths
are written to the reference. A second enrollment refuses to overwrite it.
For an intentional rotation, identify the matching reference using the
[filename calculation](aibb/trust.py), move it to a separate private archive,
review the new requirements and explicitly enroll again. The check never
creates, repairs or replaces a reference. Protect the trusted tool and home
separately. A user able to rewrite these or the recorder database can also
forge local evidence.

The baseline pins the invoking driver, worker and demo to matching committed
bytes. The definition covers interpreter version, flags, timeout, worker digest
and committed modes and objects for scripts, tests, discovery hooks, Git
attributes and the pack CLI and verifier. Updates to those inputs require
renewed review and enrollment. Other application changes can reuse the same
definition. Every new target still requires its own human approval.

### Check a candidate

The latest decision must approve the full base and target pair and cover all
associated runs. Reassess missing or superseded citations. Citing attempts is
optional. A required interactive link establishes recorded provenance only.
Historical file checks and built-in synthetic behavior never satisfy repository
regression. Keep the recorder store private. To use the default `.aibb` under
the selected repository, omit `--state-dir` from both commands.

```bash
read -r -p 'Full base commit ID> ' base
read -r -p 'Full target commit ID or HEAD> ' target
python3 -B -m aibb --state-dir "$state" check --repo "$repo" \
  --base "$base" --target "$target" --policy "$policy" --json
```

Omit `--json` for human-readable output. The gate pins `HEAD` once and checks
the current checkout and recorded evidence before launching the fixed verifier.
Each eligible invocation runs fresh discovery and all four privacy checks
on the full detached target, generates a disposable synthetic pack, verifies
its manifest, requires the expected tamper rejection and confirms cleanup.
The gate validates the returned report and rechecks inputs and approval.
There is no cached pass, command option or supplied report.

| Exit | Meaning |
|---|---|
| 130 | INTERRUPTED · retry the complete check |
| 2 | INCOMPLETE · missing, changed or unreliable inputs, timeout or inconclusive verification |
| 1 | BLOCKED · known unmet requirement or confirmed check failure |
| 0 | PASS · configured requirements satisfied at check time (`passed` in JSON) |

The highest row present wins. A blocked preflight skips verification.
The result is a point-in-time observation across separate Git, filesystem and
SQLite reads. Even an unrelated recorder write may require a retry. Transient
changes reversed between observations and edits after the last read may escape
detection. A pass cannot guarantee correctness or authorize shipment.
See [Milestone 3 evidence](evidence/build/gate-verification.md).

## Verify a release revision

From the project root on Linux with Python 3.10, Bash and Git, select a
**trusted local commit**. For example, replay the Release Evidence Summary
baseline and keep the JSON report outside the project.

```sh
report=$(mktemp) &&
  python3 -I -B scripts/verify_release.py --revision 443800d >"$report"
```

The summary goes to stderr. Read the JSON with `cat "$report"` even on a
nonzero exit. Each invocation is a separate attempt. The driver and unittest
worker come from the invoking copy. **After committing the automation**, run
these commands on the intended candidate to confirm both scripts match it
and capture a fresh result.

```sh
candidate=$(git rev-parse --verify 'HEAD^{commit}') &&
  git ls-files --error-unmatch scripts/verify_release.py scripts/release_suite.py &&
  git diff --exit-code "$candidate" -- scripts/verify_release.py scripts/release_suite.py &&
  report=$(mktemp) &&
  python3 -I -B scripts/verify_release.py --revision "$candidate" >"$report"
```

The driver resolves the selector once, fetches just that commit into a
temporary repository, checks detached HEAD and cleanliness, then runs fixed
`unittest` discovery. It checks cleanliness again before generating a
synthetic release pack. Four named privacy tests must pass. The demo opts
into sharing synthetic content. The verifier checks the original pack and
requires a specific digest mismatch after changing its disposable README.
See the [original workflow evidence](evidence/automate/release-verification.md) and
[updated verification definition](evidence/build/gate-verification.md).

Exit 0 requires all checks and cleanup to pass. Exit 1 means a check failed
or the revision was invalid. Exit 2 means incomplete evidence or CLI misuse.
Handled interruptions exit 130. Review only trusted revisions because their
tests and demo execute locally. The temporary checkout and reduced environment
are **not a security sandbox**. A passing report covers
repository regressions and synthetic fixtures only. The developer still
decides whether to release.

## Import a personal interactive Codex session

From the project root, use Bash in the authenticated personal Ubuntu environment with
`CODEX_HOME` set to `$HOME/.codex-personal`. The importer checks the Linux x64 npm
installation and the interactive thread's recorded CLI version independently.
Each must be exactly `0.174.0` or `0.177.4`. Evidence retains the thread's recorded
version even when the installed version differs. The December 12 genuine CLI
fixture used 0.174.0. On December 13 the developer confirmed five genuine VS Code
turns imported using 0.177.4, repeat-import deduplication and Chrome inspection
of the exported dashboard. Public disclosure review of that pack is pending.
Use the UUID from the specific session you approve and its exact workspace directory.

Before requesting turns, the importer checks the thread ID, project directory,
recorded version and exact `source` value. Only `cli` and `vscode` are accepted.
The run source stays `imported_interactive`. The dashboard labels the reported
origin as CLI or VS Code. Both `show` and the portable pack's `evidence.json`
include `interactive_turn.session_source`.

Opening a version 6 store upgrades it to version 7. Older imports show an unknown
source (`null`) until a successful CLI re-import confirms it. Version 6 accepted
only CLI sessions. A conflicting source aborts the import without changing history.

Run `python3 -B -m unittest -v tests.test_session_import` from the project root
to verify the importer with synthetic inputs only.

The following commands document the December 12 disposable fixture check.
That workspace is no longer present. The commands require the original project
directory and its explicitly approved session UUID.

```bash
check_dir=$(mktemp -d)
fixture="/tmp/aibb-interactive-probe-$(id -u)/ai-black-box-fixture"
read -rsp 'Approved fixture session UUID: ' approved_id
printf '\n'
aibb_check() { python3 -B -m aibb --state-dir "$check_dir/state" "$@"; }
import_args=(import-session --session-id "$approved_id" --expected-project "$fixture" --stage test)
aibb_check "${import_args[@]}"
aibb_check "${import_args[@]}"
aibb_check dashboard --output "$check_dir/dashboard.html"
aibb_check export-pack --output "$check_dir/pack"
aibb_check verify-pack "$check_dir/pack"
printf 'Open %s/dashboard.html\n' "$check_dir"
python3 -B -m unittest discover -v
```

The first import of this fixture returns one completed run with result `added`.
The second returns `unchanged` and the same recorder run ID. Use `aibb_check show RUN_ID`
with that ID to see the normalized snapshot. The dashboard and pack show one file
update, a completed command with exit 0, and a failed command with exit 1.
The source is `imported_interactive`. Independent verification history stays empty
until a revision is linked and a separate check is recorded.

Each source turn receives its own recorder run. The stage is developer-supplied.
The importer reads private stdio and follows ascending pages. Only normalized command and
file-change items are saved. File aliases are local to a turn. Missing exit codes
and start times remain unknown. Re-import can extend an incomplete turn. Conflicting
history aborts the transaction. Imports have a two-minute read budget, an 8 MiB
response limit and a 64 MiB session transfer limit. App Server needs normal personal
runtime access for startup. A startup failure is returned to the caller.

[Fixture validation and source compatibility checks](evidence/build/session-import.md)

## Browser dashboard

Run the synthetic demonstration from the project root. It prints the path to a private, self-contained HTML file. Open that file in a browser.

```bash
bash scripts/dashboard-demo.sh
```

If your browser cannot open files under the system temporary directory, generate the demo in a private directory under your home directory. Open the printed HTML path from the browser's file picker.

```bash
demo_root=$(mktemp -d "$HOME/aibb-dashboard.XXXXXXXX") &&
  TMPDIR="$demo_root" bash scripts/dashboard-demo.sh
```

To generate a dashboard from an existing recorder store, use the following command. The parent directory must exist and the file must be new.

```bash
python3 -B -m aibb --state-dir .aibb dashboard --output .aibb/dashboard.html
```

Supply `--repo /path/to/personal-worktree` to check applicability against committed inputs. Add `--include-sensitive` only if you approve writing request excerpts, code diffs and review reasons to the HTML file. The demo opts in for synthetic fixtures. [Dashboard Build evidence](evidence/build/dashboard.md)

## Release Evidence Summary

Select the exact base and target for an offline assessment above the timeline.
Try the synthetic demo first. The middle revision has a recorded digest match,
a failing behavior check and a request for changes. Expand the prior run to see
the earlier approval. The final revision passed its own check.

Start with **Next step**, then compare the approved request and committed
changes. Read the three findings independently. Expand the revision pair for
full commit IDs and the file list for the patch. The review details identify
cited attempts. A citation can be outdated solely because the test definition
changed. Open the development timeline to inspect individual runs, reported
activity and attempt history.

Compare the approved synthetic example with a default privacy export using
`--redacted` on the demo script. Omitted text was excluded at export. Missing
evidence has no matching record in the indicated scope. The HTML cannot reveal
excluded content. The demo flag also works before `--pack`.
[Dashboard redesign and synthetic checks](evidence/build/dashboard-ux.md)

```bash
bash scripts/dashboard-demo.sh --release
bash scripts/dashboard-demo.sh --release --redacted
pack_path=$(bash scripts/dashboard-demo.sh --release --pack) &&
  python3 -B -m aibb verify-pack "$pack_path" &&
  printf 'Open %s/dashboard.html\n' "$pack_path"
```

For an existing store, enter the two Git revisions you intend to assess.
Run these commands at the project root. Both exports use the default privacy settings.

```bash
read -r -p 'Release base commit> ' base
read -r -p 'Release target commit> ' target
selection=(--repo . --release-base "$base" --release-target "$target")
out=$(mktemp -d)
python3 -B -m aibb --state-dir .aibb dashboard "${selection[@]}" --output "$out/dashboard.html"
python3 -B -m aibb --state-dir .aibb export-pack "${selection[@]}" --output "$out/pack"
python3 -B -m aibb verify-pack "$out/pack"
```

Both selectors and `--repo` are required together. Add `--prior-run ID` only
to identify a related run at a different target. Its checks and decisions stay
stale for this selection. Other runs remain outside the assessment. The timeline
and pack still include **all runs**. Without selectors there is no summary or
`release_summary` field in `evidence.json`.

The summary uses only runs linked to the exact pair. Expand linked runs for
request presence, Codex-reported activity and latest review coverage. An
applicable check can fail. The latest start in scope takes precedence even
when interrupted. The timeline retains its broader target-based lookup.
Use `verify-test` with the original file path and expected digest to reassess
historical file integrity. Behavioral checks cover reviewed synthetic clamp
fixtures only. Record real project tests separately. The developer decides
whether to release. [Implementation and test evidence](evidence/build/release-summary.md)

### Include a historical gate result

Use a trusted tool copy and an existing private v1 `check --json` file.
Set `state`, `repo`, `base`, `target`, `policy` and `report` to the store,
checkout, full commit IDs, matching policy and saved report. Keep output
outside the candidate. For a new authorized check, redirect its JSON to
a new private file and retain its exit status. A rerun is a new observation.

```bash
out=$(mktemp -d) &&
selection=(--repo "$repo" --release-base "$base" --release-target "$target"
           --gate-report "$report" --gate-policy "$policy") &&
python3 -B -m aibb --state-dir "$state" export-pack "${selection[@]}" --output "$out/pack" &&
python3 -B -m aibb verify-pack "$out/pack" &&
python3 -B -m aibb --state-dir "$state" dashboard "${selection[@]}" --output "$out/dashboard.html"
```

Both gate options are optional as a pair. The report must be a regular
file up to 64 KiB with a matching full candidate pair and canonical policy
digest. Early failures without this identity cannot be attached. The pack
adds only selected fields under `release_summary.gate`. Read the latest
stored review separately. Report validation and manifest consistency
cannot authenticate execution or enrollment. Export never runs the gate,
evaluates current readiness or replaces the next fresh check.

## Portable Evidence Pack

The developer [approved the dashboard change](evidence/build/dogfood.md) and
cited the passing committed-file integrity check. Built-in software behavior
checks cover reviewed synthetic fixtures only. Recorder regression
results are documented separately. See the [model and reasoning register](evidence/plan/model-decisions.md)
for developer-confirmed settings and their evidence sources.

Generate and verify a complete synthetic demo from the project root.

```bash
pack_path=$(bash scripts/dashboard-demo.sh --pack) &&
  python3 -B -m aibb verify-pack "$pack_path"
printf '%s\n' "$pack_path"
```

Open `dashboard.html` from the printed directory and read its `README.md` for reviewer instructions. If the browser cannot access system temporary files, set `TMPDIR` to a private directory under your home directory as shown in the dashboard instructions.

Export from your own recorder store into a new directory. The default omits request excerpts, patches and review reasons.

```bash
python3 -B -m aibb --state-dir .aibb export-pack --output .aibb/evidence-pack
python3 -B -m aibb verify-pack .aibb/evidence-pack
```

Supply `--repo /path/to/personal-worktree` to evaluate software behavioral applicability. Add `--approve-sensitive-sharing` only if you approve including request excerpts, committed patches and review reasons. The demo approves sharing its synthetic fixture content. Matching fingerprints establish file consistency with the manifest. Authenticity requires a separately trusted reference. [Portable pack Build evidence](evidence/build/pack.md)
