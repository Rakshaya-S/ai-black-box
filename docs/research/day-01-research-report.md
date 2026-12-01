# AI Black Box — Stage 1 research report

## 1. Executive summary

**Recommendation: Refine.** Build AI Black Box around one question a reviewer can actually answer from evidence: **“For this release, what was Codex asked to do, what changed, what was tested, and why did the developer accept it?”**

The verification problem is genuine. The proposed feature set overlaps substantially with existing tools. Entire already connects agent sessions to commits and follows changes from intent through review. Git AI already records AI-associated edits locally. A GitHub pull request already brings diffs, checks, and human review together. The promising contribution is a **small, offline-readable Codex Evidence Pack** that connects those records for one release, shows the source of each claim, and makes gaps visible. [Entire CLI](https://github.com/entireio/cli) · [Git AI](https://github.com/git-ai-project/git-ai) · [GitHub pull requests](https://docs.github.com/en/pull-requests/reference/pull-requests)

I would narrow the tagline for the submission to **“Trace a Codex-assisted change from request to release.”** The word *every* promises coverage beyond what an opt-in recorder can observe.

This assessment uses public sources. I did not inspect local files, sessions, credentials, or repositories, run experiments, install dependencies, or change project state. The deadline and rubric below come from your brief. I found a public challenge announcement but could not independently verify the detailed submission rules or cutoff time. [GeeksforGeeks announcement](https://www.t.me/s/geeksforgeeks_official)

## 2. Problem validation

**Verified finding.** In Stack Overflow’s 2025 survey, 46% of respondents to the accuracy question distrusted AI-tool output and 33% trusted it. A controlled study of 17 programmers also found that making execution results easier to inspect improved evaluation of AI suggestions on some tasks. These findings support a need for accessible verification evidence. Neither study measured demand for a development recorder. [Stack Overflow Developer Survey](https://survey.stackoverflow.co/2025/ai/) · [Ferdowsi et al., CHI 2024](https://www.cs.cornell.edu/~lerner/papers/leap_chi24.pdf)

**Product hypothesis.** Consider a developer who runs tests, edits the implementation during review, and ships the next day. The transcript may accurately say “tests passed” while the release contains a later edit. A timestamped timeline can faithfully reproduce both events and still mislead the reader. A recorder earns its place if it can say **“the recorded test passed on revision A; the release points to revision B.”** That remains useful after the competition.

**What needs validation.** The open question is how often that reconstruction costs a solo developer enough time to justify a new capture step. Compare the pack against a well-written PR or release note. Measure whether another person finds the correct tested revision faster, including when the correct answer is “there is no recorded test for this revision.”

## 3. Target users and use cases

| User | Realistic use case | What makes it valuable |
|---|---|---|
| Solo developer returning to a side project | Reopen last weekend’s change and recover the request, rejected option, and last verified revision. | Less time reconstructing decisions across short work sessions. |
| Maintainer reviewing a Codex-assisted contribution | Follow one change from a shareable prompt excerpt to a diff, test outcome, and human disposition. | The maintainer can identify what still needs review. |
| Challenge entrant and judge | Submit and inspect one project’s eight-stage development history without sharing an account or complete transcripts. | A judge can spot-check an artifact behind each major claim. |

The solo developer is the primary user. The judge is a valuable first reader. Enterprise compliance, employee monitoring, and developer productivity scoring would require a different trust model and evidence standard.

## 4. Competitor analysis

| Product or approach | What its primary source documents | Implication for AI Black Box |
|---|---|---|
| **Entire CLI** | Captures agent sessions alongside Git commits. Its Trails follow a change from intent to merge and surface evaluation findings. [Entire CLI](https://github.com/entireio/cli) | Closest competitor. A prompt timeline, commit links, and review findings are already available together. Compare the proposed export against an Entire-assisted review. |
| **Git AI** | An open-source, local CLI records line-level attribution using agent integrations and Git notes. Its team offering also connects AI activity with pull requests and review signals. [Git AI](https://github.com/git-ai-project/git-ai) | Local operation and cross-lifecycle linkage already exist. Reimplementing attribution would consume the month and invite claims beyond the available evidence. |
| **GitHub PR plus checks and a good template** | A PR presents discussion, reviews, commits, automated checks, and diffs. The author can add prompt context and model choices to its description. [GitHub documentation](https://docs.github.com/en/pull-requests/reference/pull-requests) | Strongest low-effort substitute. The recorder must save work or reveal a verification gap that a conscientious PR author could easily miss. |
| **Codex JSONL plus a handwritten journal** | Codex already emits machine-readable events. OpenAI demonstrates scoring command outcomes and turn completion from them. [Non-interactive mode](https://developers.openai.com/codex/noninteractive) · [OpenAI’s evaluation example](https://developers.openai.com/blog/eval-skills) | The raw material is available. A clearer review decision and a safer, smaller export are the reasons to build a product around it. |

These are documented capabilities from a targeted public review. I did not benchmark the products or establish that any competitor lacks a particular export feature.

## 5. Product differentiation

The strongest demonstration would be **AI Black Box recording a change to its own exporter**. For example, if a real review uncovers a privacy issue, a judge could open the original request, see the failing check, inspect the fix, identify the revision that passed, and read why the developer shipped it. A missed event would appear as a gap. This is a proposed demonstration, not an event that has occurred.

Three choices give that demonstration a distinct purpose:

- **Organize around the reviewer’s decision.** Start at the released revision and show which evidence applies to it. Offer the chronological timeline as a second view.
- **Identify the source beside each claim.** “Codex reported a file edit,” “the test runner exited 1,” and “the developer accepted the change” have different evidentiary weight.
- **Make selective disclosure practical.** Let another person inspect the release evidence offline using approved excerpts and revision references.

Dogfooding demonstrates usefulness and exposes friction. It cannot establish market demand or authenticate the developer’s own account of events. Originality here is plausible at the workflow and presentation level. A first-of-its-kind claim would be unsupported.

## 6. Technical feasibility

**Feasibility judgment:** Reliable correlation is achievable for a deliberately launched Codex run and an explicitly tested revision. Historical reconstruction across arbitrary chats, simultaneous edits, and later commits has substantially weaker evidence.

| Evidence | Documented basis or proposed collection method | Strongest defensible claim |
|---|---|---|
| Prompt | A launcher supplies the prompt to `codex exec`. Give the invocation a local run ID and save only an approved excerpt or a clearly labeled summary. [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive) | “This request was submitted in this run.” An excerpt covers only the disclosed text. The full model context can also include instructions and tool results. |
| Execution events | `codex exec --json` emits JSONL with thread, turn, item, failure, and error events. Documented item types include command executions and file changes. Associate the child process stream with the run ID and retain event order. [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive) | “Codex emitted this event during this invocation.” A lost terminal event leaves an incomplete run. A proposed edit and a completed edit must be distinguishable. |
| Model and reasoning effort | Codex documents model and effort configuration and overrides. Record explicit values supplied at launch, the CLI version, and the human’s reason for the choice. Keep a separate field for any value the runtime explicitly reports. [Codex configuration reference](https://developers.openai.com/codex/config-reference) | “The developer requested this model and effort.” Effective runtime values can remain unknown. Token usage, latency, answer quality, and today’s defaults cannot recover historical effort. |
| Git changes and commits | Record the starting revision and working-tree status. Compare selected immutable revisions for the final diff. Let the developer explicitly link the relevant run or runs to the reviewed change. [Git diff](https://git-scm.com/docs/git-diff) | “These revisions differ by this patch; the developer associated these runs with it.” Dirty files, shell writes, concurrent edits, squash, and rebase weaken automatic associations. |
| Test results | Run one named test command as a separate observed process on a known, clean revision. Save the revision, invocation, exit status, and selected report fields. Codex command events can provide supporting evidence. [OpenAI’s command-event evaluation example](https://developers.openai.com/blog/eval-skills) | “This command exited with this status on this revision.” Report case counts only when a supported test report supplies them. A zero exit with zero collected tests deserves an explicit indication where detectable. |
| Review, stage, release, automation | Have the developer record a decision and stage explicitly. Identify the release revision and record an actual automation execution with its outcome. | “The developer accepted this change for this reason,” or “this automation ran against this input.” A stage label, tag, or workflow definition alone establishes less. |

OpenAI also documents an App Server protocol with thread, turn, and item identifiers and richer lifecycle notifications. It is a credible route for a future interactive client. For December, one invocation per recorded run avoids taking on that client integration. Compatibility of the documented CLI interface with your intended workflow remains untested. [Codex App Server](https://developers.openai.com/codex/app-server)

**Authorship boundary.** `git blame` identifies the revision and recorded author associated with a line’s last modification. A human can commit an agent patch unchanged, rewrite a suggestion, or independently make the same edit. Even a completed agent edit can later be partially reverted. Never infer human or AI authorship from Git history alone. Display the observed action and its source. Leave line ownership and percentages out of the product. [Git blame documentation](https://git-scm.com/docs/git-blame)

## 7. Risks and limitations

| Risk | Recommended handling |
|---|---|
| **Sensitive data survives capture** | Filter in memory before persistence. Allowlist event fields. Raw prompts, command arguments, stdout, stderr, patches, paths, and Git remotes can all disclose sensitive information. Default to a short reviewed summary and revision references. Treat secret scanning as a secondary check. |
| **The recorder crosses project boundaries** | Accept only invocations explicitly launched for the selected personal project. Avoid global session discovery, environment dumps, authentication files, or following symlinks outside the project. The recorder’s offline export and Codex’s own service and retention behavior are separate concerns. OpenAI documents an ephemeral execution option for session rollout files. [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive) |
| **An export executes untrusted content** | Render captured material as escaped text. Use a static report without remote assets. Opening a pack should never execute an embedded command or test. |
| **A polished report implies independent proof** | Hash exported artifacts and check them against a manifest. This detects changes relative to that manifest. Someone controlling both can rewrite both. State the pack’s origin and expose original Git references for independent spot-checks. |
| **Missing or stale evidence looks successful** | Preserve failed, interrupted, unknown, and superseded states. Scope test results to revision IDs. Keep a visible count of gaps and show where capture began. |
| **Capture becomes the project’s main chore** | Measure the developer’s extra time per run. If people repeatedly bypass capture or write the same account twice, simplify to a release-time pack generator. |

## 8. Recommended MVP

**One personal Git repository, one supported local Codex CLI version, one named test command, and one static export.** The core workflow should fit a weekday session:

1. Start a recorded task with a stage, shareable request, requested model and effort, and a brief rationale.
2. Capture a small allowlist of Codex events. Attach the reviewed Git revision or revision pair explicitly. Preserve runs that produced a decision without a code change.
3. Record the test outcome for the selected revision and one human disposition such as accepted, revised, rejected, or deferred.
4. Export a **Codex Evidence Pack** containing a static HTML dashboard and timeline, a machine-readable manifest, selected evidence, and checksums. The first screen should identify the release, its test status, and any gaps.

A standard-library CLI, project-scoped data, and deterministic rendering are sufficient candidates. The recorder and exporter need no additional paid inference API, hosted database, or web service. Use ordinary code for correlation, checksums, and rendering.

**Capacity assumption.** December 1–27 contains 19 weekdays and four weekends. At one hour per weekday and an assumed three hours *per weekend*, that gives roughly **31 hours before deadline day**, including research, verification, and submission preparation. Budget about 24 hours for the core work and retain seven for failures, packaging, and submission. If weekend availability is lower, cut dashboard polish first. Preserve the tested-revision link and the independent reader check.

**Exclude from December scope:** always-on monitoring, global history import, IDE and multi-agent integrations, line attribution, dashboards for teams, cloud sync, automatic Git-history rewrite reconciliation, LLM-generated explanations, and cryptographic identity infrastructure.

**Dogfooding starts honestly.** This report is an Understand artifact produced before the recorder exists. After approval, it can be referenced as a dated, manually supplied artifact. The first real captured run should establish the visible start of automated coverage. No earlier event stream needs to be reconstructed.

## 9. Success and acceptance criteria

These are proposed targets. None has been measured yet.

| Outcome | Acceptance criterion |
|---|---|
| **A reviewer can verify a change** | Given one genuine release, an independent reader identifies the request, diff, tested revision, outcome, and human decision in **three minutes or less**, with all five answers correct. Compare time and accuracy against a PR or journal on a comparable change. |
| **Revision links are trustworthy** | Across five isolated cases covering a clean change, a dirty start, two runs linked to one commit, a post-test edit, and an amended commit, the report makes **zero unsupported claims** that a release revision passed. Ambiguity is visible. |
| **Collection survives failure** | A failed command, an interrupted stream, and a repeated import each retain the correct status. Reprocessing creates **zero duplicate events**. |
| **The pack can be shared and checked** | The pack opens offline. Identical approved input produces identical exported content. Changing one exported artifact causes checksum verification to fail. Synthetic secret markers in prompts, command output, and paths appear **zero times** in persisted records and the default export. |
| **The process fits a solo developer** | Across five genuine project runs, median extra capture effort is **one minute or less per run**, excluding ordinary development and review. |
| **Lifecycle coverage has substance** | Each of the eight stages has a dated artifact with a source and outcome. At least one shipped change links a real request, revision, test, and review. Manual early evidence and later automated capture are visibly labeled. |

## 10. Competition alignment

| Criterion from your brief | Strongest evidence to submit | Main weakness to address |
|---|---|---|
| **Lifecycle Coverage and Depth · 30** | Understand research; Plan scope decision; Build linked change; Test revision-bound result; Review disposition; Document user guide; Ship release revision and pack; Automate a recorded repeat verification or export. | Eight headings can conceal shallow work. Show where one stage changed the next decision. |
| **Codex Capability Use and Fit · 25** | A genuine Codex request, structured execution events, and a reviewed change to the recorder itself. | Raw transcript volume demonstrates little. Select an event that materially informs the review. |
| **Model and Reasoning-Effort Discipline · 20** | Record the requested setting and rationale *before* a task. Show a bounded task, a higher-ambiguity decision if one arises, and the observed outcome of each. | Using more models or higher effort for display adds no evidence of judgment. Preserve unknown settings and explain when deterministic processing sufficed. |
| **Working Result and Engineering Craft · 15** | Offline pack, revision-specific checks, privacy fixtures, deterministic export, and graceful handling of interrupted runs. | A stale green test or leaked prompt can undermine the entire demonstration. |
| **Problem Worth Solving and Originality · 10** | A timed reader comparison, a candid competitor comparison, and a real verification gap uncovered during dogfooding. | This is the most exposed criterion. Dogfooding alone cannot show an advantage over a good PR. |

## 11. Unresolved questions

- Will you use a launcher for enough real development sessions, or does most of your work need to stay in an interactive Codex surface? This decides whether the central capture assumption holds.
- Which fields does the available CLI actually emit for normal completion, failure, and interruption? In particular, is there any explicit runtime confirmation of model or effort?
- Can a reader make a materially better or faster decision from a redacted pack than from a good PR? What context becomes unusable after redaction?
- How many weekend hours are genuinely available, and what submission formats, artifact visibility, and cutoff time do the organizer’s detailed rules require?

## 12. Recommended technical experiments

These are proposed **after approval**, in an isolated, disposable personal fixture with synthetic inputs. The first two have the highest decision value.

| Experiment | Observation and decision |
|---|---|
| **1. Codex event contract · 45–60 min** | Observe a no-edit run, a small edit, a failed command, and an interruption. Inventory IDs, terminal states, CLI version, and model/effort fields. If effective settings are absent, commit to reporting requested settings only. If event capture is unusable, test the release-pack concept with explicitly supplied records. |
| **2. Tested revision · 45–60 min** | Test revision A, make revision B, then amend it. Add a separate case with an uncommitted or untracked input. Ask which revision each result can support. If identity is ambiguous, restrict release verification to a clean isolated checkout and leave earlier runs as context. |
| **3. Privacy and integrity · 45 min** | Seed harmless markers in a prompt, filename, command argument, and output. Include HTML-like text. Inspect persisted records and export, then alter one exported artifact. Require marker exclusion, inert rendering, and checksum failure. |
| **4. Reader comparison · 30–45 min** | Give a volunteer two comparable change histories, one as a conventional PR or journal and one as a minimal pack mock-up. Include one stale result. Measure answers, time, and confusion. Use a second reader with the formats reversed if available. This is directional evidence from a small sample. |

## 13. Final recommendation

**Refine the idea and retain the project.** Its strongest promise is that a reviewer can open one file and tell whether the *shipped revision* has relevant evidence, what Codex contributed to the recorded process, and where human judgment entered. That is feasible to test within the month and gives all eight lifecycle stages a reason to exist.

The idea could still fail if the launcher disrupts your normal work, redaction strips away the context reviewers need, or a good PR answers the same questions just as quickly. If capture proves intrusive but readers value the pack, narrow the product to a **release-time evidence exporter**. If readers gain neither accuracy nor time, the case for a standalone product is weak.

Stage 1 ends with that recommendation. **The Plan stage and implementation await your review and explicit approval.**
