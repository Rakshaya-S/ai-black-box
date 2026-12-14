#!/usr/bin/env bash
# Generate an offline dashboard or portable pack from disposable synthetic fixture evidence.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
release=()
if [[ ${1:-} == --release ]]; then
  release=(--release-base HEAD~2 --release-target HEAD~1)
  shift
fi
dashboard_flags=(--include-sensitive)
pack_flags=(--approve-sensitive-sharing)
if [[ ${1:-} == --redacted ]]; then
  dashboard_flags=()
  pack_flags=()
  shift
fi
if [[ $# -gt 0 && ( $# -ne 1 || $1 != --pack ) ]]; then
  printf 'Usage: bash scripts/dashboard-demo.sh [--release] [--redacted] [--pack]\n' >&2
  exit 2
fi
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
repo="$fixture/repo"
mkdir "$repo"
g() { env -i PATH="$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$repo" -c user.name=Fixture -c user.email=fixture@example.invalid "$@"; }
app() { python3 -B -m aibb --state-dir "$fixture/state" "$@"; }
g init -q --template=
g commit --allow-empty -qm baseline
for variant in a b c; do
  cp "tests/fixtures/clamp/$variant.py" "$repo/clamp.py"
  g add clamp.py
  g commit -qm "$variant"
  run=$(app start --stage build)
  if [[ $variant == a && ${#release[@]} -gt 0 ]]; then
    release+=(--prior-run "$run")
  fi
  app event "$run" 1 turn.completed >/dev/null
  app associate-revision "$run" --repo "$repo" --base HEAD~1 --target HEAD >/dev/null
  printf 'Clamp the value to 0 through 100.\n' | app record-request "$run" --approved-stdin >/dev/null
  code=0
  result=$(app run-test "$run" --repo "$repo" --check synthetic-clamp) || code=$?
  expected=passed decision=approved expected_code=0
  if [ "$variant" = b ]; then
    expected=failed decision=changes_requested expected_code=1
    if [[ ${#release[@]} -gt 0 ]]; then
      digest=$(python3 -B -c 'from aibb.behavior import REVIEWED_DIGESTS; print(REVIEWED_DIGESTS[1])')
      app run-test "$run" --repo "$repo" --check blob-sha256 --input clamp.py \
        --expected-sha256 "$digest" >/dev/null
    fi
  fi
  test "$code" -eq "$expected_code"
  attempt=$(python3 -c 'import json, sys
result = json.load(sys.stdin)
assert result["status"] == sys.argv[1], result
print(result["attempt_id"])' "$expected" <<< "$result")
  printf 'Synthetic fixture reviewed.\n' |
    app record-review --repo "$repo" --base HEAD~1 --target HEAD --run "$run" \
      --attempt "$attempt" --decision "$decision" --reason-stdin >/dev/null
done
printf 'dirty worktree content\n' > "$repo/clamp.py"
output=$(mktemp -d)
if [[ ${1:-} == --pack ]]; then
  app export-pack "${release[@]}" --repo "$repo" "${pack_flags[@]}" --output "$output/evidence-pack"
else
  app dashboard "${release[@]}" --repo "$repo" "${dashboard_flags[@]}" --output "$output/dashboard.html"
fi || {
  rmdir -- "$output"
  exit 1
}
