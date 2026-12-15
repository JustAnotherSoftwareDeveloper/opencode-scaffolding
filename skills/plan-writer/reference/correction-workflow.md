# Bounded In-Place Correction Workflow

Use this workflow when revising an existing `.plans/<epoch-ms>-<slug>/` workspace — whether driven by direct user edits or specific finding IDs handed off from `plan-audit`.

## Scope and Preconditions

- **Required inputs:** The existing `$PLAN_DIR` path (with readable `tasks.json`) and a concrete correction request (direct edit instructions, specific finding IDs, or an audit report with a request to address listed findings).
- **Not required:** An audit report, a proposal baseline, or a follow-up re-audit. Works identically for standalone and proposal-linked plans.
- **Write boundary:** Only `$PLAN_DIR/tasks.json` and its regenerated `$PLAN_DIR/tasks.md` may change. Never modify copied sources, an upstream `PROPOSAL.md`, or an existing `.audit/` report, and never create a duplicate plan workspace.

## Procedure

1. **Inspect current state.** Read `$PLAN_DIR/tasks.json` and any supplied findings/context. Confirm every requested change falls inside plan-owned fields. If a finding requires changing an upstream proposal decision or source document, stop and report that upstream edit is needed first.
2. **Apply scoped edits to `tasks.json`.** Modify only the tasks and fields authorized by the request or finding IDs. Preserve packet `slug`, unrelated tasks, intact `dependencies` edges, and source/proposal traceability labels. Update `skills[]` only when the request or finding explicitly requires a skill change (and reconcile any new skill against a fresh `collect-skills` run).
3. **Validate without `--auto-fix`.** Run `validate-task-structure` against `~/.config/opencode/schemas/task-packet.schema.json` without `--auto-fix` (see [Scripts](scripts.md)). Inspect every reported error and fix only scoped issues; block if validation requires edits outside the requested scope.
4. **Regenerate `tasks.md`.** Run `render-task-markdown --input "$PLAN_DIR/tasks.json" --output "$PLAN_DIR/tasks.md" --overwrite`. Never patch `tasks.md` by hand.
5. **Confirm integrity.** Verify `tasks.md` reflects the updated `taskId`s, `purpose`s, and `dependencies` in order, and that copied sources and any linked `PROPOSAL.md` remain byte-for-byte unchanged.
