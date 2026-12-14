---
name: breakdown-tasks
description: "Use when decomposing a user request into cohesive, verifiable task packets grounded in planning skills and repository evidence."
selection:
  role: owner
  tags:
    actions: [decompose, plan breakdown]
    inputs: [user request, correction diagnosis]
    outputs: [canonical task packet JSON]
    topics: [task decomposition, slicing, skill assignment]
    constraints: [cohesive verifiable slices, planning-skill guided]
  use_when: [a request must be decomposed into worker-ready tasks under .tasks/]
  not_for: [executing an existing task packet, authoring a .plans/ workspace]
class: delegated
---

# Decompose Requests Into Worker-Ready Task Packets

Turn a user request (and any focused correction diagnosis) into a canonical, repository-grounded `.tasks/<timestamp>-<slug>.json` packet conforming to `~/.config/opencode/schemas/task-packet.schema.json`.

## Input Contract

Read and normalize `PURPOSE` and `DETAILS`, preserving the request's scope, constraints, source files, and expected outcome. Block before side effects if either `PURPOSE` or `DETAILS` is missing. When correction feedback is present, fix the diagnosed defect without altering the user's underlying intent.

## Execution

1. **Collect and load relevant planning skills.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class planning
   ```

   Capture stdout as a JSON array (`name`, `description`, `selection`, `class`, `path`, `source`). Block on non-zero exit. Select every materially relevant `class: planning` skill for the request and load each via the `skill` tool — reading `SKILL.md` does not substitute for loading it. Record all loaded names in `planningContext.planningSkills` (an empty array is valid only when no planning skill applies). Block on an absent winner, stale path, or load failure.

2. **Inspect the repository before slicing.** Use `read`, `glob`, and `grep` to verify actual file paths, module boundaries, conventions, existing tests, and verification commands. Ground every file path, assumption, and contract in observed repository evidence rather than guesses.

3. **Design cohesive, verifiable task slices.** Apply the loaded planning skills' domain boundaries and [Slicing and Granularity](reference/slicing-and-granularity.md) to draft the packet without `skills`:
   - Choose an author-selected kebab-case `slug` and write a concise `summary`.
   - Populate `planningContext`: `planningSkills`, explicit `assumptions` (defaults the orchestrator should review or clarify if risky), and `sharedContracts` (cross-task invariants, data shapes, flags, or conventions).
   - Draft ordered `tasks[]`, each with a stable `taskId`, single `purpose`, grounded `context` (including explicit non-goals), concrete `contracts`, starting `filesToRead`, suggested `filesToWrite`, numbered `executionInstructions` (1–10 steps), runnable local `verification` checks, exact `expectedOutput`, and explicit `dependencies` (`{ taskId, handoff }`).
   - Prefer cohesive vertical slices that own their local verification over micro-splitting every verb. Split on genuine architectural seams, discovery-before-implementation dependencies, distinct owning `operation` skills, cross-task integration verification, or context/blast-radius limits.

4. **Collect operation and documentation skills and assign.** Run each collector once:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   Block on non-zero exit. Follow [Skill Assignment](reference/skill-assignment.md) to populate each task's flat `skills` array with exactly one `class: operation` owner (specialized match or collector-winning `generic-executor`) plus zero to two materially relevant `class: documentation` skills. Do not reshape accepted task slices just to fit a skill, and do not blindly load every assigned documentation skill during decomposition — inspect a candidate's `SKILL.md` only when its collector metadata is insufficient to confirm fit.

5. **Write draft and publish atomically.** Create a temporary file via `mktemp "${TMPDIR:-/tmp}/opencode-breakdown.XXXXXX.json"`, write the complete canonical root JSON there, and publish from the workspace root:

   ```bash
   uv run --project ~/.config/opencode/scripts/python init-task-packet \
     --output-dir .tasks < "$DRAFT_PATH" || status=$?
   rm -f -- "$DRAFT_PATH" || status=2
   exit "${status:-0}"
   ```

   Capture the printed workspace-relative path as `PUBLISHED_PATH`. Block on non-zero exit.

6. **Validate structure.** Run from the workspace root:

   ```bash
   uv run --project ~/.config/opencode/scripts/python validate-task-structure \
     --state-file "$PUBLISHED_PATH" \
     --schema ~/.config/opencode/schemas/task-packet.schema.json \
     --auto-fix
   ```

   - Exit `0` without `"fixed": true` → done.
   - Exit `0` with `"fixed": true` → reread `$PUBLISHED_PATH`, confirm each task still has one `operation` owner plus zero to two `documentation` skills, and re-run validation to confirm clean exit.
   - Exit `1` or `2` → diagnose the structural error, fix the JSON, and re-validate (block if unrecoverable).

## Output Contract

Return the hybrid report conforming to `~/.config/opencode/schemas/worker-result.schema.json`:

- In the fenced `json` envelope: set `skillsLoaded.owner` to `"breakdown-tasks"`, list loaded planning skills in `skillsLoaded.planning`, list any loaded documentation skills in `skillsLoaded.documentation`, record the created `.tasks/*.json` file in `fileChanges`, and record `validate-task-structure` output in `verification`.
- Under `## Deliverable`: output **only** the relative `.tasks/<timestamp>-<slug>.json` path (no backticks or commentary), or `None` when `status` is `"BLOCKED"`.

## Gotchas & Guardrails

- **Run from the workspace root:** Always pass `--project ~/.config/opencode/scripts/python` so `.tasks/` resolves inside the target repository, not inside `~/.config/opencode`.
- **Never fabricate timestamps:** `init-task-packet` generates the epoch-millisecond prefix automatically from your `slug`; do not hand-construct `.tasks/` filenames.
- **No overlapping unserialized writes:** If two tasks write the same file, the later task must declare a `dependencies` entry on the earlier writer (and list that file in `filesToRead`).
- **Keep planning skills passive:** Loaded planning skills guide decomposition and are reported in `planningContext.planningSkills` and `skillsLoaded.planning`; never put a `class: planning` skill inside any task's `skills` array.
- **Fail closed:** Never publish partial output, never hide collector/load failures behind `generic-executor`, and never invent repository paths without inspecting the repo.

## References

- [Slicing and Granularity](reference/slicing-and-granularity.md) — code-scaling slice boundaries, contracts, verification ownership, and worked examples.
- [Skill Assignment](reference/skill-assignment.md) — collector-winning identity, operation ownership, and documentation fit criteria.
