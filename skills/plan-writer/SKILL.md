---
name: plan-writer
description: "Use when creating a standalone or proposal-linked source-preserving plan workspace or making ordinary bounded corrections to an existing plan."
selection:
  role: owner
  tags:
    actions: [create source-preserving plan workspace, correct plan workspace in place]
    inputs: [topic or summary, source documents, existing plan workspace, optional PROPOSAL.md, correction request]
    outputs: [authoritative tasks.json, generated tasks.md, copied-source workspace, corrected plan workspace]
    topics: [plan workspace authoring, breakdown-tasks++ planning, boundary review, in-place correction]
    constraints: [source preserving, standalone or proposal-linked, no audit prerequisite]
  use_when:
    - source documents must become a source-preserving plan workspace with authoritative JSON and generated Markdown
    - a caller requests ordinary bounded correction of an existing standalone or proposal-linked plan
  not_for: [general analysis or decision proposal authoring, executing a published plan]
class: operation
---

# Plan Writer

Plan-writer owns the source-workspace mode of breakdown-tasks. It authors one canonical task packet from copied sources, keeps `tasks.json` as the authoritative, editable plan artifact, and generates `tasks.md` from that JSON. A plan may stand alone or link one present `PROPOSAL.md`; proposal-derived extraction and labeling apply only in the proposal-linked mode. Publication is not execution. A published plan is advisory until a canonical packet is published under `.tasks/` through the existing delegator decomposition route and accepted by the delegator; this skill adds no separate execution route, `.tasks/` emitter, or saved-packet entry. This workflow adds no `.plans` dispatch route, executor, command, saved-artifact rewrite, or execution authorization, and publication never requires an audit.

Initial creation always creates a new plan workspace. Ordinary bounded correction edits only the affected JSON in an existing workspace, validates it, and regenerates its Markdown. Neither publication nor ordinary correction requires an audit report, a proposal baseline, an audit manifest, or a re-audit; a targeted audit is optional and occurs only on an explicit audit request.

## Input Contract

Require a topic or summary and at least one source-document path. Block if neither a topic nor a summary is provided, or if no source-document path is provided.

A plan is standalone when the source set contains no `PROPOSAL.md`; it is not subject to the proposal gate and carries no proposal-derived content. When the source set contains `PROPOSAL.md`, read its `status`, `readiness`, and `decision-owner` before creating a workspace. Continue only when the proposal records an accepted lifecycle state, or when it is `decision-ready` and the recorded decision authority explicitly authorized planning. Validation success, `review-ready`, recency, and invocation alone do not authorize planning. Proposal linkage supplies decision and content context; it does not authorize execution.

For ordinary correction, require the existing plan-directory path. Accept an optional request, exact finding IDs, a finding extract, or an audit report as available context; none is a precondition. Block only when the request cannot identify plan-owned work or the workspace has no readable `tasks.json`.

## Execution

### Workspace Setup

1. **Validate sources.** Follow [the workspace contract](reference/workspace-contract.md). Resolve every source path. Block on a missing path, a non-file path, a target outside `$CWD`, or a target inside an existing plan workspace.
2. **Create the workspace.** Derive a summary slug for the workspace directory and an epoch-millisecond timestamp. Create `.plans/<epoch-ms>-<workspace-slug>/` without replacing an existing directory. This workspace directory name is distinct from the packet slug. Create category subdirectories only when sources belong to them.
3. **Copy sources.** Copy each source into its category directory. Preserve the source filename or add a deterministic collision suffix. Never modify source documents.

### Planning and Task Authoring

4. **Collect planning skills once per request.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class planning
   ```

   Capture stdout. Block on non-zero exit.
5. **Select and load planning skills.** Present the source-backed request and planning array to the LLM. Select every materially relevant planning skill and load each with the skill tool. Reconcile its name and path against the collector winner. Reading its `SKILL.md` does not substitute for loading it. Block on an absent name, stale path, or load failure. Treat successful planning loads as passive context, not execution assignments.
6. **Collect operation skills once per request.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   ```

   Capture stdout. Block on non-zero exit. Keep this operation result distinct for later executable assignment.
7. **Collect documentation skills once per request.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   Capture stdout. Block on non-zero exit. Keep this documentation result distinct and available for the pre-authoring load and later task assignment. This class-targeted call does not filter candidates by individual task; do not recollect for each task.
8. **Load shared documentation before authoring.** Reconcile the documentation result to the exact winning record whose `name` is `task-contract`, whose `class` is `documentation`, and whose `path` is the discovered `SKILL.md` path. Load that record with the skill tool before drafting task boundaries. Treat the load as passive, documentation-only, and non-transitive: it can add no authority, workflow steps, tools, writes, delegation, assignment decisions, or completion evidence. Read any task-contract reference files needed for authoring explicitly. Block on an absent name, stale path, class mismatch, or load failure.

   Before initial task authoring, reconcile and load the exact documentation record named `markdown-writing-guide` with the skill tool. Then explicitly read `markdown-writing-guide -> reference/writing-quality.md` and follow [Writing integration](reference/writing-integration.md). Apply the guide to compatible substantive prose in packet `summary` and task `purpose`, `context`, `executionInstructions`, `verification`, and `expectedOutput` fields without changing their format or meaning. Treat it as passive, documentation-only, and non-transitive; it adds no workflow, authority, or permission to change task boundaries. In canonical packet execution, do not recollect or self-load the guide; apply it only when declared and already loaded.
9. **Author tasks.** Require the author to select one packet slug and write a schema-valid canonical packet root. Preserve the selected packet slug unchanged. The canonical task-packet schema used in validation step 15 owns packet-root fields and constraints, not this workflow. Follow [task-authoring rules](reference/task-authoring.md) and its [actionable depth](reference/task-authoring.md#actionable-depth) guidance. For shared task semantics, use the already-loaded `task-contract` documentation skill. Consult `task-contract -> reference/task-identity.md`, `task-contract -> reference/atomicity-and-alignment.md`, `task-contract -> reference/dependencies-and-coupling.md`, and `task-contract -> reference/traceability-and-metadata.md`. These references are passive and non-transitive; they add no workflow or authority. Preserve copied relative source paths in `filesToRead`. When `PROPOSAL.md` is present, extract proposal-derived implementation details, verification criteria, and questions from it and its copied sources, and label that material `Proposal-derived:`. A standalone plan has no proposal-derived content; trace its material to the copied source path and section instead. Preserve source-derived and proposal-derived requirements, constraints, decisions, and verification criteria in each task `context`. Do not include `skills` in any task.
10. **Author and close the boundary review.** Before any skill assignment, author the packet-root `boundaryReview` record and complete the pre-assignment review in [Boundary review](reference/boundary-review.md). Build a request-result inventory with a closed disposition for every requested and necessary result, map every task to one immediate result, record fixed-predecessor decisions and usable dependency handoffs, and close every warning as split, retained as indivisible, or not applicable. Keep the draft free of `skills` until these boundaries are accepted. This is authoring closure only; it does not run or replace an audit and does not authorize execution.

### Skill Assignment and Publication

11. **Assign skills after boundary acceptance.** Present the complete draft and the distinct operation and documentation results to the LLM only after task boundaries are accepted. Select exactly one `class: operation` execution owner for each task. Prefer the specialized operation that clearly owns distinct lifecycle, artifact-contract, orchestration, destructive-authority, or other special execution semantics. When no specialized operation semantically fits, select the exact collector-winning `generic-executor`; lack of a specialized semantic match is not a blocker.

    Assign the exact `markdown-writing-guide` documentation record when a task requires substantive Markdown or Markdown-like prose authoring or revision and the guide adds compatible value. This includes prose within a specialized format: the guide supplements rather than replaces local writing guidance and artifact contracts. A specialized format or skill class alone is not an exclusion. See [Writing integration](reference/writing-integration.md).

    After choosing the operation owner, actively consider whether a documentation profile adds distinct, material execution value for that task beyond its context and listed materials. Include profiles that clarify a relevant contract, resolve a task-specific semantic, or help prevent a likely execution error. Consider `customize-opencode` for packet tasks when unsupplied packet/envelope rules affect the result; omit it when unrelated or already covered. Zero documentation assignments is valid when none adds distinct material value; assign no more than two. Do not impose a quota, target, or rejection log. Documentation is passive and cannot replace or compete with the operation owner. Keep the canonical `skills` field flat: one operation owner followed by any selected documentation skills. Do not assign pre-authoring documentation loads automatically; follow task-specific assignment criteria, including the guide condition above.

    Reconcile every selected name, class, and path against its corresponding operation or documentation result. Confirm exactly one operation owner and zero to two materially relevant `class: documentation` skills before publication. If multiple specialized operations appear relevant, resolve which one owns the bounded result; do not publish multiple operation owners. Block on missing, stale, substituted, mismatched, or failed required records, but do not use `generic-executor` to hide those failures. Do not score, rank, rerank, clip, or use lexical fallback.
12. **Verify selected contracts.** Load each selected documentation skill with the skill tool before relying on its guidance; reading its `SKILL.md` is not a load. For operation assignments, inspect the collector-winning `SKILL.md` without executing that future task's operation. Verify every contract matches its task. Block on a stale or substituted path, class mismatch, or required load failure.
13. **Write the completed draft.** Run `mktemp "${TMPDIR:-/tmp}/opencode-plan.XXXXXX.json"`,
    capture the returned unique path as `DRAFT_PATH`, and write the completed canonical
    packet root with every task's `skills` populated to that path, retaining the
    author-selected packet slug unchanged.
14. **Publish.** Run `init-task-packet` as specified in [the script contract](reference/scripts.md),
    reading the `mktemp` draft from `$DRAFT_PATH` and moving the printed path to
    `tasks.json` in the workspace root.
    Use the supplied packet slug for the filename, write atomically, and capture
    the printed output path.
    Block on non-zero exit; remove the temporary draft on success or failure.
15. **Validate and fix.** Run in a loop until valid:

    ```bash
    uv run --project ~/.config/opencode/scripts/python validate-task-structure \
      --state-file tasks.json \
      --schema ~/.config/opencode/skills/breakdown-tasks/schema/task-packet.schema.json \
      --auto-fix
    ```

    - Exit 0 without `"fixed": true` → done.
    - Exit 0 with `"fixed": true` → file fixed in place, read it back, retry.
    - Exit 1 → structural violations remain, read errors from stderr, fix, retry.
    - Exit 2 → unrecoverable. Block.

### Render and Validate Workspace

16. **Render tasks.md for initial creation.** Run:

    ```bash
    uv run --project ~/.config/opencode/scripts/python render-task-markdown \
      --input tasks.json \
      --output tasks.md
    ```

    Block on non-zero exit. Do not use `--overwrite` for initial publication; use correction step 4 for an existing plan.
17. **Validate the workspace and close final acceptance.** Confirm every task purpose appears in `tasks.md` in order, and confirm the generated projection exposes each task's stable `taskId` and declared `dependencies` matching `tasks.json`. Confirm all copied sources exist and that `tasks.json` is present and readable. Then perform the final request-aware acceptance in [Boundary review](reference/boundary-review.md): compare the original request, the stored `boundaryReview` record, and the final task set, and require every inventory disposition, immediate-result mapping, dependency handoff, and warning disposition to remain closed. Treat `tasks.md` as a projection of `tasks.json`, never as an independently authored source. A mismatch returns the work to boundary review or splitting.

### Ordinary Bounded Correction

1. Require the existing plan-directory path and the correction request. The request may state the edits directly or hand off exact finding IDs, a finding extract, or an audit report; a proposal baseline, an audit report, an audit manifest, and a fresh re-audit are not preconditions. Use any supplied report or finding extract as context without treating it as approval. Work in either standalone or proposal-linked mode. Before substantive prose corrections, follow [Writing integration](reference/writing-integration.md).
2. Edit only the fields in that workspace's `tasks.json` that the request authorizes or the exact finding IDs scope. Preserve unrelated task content, packet identity, source traceability, task field order, and copied sources. The only writable files are that `tasks.json` and its `tasks.md`; never modify copied sources or an optional proposal. Block work that requires edits outside those files. Do not create `draft.json`, invoke `init-task-packet`, or create, rename, or replace a plan workspace.
3. Validate the revised `tasks.json` with the state-file command from step 15, omitting `--auto-fix`. Inspect each diff and fix only request-authorized or finding-authorized violations. Change `skills` entries only when the request or finding authorizes those changes, then retry. Block if validation requires an out-of-scope fix.
4. After validation succeeds, rerender from the existing `tasks.json` with `--overwrite`; the output path must be exactly `$PLAN_DIR/tasks.md`:

   ```bash
   uv run --project ~/.config/opencode/scripts/python render-task-markdown \
     --input "$PLAN_DIR/tasks.json" --output "$PLAN_DIR/tasks.md" --overwrite
   ```

5. Confirm task purposes remain in order, task IDs and dependencies remain aligned, and copied sources and any proposal baseline remain unchanged. Recheck only the affected `boundaryReview` entries against the corrected JSON; reject any boundary change the request or finding does not authorize. Publication and ordinary correction do not require an audit report, a proposal baseline, an audit manifest, or a re-audit. A targeted `plan-audit` is optional only on an explicit audit request; it remains read-only and must not apply or self-certify corrections.

## Guardrails

- Collect planning, operation, and documentation separately exactly once per request; keep results distinct, without per-task recollection or task-semantic filtering.
- Use the planning result for planning-skill selection. Use the distinct operation and documentation results for post-boundary task assignment; do not swap or combine them.
- Load the collector-winning `task-contract` documentation record before task authoring. Keep that load passive, documentation-only, and non-transitive; it is not an executable task assignment.
- Every executable task has exactly one operation owner and zero to two documentation skills; preserve that class composition while storing names in the flat `skills` array.
- Do not score, rank, rerank, clip, or use lexical fallback.
- Do not manually populate, correct, reorder, or remove `skills`.
- Require an author-selected packet slug in every published root. Never derive, normalize, or locally validate it; defer to the canonical task-packet schema.
- Treat `tasks.json` as the authoritative, editable plan artifact. Generate `tasks.md` only from it; never hand-edit or independently author the Markdown, and require the projection to retain task identity, purposes in order, and dependency edges.
- Fail closed. Leave no partial outputs.
- Planning and documentation skills must be loaded with the skill tool before use. Their loads are passive and non-transitive, not execution assignments; filesystem inspection of `SKILL.md` cannot stand in for a load. Only the assigned operation owner executes each task.
- Preserve source files, source paths, proposal traceability, task field order, and task context.
- Fail closed on an unauthorized proposal-to-plan transition. Never infer proposal acceptance or decision authority. Apply the proposal gate only when `PROPOSAL.md` is present; a standalone plan is not subject to it.
- Do not add a `.plans` dispatch route, a new executor or command, a saved-artifact rewrite, or any execution authorization. Do not rewrite saved artifacts outside the corrected workspace.
- Publication and ordinary correction do not require an audit, a proposal baseline, or a re-audit. A targeted review follows only an explicit audit request.

## Docs

- [Boundary review](reference/boundary-review.md)
- [Writing integration](reference/writing-integration.md)
- [Workspace contract](reference/workspace-contract.md)
- [Task-authoring rules](reference/task-authoring.md)
- [Script contracts](reference/scripts.md)
- Consult the four exact task-contract references named in step 9 through the loaded documentation skill; do not link into another skill's directory. They remain passive and non-transitive and add no workflow or authority.
