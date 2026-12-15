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

## Current handoff

On December 13, 2026 the developer made interactive session import the primary competition MVP capture method, revising the [December 2 plan](docs/plan/mvp.md). Import only a thread the developer explicitly approves for the selected project. [Project dogfooding](evidence/build/dogfood.md) is developer-confirmed. Public disclosure review is pending. Automatic live capture remains unverified and is deferred until after the competition. The historical recovery harness can start a real model in live mode. Keep startup diagnosis deferred until authorized.

On December 14 the developer approved the [release gate plan](docs/plan/competition-mvp.md#release-gate). The [first foundation milestone](evidence/build/gate-foundation.md) covers exact candidate selection, checkout observations and policy validation. The developer accepted the foundation and [Milestone 2 evaluator and CLI](evidence/build/gate-evaluator.md). On December 15 the developer authorized [Milestone 3 fresh verification](evidence/build/gate-verification.md). Production PASS requires independent enrollment, fresh fixed verification and successful final consistency checks. Milestone 3 developer acceptance and the Milestone 4 demonstration remain pending.

Run from a trusted tool copy. Only an explicit developer decision may enroll a reviewed policy digest and verification baseline. Keep the owner-only reference outside the candidate checkout. Never replace a reference, approve a review, change the evidence or reuse a verification report during a check. Preserve the existing recorder, manual import, dashboard, offline packs and exact-revision verification.

Keep current checkout readiness separate from historical evidence. Require fresh repository verification for the exact trusted candidate. Never use synthetic fixture behavior as repository regression evidence or carry approval across a commit change. A passing gate means configured requirements were met. It cannot guarantee safety or authorize shipment.

P0 covers the core gate, tests, runnable demo, final release and disclosure review. P1 covers a demonstrated reusable Codex skill, opt-in repository-local pre-push protection and a measured same-task reasoning effort comparison. P2 is a separately authorized Stop hook experiment capped at two hours. Consider assisted import only if feasible and time permits. Fully automatic capture and the Model & Reasoning Advisor remain deferred.

Use documented developer self-evaluation and timed workflows. Independent external human validation is unavailable. Feature freeze is December 22, 2026. Internal submission target is December 26. Follow the developer's authorization for each stage.
