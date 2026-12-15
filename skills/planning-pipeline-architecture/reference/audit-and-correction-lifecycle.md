# Audit and Correction Lifecycle

Plan auditing is strictly optional and read-only. Plan creation and routine in-place edits never require an audit or re-audit. Use `plan-audit` for proposal-linked plan snapshots; use `generic-audit` when an explicit read-only audit is requested for a standalone plan, proposal, system, configuration, or other non-specialized target.

## Normal Lifecycle States

1. **Plan published (`plan-writer`)** — `.plans/<epoch-ms>-<slug>/` contains immutable copied sources, validated `tasks.json`, and generated `tasks.md`. This is often the terminal planning state before handing off to `orchestrator`.
2. **Ordinary in-place correction (`plan-writer`)** — On any user edit request (with or without an audit), `plan-writer` edits only `$PLAN_DIR/tasks.json`, validates it against `schemas/task-packet.schema.json`, and regenerates `$PLAN_DIR/tasks.md` with `--overwrite`. Copied sources and any linked `PROPOSAL.md` remain untouched.
3. **Optional audit (`plan-audit`, explicit request only)** — Inspects one immutable `(planDir, proposalDir)` snapshot, runs deterministic integrity/schema/DAG/collector checks plus semantic review, and writes one external Markdown report under `.audit/<epoch-ms>-<slug>.md`. Never modifies the plan or proposal.
   - **`PASS` / `CONDITIONAL PASS`:** Records clean verification or minor non-blocking warnings; creates no edit or follow-up obligation.
   - **`FAIL` / `BLOCKED`:** Emits stable finding IDs with concrete observed vs. expected evidence and bounded `plan-writer` remediation targets.
4. **Finding-driven correction (`plan-writer`, when requested)** — When the user asks to fix specific audit findings, `plan-writer` scopes its `tasks.json` edits to those finding IDs (preserving unaffected tasks, copied sources, and the immutable audit report) and regenerates `tasks.md`.
5. **Optional follow-up audit (`plan-audit`, only on a new explicit request)** — Audits the revised snapshot into a new `.audit/` report; the earlier report remains bound to the earlier snapshot.

## When an Upstream Proposal Changes

If the authoritative `PROPOSAL.md` decision or scope changes after a plan was written:
- Do not silently patch the plan via a narrow finding fix or pretend the old audit still applies.
- Either revise the proposal baseline first and update/re-author the plan against the new baseline, or note the baseline drift explicitly (`plan-audit` fails closed on source/proposal SHA-256 drift).
