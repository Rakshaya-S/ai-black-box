# AI Black Box

AI Black Box is a local-first recorder for a solo developer reviewing a Codex-assisted release. Start with the [Evidence Pack index](evidence/README.md) and [MVP scope and acceptance criteria](docs/research/day-03-validation-report.md).

## Working in this repository

- Follow the developer’s requested lifecycle stage and authorization. Keep research probes disposable and separate from production code. Additional Codex executions, commits and pushes need explicit authorization.
- Work only with this personal project and approved synthetic fixtures. Keep personal Codex isolation. Avoid employer repositories, credentials, authentication files, unrelated session histories and private data. Preserve sandbox protections and global configuration.
- Use the actual execution date and label the source of each claim. Keep developer-confirmed settings separate from observed runtime metadata. Record unavailable fields as unknown and unconfirmed decisions as pending.
- Label manually supplied evidence and synthetic replays. Keep failed, interrupted and incomplete outcomes visible. Real retries and repeated imports have different meanings.
- Associate test outcomes with exact revisions and test definitions. Link reviews to changes explicitly. Never infer human or AI authorship from Git history alone.
- Allowlist fields before persistence. Keep raw prompts, command output, private paths, account identifiers and arbitrary tool payloads out of default evidence. Use only reviewed excerpts in shareable artifacts.
- Link artifacts from the evidence index. Document verified outcomes, limitations and cleanup. Verify checksums against a separately obtained reference when available; a local manifest alone cannot authenticate its author.

## Current handoff

The developer accepted the Understand-stage findings and approved the [MVP plan](docs/plan/mvp.md) on December 2, 2026. Build has started with a synthetic storage foundation. Day 2 Experiment B passed within its fixture scope. Experiment A remains blocked. Safe live structured capture is the highest-priority unresolved Build task and a mandatory release gate. Defer startup diagnosis until authorized. The historical recovery harness can start a real model in live mode.
