# AI Black Box

AI Black Box is evolving from a local-first recorder into an evidence-driven release gate for a solo developer reviewing a Codex-assisted release. Start with the [Evidence Pack index](evidence/README.md) and [current MVP architecture and acceptance criteria](docs/plan/competition-mvp.md).

## Working in this repository

- Follow the developer’s requested lifecycle stage and authorization. Keep research probes disposable and separate from production code. Additional Codex executions, commits and pushes need explicit authorization.
- Work only with this personal project and approved synthetic fixtures. Keep personal Codex isolation. Avoid employer repositories, credentials, authentication files, unrelated session histories and private data. Preserve sandbox protections and global configuration.
- Use the actual execution date and label the source of each claim. Keep developer-confirmed settings separate from observed runtime metadata. Record unavailable fields as unknown and unconfirmed decisions as pending.
- Label manually supplied evidence and synthetic replays. Keep failed, interrupted and incomplete outcomes visible. Real retries and repeated imports have different meanings.
- Associate test outcomes with exact revisions and test definitions. Link reviews to changes explicitly. Never infer human or AI authorship from Git history alone.
- Allowlist fields before persistence. Keep raw prompts, command output, private paths, account identifiers and arbitrary tool payloads out of default evidence. Use only reviewed excerpts in shareable artifacts.
- Link artifacts from the evidence index. Document verified outcomes, limitations and cleanup. Verify checksums against a separately obtained reference when available; a local manifest alone cannot authenticate its author.

## Current handoff · December 26, 2026

On December 13, 2026 the developer made interactive session import the primary competition MVP capture method, revising the [December 2 plan](docs/plan/mvp.md). Import only a thread the developer explicitly approves for the selected project. [Project dogfooding](evidence/build/dogfood.md) is developer-confirmed. Public disclosure review is pending. Automatic live capture remains unverified and is deferred until after the competition. The historical recovery harness can start a real model in live mode. Keep startup diagnosis deferred until authorized.

On December 14 the developer approved the [release gate plan](docs/plan/competition-mvp.md#release-gate). The [first foundation milestone](evidence/build/gate-foundation.md) covers exact candidate selection, checkout observations and policy validation. The developer accepted the foundation and [Milestone 2 evaluator and CLI](evidence/build/gate-evaluator.md). On December 15 the developer authorized [Milestone 3 fresh verification](evidence/build/gate-verification.md). Production PASS requires independent enrollment, fresh fixed verification and successful final consistency checks. The [evidence index](evidence/README.md) records developer acceptance of Milestone 3. [Milestone 4](evidence/build/gate-demo.md) records a confirmed setup checkpoint. The [December 19 follow-up](evidence/build/historical-gate.md) reports a later developer-observed demo PASS, but the intervening checkpoint record is incomplete. M4.1 historical reporting passed working-tree tests and awaits developer review. No M5 or M6 completion is documented.

Run from a trusted tool copy. Only an explicit developer decision may enroll a reviewed policy digest and verification baseline. Keep the owner-only reference outside the candidate checkout. Never replace a reference, approve a review, change the evidence or reuse a verification report during a check. Preserve the existing recorder, manual import, dashboard, offline packs and exact-revision verification.

Keep current checkout readiness separate from historical evidence. Require fresh repository verification for the exact trusted candidate. Never use synthetic fixture behavior as repository regression evidence or carry approval across a commit change. A passing gate means configured requirements were met. It cannot guarantee safety or authorize shipment.

The developer froze functionality on December 26 and targets submission on December 27. Follow the [submission checklist](evidence/README.md#release-checklist). Prioritize disclosure review, the runnable public GitHub release, final candidate verification and one supported Evidence Pack file under 10 MB. Keep optional integrations, new experiments, live capture and the Model & Reasoning Advisor deferred.

Use documented developer self-evaluation. Independent external human validation is unavailable. Keep unmeasured timings unknown. Obtain separate authorization for any project session access, additional Codex execution, commits, pushes or publication. Never publish private histories or unreviewed excerpts.
