# Day 3 · Validation and final MVP scope

**Actual execution date: December 1, 2026 · Stage: Understand.** Day 3 evaluated privacy and integrity with disposable synthetic data. Day 2’s Git test and the Codex startup investigation were not repeated. [Reproducible validation and observed output](../../evidence/understand/day-03.md)

## Results

| Question | Observed answer | Boundary |
|---|---|---|
| Can a useful event summary omit private payloads? | **PASS in fixture.** Nine synthetic events plus a synthetic stderr diagnostic exercised the existing summarizer. Zero occurrences of the shared canary prefix in the persisted JSON, HTML and manifest. Expected aliases, a command failure, numeric usage and a diagnostic category survived. | The probe tested the summarizer and selected fields. Unknown schema shapes, sensitive human-entered text, actual runtime logs and a future exporter need their own tests. |
| Can review text be rendered safely in this example? | **PASS in fixture.** An explicitly supplied synthetic note containing script markup and an ampersand round-tripped as text. The HTML parser saw only a paragraph tag. | This is a text-node escaping check. Escaping preserves text and cannot remove a secret. Approved human text still needs disclosure review. |
| Can a pack verifier detect mismatches? | **PASS in fixture.** A clean pack verified. A one-byte edit, missing file, extra file, symlink substitution and rewritten manifest were each rejected against the original reference digest. Two renders of the selected inputs produced identical artifact bytes. | Two fixed, flat artifact names and a separately held in-memory digest. Nested directories, hostile archives, concurrency and independent signing were outside the test. |
| Can someone replace both pack and reference? | **Demonstrated limitation.** The altered pack verified when the checker was given its newly computed manifest digest. | Authenticity depends on how the reviewer obtains the reference. Local hashes establish consistency relative to it. |

## Final MVP scope for review

**Primary user:** a solo developer sharing a Codex-assisted release with a reviewer. **Review question:** What was requested, what change was accepted, which revision was tested, and what evidence is missing?

| Include for the first release | Specific behavior |
|---|---|
| Opt-in live Codex capture for one personal Git project | Record one deliberately launched run at a time, with a local run ID, stage, approved request excerpt, requested model/effort and rationale. Record ordered, allowlisted events and terminal state. Surface runtime metadata only when reported. **Build priority 1: unresolved live capture.** |
| Revision and test evidence | Record full base/reviewed commit IDs and an explicit developer link to relevant runs. Run one named independent check against identifiable revision inputs; retain its definition, attempts and observed outcomes. |
| Human review and eight-stage evidence | A developer records a disposition, reason, revision and supporting attempts. Dated, sourced manual entries cover early research or decisions without code changes. Preserve gaps and distinguish observed, tool-reported and human-declared records. |
| Local timeline and evidence dashboard | One static offline report for one release. Lead with the reviewed revision, applicable test, decision and gaps. Show ordered events and stage artifacts underneath. |
| Codex Evidence Pack | Export share-reviewed content, machine-readable evidence and a SHA-256 manifest. Verify inventory, artifact digests and a separately supplied manifest digest. No paid inference is needed for verification or export. |

**Excluded:** line ownership or AI percentages, background surveillance, global session import, automatic interactive capture, hosted services, team analytics, multi-agent adapters, automatic history-rewrite matching, signatures and a general test-framework ecosystem. Use synthetic traces during development with a visible label. A manual record or replay cannot satisfy the live-capture release gate. The validation language does not settle the production stack.

## Release acceptance criteria

These thresholds apply to the finished product. The fixture results supply partial evidence only.

| Gate | Measurable acceptance |
|---|---|
| Live capture | At least one authorized isolated real run on a supported CLI produces parseable thread/item/terminal evidence, a completed patch and independently checked file and command outcomes. Record requested settings, mark missing runtime fields unknown, and show a non-successful command even when the turn succeeds. |
| Correlation | For clean, dirty-start, multi-run, post-test-edit and amended-commit scenarios, make **zero** unsupported claims that the release revision passed. Require explicit run-to-change and decision links. |
| Reliable processing | An interrupted stream is incomplete, an assertion failure and a runner error are distinguishable, and importing the same capture twice adds **zero** duplicate events or attempts. A real retry remains a separate attempt. |
| Privacy | Zero seeded marker occurrences across all recorder-maintained persistent data and default export in the supported test matrix. Raw logs and private paths excluded by default. Human-approved excerpts rendered inertly. |
| Integrity | Repeated export of identical inputs is byte-identical. Clean pack verifies offline. Reject changed, missing, extra or linked artifacts and a manifest inconsistent with the separately supplied reference. |
| Reviewer value | One independent reader correctly identifies the request, diff, tested revision, outcome and decision within **3 minutes**. Compare time and accuracy with a comparable PR or journal. |
| Effort and lifecycle | Median extra capture time **≤1 minute across five genuine runs**. All eight stages have a dated artifact, source and outcome. At least one shipped change connects a real run, revision, test and review. |

## Remaining risks and disposition

Live capture and host isolation are blocking release claims. Demand and overhead remain unmeasured. Git identifies tracked contents; external inputs can invalidate revision-level test claims. Rewrites and concurrent edits require explicit associations. New event shapes and human excerpts can disclose data. Integrity depends on the reference digest’s custody.

**Understand deliverables are ready for developer review.** Retain the refined product and treat live capture as the first Build gate. A failed gate leaves the MVP incomplete even if the dashboard and synthetic checks work. Scope acceptance and the transition to Plan are pending.
