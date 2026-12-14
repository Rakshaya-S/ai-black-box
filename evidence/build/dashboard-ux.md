# Dashboard usability review and redesign

**December 14, 2026 · Asia/Kolkata · Plan, Build, Test and Review**

## Developer feedback and approval

The developer reported generating and inspecting a genuine summary with five imported interactive runs. The developer understands the product concept but finds the existing dashboard confusing and difficult to interpret. Too many identifiers, verification terms and detailed activity records compete with the main findings. This is a developer self-evaluation. No private history or dogfood artifacts were opened for this work.

The developer approved the proposed 5–8 hour presentation redesign, covering P0 and P1 with small comprehension improvements only. This estimate is a planning figure. Developer-selected configuration for this work was **GPT-6.3-Astra / High**. Effective model and reasoning effort are unknown. See the [decision register](../plan/model-decisions.md).

## Approved plan and implementation

The first screen should explain the selected change and immediate action. A reader should be able to find the request, committed changes, verification, human decision, evidence gaps and next steps without interpreting technical identifiers.

| Reader question | Presentation decision |
|---|---|
| What was requested? | Show the first approved excerpt with its run when disclosure is enabled. Keep additional requests attributable and distinguish absent requests from excluded text. |
| What changed? | Pair the request with the selected Git comparison. Use only exported committed file statistics and patch data. Codex-reported file aliases stay in activity. |
| What was verified? | Separate the synthetic fixture result and historical file checks. Repository release regressions are recorded separately. A digest match cannot establish behavior or current integrity. |
| What did the reviewer decide? | Show the latest linked decision, run coverage and citation concerns. Keep reasons subject to export approval. A changed test definition alone can mark a cited attempt superseded. |
| What is missing? | Show missing, incomplete, interrupted, unverified and stale findings in context. Identify unrelated runs separately. Retain explicit prior evidence for inspection. |
| What should I do next? | Feature one action and list the rest once. The renderer prioritizes existing gap messages and retains unfamiliar messages. If the underlying wording changes, recheck presentation order. |

The [renderer](../../aibb/dashboard.py) and [offline template](../../aibb/dashboard.html) use a dark layout with mint controls. Full IDs, recorded attempts, metadata, command items and diffs expand on demand. Counts remain visible. The selected summary uses the exact pair, while the timeline retains the broader target lookup. The timeline initially shows a linked run when available and still accepts direct run links. Without a selection only the timeline appears. No selection, verification, review classification, capture, storage or JSON schema changes were made.

## Observed verification

**Tested input** — Uncommitted working tree based on `e1f54d35f1160af8f50f750c762c71f15c273fd7`, Python 3.10.12. The developer separately reported 87/87 on that committed baseline. The results below apply to the redesigned working tree only. SHA-256 of the ordered checksum list of 34 tracked application, test and script files was `444ed709cbec8b4249804e4a0a78b6941ad33b220ec98f234ceedb41051ce683`. Reproduce from the project root with GNU tools.

```bash
git ls-files -z -- aibb tests scripts | xargs -0 sha256sum | sha256sum
python3 -B -m unittest -v tests.test_dashboard tests.test_release_summary
python3 -B -m unittest discover -v
git diff --check
```

- **Focused** — 22/22 passed. [Dashboard tests](../../tests/test_dashboard.py) and [release summary tests](../../tests/test_release_summary.py) add seven scenarios covering the offline script hash, redacted demo, linked content, missing evidence, a sole outdated citation, mixed command counts and collapsed identifiers.
- **Full** — 94/94 passed, including the original 87 scenarios and all four named privacy tests. Pack inventory tests rejected changed, missing, extra and symlinked files.
- **Additional synthetic export comparison** — Generated two packs per consent mode from one selected fixture with seeded request, file and review content. All four files matched byte for byte within each mode. The default pack contained zero canary occurrences. Approved HTML escaped the supplied markup. Neither mode included the marker in the summary JSON object. A separately generated redacted demo pack passed local verification. No independent trusted digest was available to authenticate origin.
- **Browser** — Inspected synthetic release, default privacy and timeline-only HTML using headless Chrome and a disposable profile. Checked 1440, 1024, 768, 720, 390 and 320 CSS pixels. All three opened with disclosures closed. No page-level horizontal overflow was measured with details closed or expanded. The selected example opened Run 02 and the timeline-only example opened Run 01. Switching runs worked. Enter and Space expanded the first focused disclosure at 320 pixels. Desktop and mobile screenshots were visually inspected.
- **Inspection limitations and retries** — The first Chrome launch was blocked by the workspace sandbox. A permitted isolated launch retained Chrome's sandbox. The first width assertion counted scrollbar space, so the corrected check compared document scroll width with usable client width. A raw key-down probe did not open the control. A focused complete Enter event and a separate Space press succeeded. These observations cover synthetic browser behavior only.

## Synthetic replay and cleanup

```bash
bash scripts/dashboard-demo.sh --release
bash scripts/dashboard-demo.sh --release --redacted
bash scripts/dashboard-demo.sh
pack_path=$(bash scripts/dashboard-demo.sh --release --redacted --pack) &&
  python3 -B -m aibb verify-pack "$pack_path"
```

Each demo prints a new output path and removes its temporary Git and recorder fixture. The first example intentionally has a failed behavior test, a previous file match and changes requested. The second withholds request text, patches and review reasons. The third has no selected release. Synthetic HTML previews and 1440/390 screenshots remain outside the repository for developer inspection. The disposable inspection profile and scratch files were removed. No private export is part of these artifacts.

## Review status before the refinement

Developer acceptance was pending at this stage. See the final review below. The proposed 30-second overview target, independent three-minute reader comparison in the [MVP plan](../../docs/plan/competition-mvp.md), physical-device checks and disclosure review remain unverified. No exact-revision release verification of these uncommitted changes or human release decision is claimed.

## Plain-language overview follow-up · December 14, 2026

**Developer self-evaluation of the first redesign.** The developer found the visual design and hierarchy acceptable and correctly understood the requested change. Seeing both passing and failing verification attempts was confusing. The developer could not confidently identify the next action and suggested that a concise plain-language overview might help.

**Developer-authorized refinement.** The existing next-step banner now explains the selected behavior result, distinguishes previous attempts and file comparisons, and states the linked review decision. When a failed test coincides with requested changes, one instruction covers fixing the issue, addressing feedback, retesting and requesting review. Other gaps remain available. Fixed text derives from the existing assessment. No private content, generative summarization or backend classification changes are involved. The developer selected **GPT-6.3-Astra / Medium** for this follow-up. Effective runtime model and effort remain unknown.

**Test input.** The uncommitted application, scripts and tests on the same baseline now have ordered checksum-list fingerprint `a937ae99db0674fa325e99316b175ac7f547cadf8ae4fea08d78afa553b4bc83` using the command above. The earlier fingerprint and browser checks describe the first redesign. The updated preview was generated using `bash scripts/dashboard-demo.sh --release` and its banner HTML inspected. Developer evaluation was pending at the time of generation.

**Observed checks.** The same focused and discovery commands above passed 25/25 and 97/97 respectively, including all 94 previous cases and three new banner tests. They cover a prior pass with current failure and requested changes, approval alongside missing or inconclusive behavior evidence, and passing behavior alongside a file mismatch and rejection. Privacy and deterministic export regression cases passed. Whitespace validation passed.

## Final focused review · December 14, 2026

**Developer-confirmed verification.** The developer reported 97/97 regression tests passed in 47.665 seconds and `git diff --check` passed. After initially struggling with mixed verification outcomes, the developer visually inspected and accepted the refined synthetic release dashboard. The developer also inspected the default privacy-safe dashboard and confirmed that request text, committed diff and reviewer reason were omitted while verification outcomes, review decisions and recommended actions remained visible. This is personal UI acceptance. Formal timed comprehension measurement and independent external reader evaluation remain pending. No release sign-off is implied.

**Review scope and configuration.** Codex reviewed nine files against `e1f54d35f1160af8f50f750c762c71f15c273fd7`, including this untracked record. The developer selected **GPT-6.3-Astra / Medium** for the review. Effective model and reasoning effort are unknown. Only evidence documentation changed during review.

**Observed checks.** The 34 tracked application, test and script files matched the refinement fingerprint `a937ae99db0674fa325e99316b175ac7f547cadf8ae4fea08d78afa553b4bc83`. No separate developer-run fingerprint was supplied, so this establishes equality with the recorded working-tree snapshot only. All 87 baseline test methods matched by qualified name and Python syntax tree and remained discoverable alongside ten additions. The full suite was not rerun. The following focused selection passed 21/21.

```bash
python3 -B -m unittest -v \
  tests.test_dashboard.DashboardTests.test_offline_timeline_script_matches_content_security_policy \
  tests.test_release_summary.ReleaseTests \
  tests.test_pack.PackTests.test_default_and_approved_exports_are_reproducible
```

**Conditional pass.** No blocking finding. The selected assessment retains exact revision-pair scoping and separate file, synthetic behavior and human review results. The timeline retains its explicitly broader target lookup. Focused checks covered changed definitions, unrelated runs, stale evidence, privacy markers across complete HTML including collapsed content, approved escaping, offline script policy, timeline-only compatibility and repeat pack bytes. The local checks do not authenticate origin.

**Non-blocking follow-up.** A disposable synthetic file check passed and an identical retry was interrupted. The assessment marked the pass superseded and the retry incomplete. The overview still mentioned the earlier match because it considers all recorded passes, while the file card and retry guidance correctly reflected the incomplete result. Prefer the latest attempt per definition in that sentence and add a regression case before final release. The gap ordering and removal of duplicate recommendations also depend on English message prefixes. Recheck these when changing gap wording. No application or test change was made for either observation.

## Finding 1 correction · December 14, 2026

**Developer decision.** The developer requested a focused correction because distinguishing current and superseded evidence is central to the product. Developer-selected configuration was GPT-6.3-Astra / Medium. Effective runtime model and reasoning effort remain unknown.

**Implementation.** The overview and integrity card share a count of outcomes for attempts the existing assessment marks as non-superseded, one per file check definition. A mismatch, incomplete check or unverified result takes precedence over a match in the overview. Historical file attempts remain available with their original outcomes. File checks still cannot establish current integrity or software behavior. No backend, schema, privacy, recommendation or visual change was made.

**Regression cases.** A synthetic match followed by an interrupted retry now shows an unfinished check in the overview and card. The original match remains marked superseded in history. A second case exercises simulated mismatch, runner error and signal outcomes, then verifies that a successful retry for one definition does not obscure a mismatch for another. Finding 2 remains open as a non-blocking limitation of English message prefix matching.

**Observed working-tree verification.** Finding 1 resolved. On the same baseline, the ordered checksum-list fingerprint for the 34 tracked application, script and test files was `52e853ae49a76dee7b3a9418953adf337b3c0d7d4aad333e0e1c68ec7f69ba94`. The focused command `python3 -B -m unittest tests.test_dashboard tests.test_release_summary` passed 27/27 in 31.002 seconds. Full discovery via `python3 -B -m unittest discover` passed 99/99 in 64.344 seconds, including all 97 earlier scenarios. Whitespace validation passed. These are Codex-observed results for the correction. Developer acceptance recorded above applies to the preceding UI. Exact-revision verification of the eventual commit remains pending.
