# AI Black Box

AI Black Box is a local-first recorder in development for tracing a Codex-assisted change from request to release. The MVP will connect opt-in Codex execution evidence, Git revisions, test results, and human review in an offline Evidence Pack.

Plan is complete. The initial Build CLI stores **synthetic** runs in an owner-only SQLite state directory. Safe live capture remains the highest-priority unresolved Build task and a mandatory release gate.

From the project root with Python 3.10 on Linux, run:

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
- [Approved architecture and implementation sequence](docs/plan/mvp.md)
- [MVP scope and acceptance criteria](docs/research/day-03-validation-report.md)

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

## Portable Evidence Pack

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
