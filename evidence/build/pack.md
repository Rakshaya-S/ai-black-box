# Module 8B · Portable Evidence Pack · December 5, 2026

The `export-pack` CLI creates four files in a new owner-only directory. It takes a consistent SQLite snapshot in memory and prepares the existing change reports once. The dashboard and `evidence.json` use those same report objects and behavioral applicability results. The JSON includes lifecycle run IDs and states. Stages with no run are marked missing. A recorded run alone does not establish completion of its stage.

The default export omits request excerpts, code patches and review reasons. The explicit `--approve-sensitive-sharing` option includes those fields and requires a repository. Evidence retains run sources and developer-confirmed request and review provenance. Genuine Codex capture remains unavailable and AI authorship is not inferred. Git identifiers, input and definition fingerprints and normalized record metadata remain in the default export.

The same database snapshot and settings produce byte-identical files with the same exporter, check runtime and available Git objects. The pack excludes wall-clock export time and current HEAD. The generated README explains reviewer use and verification. A supplied repository that loses committed objects can change diff availability and behavioral applicability. File integrity applicability still requires the original check parameters. Recorder regression evidence remains in Build documentation outside the run database.

`verify-pack` checks a fixed inventory and streams SHA-256 checks of the three payload files against `manifest.json`. It checks neither authenticity nor origin. A party able to replace both a payload and the manifest can make their replacements match. The application pack is separate from the final competition submission Evidence Pack.

## Observed Build verification

The assistant ran the synthetic demo and generated `/tmp/tmp.0CTsmUhsIS/evidence-pack`. The original pack passed verification. The assistant appended a marker to `evidence.json` in a separate copy, and verification exited 1 with `fingerprint mismatch: evidence.json`. The original was retained for developer review. The HTML and JSON contained the approved synthetic request, exact tested revisions and linked review attempts. The dirty worktree marker was absent from HTML.

| Synthetic revision | Target | Behavioral outcome | Review |
|---|---|---|---|
| A | `4c3eb40f8c37ca0e4fc35c850762856e33128d98` | Passed | Approved |
| B | `c880da46c346dfdc0d77cd4e2f700f14f83d338f` | Assertion failed | Changes requested |
| C | `8f124b9bda4dfdc8ded6cf8a37addbd62c924889` | Passed | Approved |

[CLI and demo commands](../../README.md#portable-evidence-pack) · [Module 8A dashboard](dashboard.md)

Headless Chrome selected B from the URL fragment. The browser DOM matched the JSON on all three tested targets, attempt IDs, behavioral outcomes and review decisions. The complete regression suite passed all 42 tests in 27.779 seconds, including SQLite migration coverage and new tests for concurrent snapshot consistency, reproducible bytes, redaction, escaping, inventory checks and tamper detection.

## Independent developer verification · December 5, 2026

The developer independently generated the synthetic Evidence Pack and confirmed that all four required files were generated successfully. The original pack passed manifest consistency verification.

## Final scoped verification · December 5, 2026

The assistant ran the complete regression suite on the Module 8B working tree based on `9913b600a528c0a14a86d6e60ebc6277316d699a`. All 42 tests passed in 27.049 seconds. The suite covered default redaction, byte-for-byte reproducibility, HTML escaping, database compatibility and tampering detection.

The assistant generated a fresh synthetic pack at `/tmp/tmp.whMqT2wGVL/evidence-pack`. The original passed manifest verification. The HTML matched the JSON on all three approved requests, target revisions, verification outcomes and linked review attempts. Verification rejected a separate copy with modified `evidence.json`. Repository-local evidence fingerprints and Git whitespace checks passed.
