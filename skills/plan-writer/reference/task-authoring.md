# Plan Task Authoring

Use `task-contract` (`slicing-and-granularity.md`, `contracts-and-handoffs.md`, `skill-assignment.md`, `traceability.md`) for shared slicing, contract, skill-assignment, and labeling rules. This reference covers how `plan-writer` translates upstream source documents and proposals into concrete, worker-ready plan fields.

## Translating Proposals and Sources Into Tasks

When a linked `PROPOSAL.md` is present, walk through it systematically so nothing silently drops between design and plan:

1. **`Recommendation` & `Technical Rationale` → `summary`, `planningContext.sharedContracts`, and task `context`:** Carry forward the selected architecture, key invariants, compatibility constraints, and explicit non-goals.
2. **`Implementation Details` → cohesive slices (`tasks[]`), `contracts`, and `filesToWrite`:** Group tightly coupled changes from one component into cohesive vertical slices (with local verification) rather than creating one task per bullet or one giant monolith. Copy concrete signatures, CLI flags, schema keys, and error behaviors directly into `contracts` so workers do not re-derive them.
3. **`Verification Criteria` → per-task `verification` + optional integration task:** Map component-level checks to the task that implements that component; add a final integration verification task only when multiple slices must be verified together (e.g., full test suite or cross-module smoke test).
4. **`Questions` → `planningContext.assumptions` and task `context`:** Carry forward every relevant `Assumption:`, `Evidence Gap:`, and `Open Question:` verbatim with its label. Never silently resolve an open decision or promote an assumption into a fact.

For standalone plans (no `PROPOSAL.md`), perform the same extraction from the copied source documents and cite them as `Source-derived: <copied-path> (<section>)`.

## Actionable Depth Checklist

Populate each task with the concrete detail that sources and repository inspection actually support — omit unsupported categories rather than inventing filler:

- **Fixed decisions:** State settled upstream choices explicitly in `context` (`Proposal-derived:` / `Source-derived:`) so workers do not reopen them.
- **Concrete interfaces:** Put exact paths, symbols, schema fields, CLI flags, and exit codes in `contracts`.
- **Predecessor handoffs:** Every `dependencies` item names `{ taskId, handoff }`, and every consumed predecessor file path appears in the consumer's `filesToRead`.
- **Copied source reads:** List the workspace-relative copied source paths (`analysis/...`, `design/...`, `other/PROPOSAL.md`) in `filesToRead` for tasks that rely on them, without dumping unrelated background files into every task.
- **Runnable verification with thresholds:** Prefer exact commands with working directories and explicit pass conditions (e.g., *"exit 0 with 0 violations"*, *"pytest passes with 0 failures"*) over generic reminders.

## Worked Translation Example

Suppose `PROPOSAL.md` specifies under `Implementation Details`:
> `scripts/python/src/cli/init_task_packet.py` — Add `--output-file PATH` (mutually exclusive with `--output-dir`, exit 2 on conflict, atomic no-overwrite write).

Translate into concrete packet fields:
- **`purpose`:** *"Add atomic `--output-file` flag to `init-task-packet` with mutual-exclusion validation and unit tests."*
- **`context`:** *"Proposal-derived: `PROPOSAL.md` §Implementation Details requires direct atomic output to `tasks.json` without a temp rename. Non-goal: do not alter default `.tasks/<epoch-ms>-<slug>.json` behavior when `--output-dir` is used."*
- **`contracts`:** `["init-task-packet --output-file PATH writes atomically without overwriting existing files", "Combining --output-dir and --output-file exits 2 with a clear stderr message"]`
- **`verification`:** `["uv run --directory scripts/python pytest tests/integration/test_task_packets_clis.py -q passes", "uv run --directory scripts/python ruff check src/cli/init_task_packet.py src/lib/task_packets/initialize.py exits 0"]`
