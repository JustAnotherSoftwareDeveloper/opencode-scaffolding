# Plan Workspace Contract

## Directory Layout

```text
.plans/<epoch-ms>-<slug>/
  tasks.json
  tasks.md
  <category>/
    <copied-source-file>
```

- `<epoch-ms>` is a 13-digit Unix epoch-millisecond prefix; `<slug>` is a lowercase kebab-case workspace slug (distinct from the packet's internal `slug` when helpful). Never overwrite an existing plan directory.
- Allowed source categories: `analysis`, `research`, `requirements`, `design`, `notes`, and `other`. Create a category directory only when it contains copied files. Copy predecessor `.analysis/` reports into `analysis/`, `.research/` bundle files into `research/`, and `.audit/` reports driving remediation plans into `analysis/` or `other/`.
- `tasks.json` is the authoritative, editable plan artifact conforming to `~/.config/opencode/schemas/task-packet.schema.json`.
- `tasks.md` is a deterministic projection rendered from `tasks.json` via `render-task-markdown`. Never hand-edit `tasks.md`; edit `tasks.json`, validate it, and regenerate `tasks.md`.

## Source Copying and Safety

- Resolve every supplied source path from `$CWD` and confirm it is a regular file inside `$CWD` and outside the new plan directory.
- Follow a symlink only when its resolved target is a regular file inside `$CWD`; copy the target as a regular file.
- Copy every source byte-for-byte without modifying either the original or the copy. Preserve filenames unless a deterministic collision suffix (e.g., `-2`) is needed.
- When `PROPOSAL.md` is supplied, also copy every file declared in its frontmatter `source-documents` from the proposal directory into matching relative category paths so the plan workspace stays self-contained and relative links resolve.

## Standalone vs. Proposal-Linked Mode

- **Standalone mode** (no `PROPOSAL.md` in the source set): No proposal readiness gate applies. Trace requirements to copied source paths with `Source-derived:`; do not use `Proposal-derived:`.
- **Proposal-linked mode** (`PROPOSAL.md` is in the source set): Inspect `PROPOSAL.md`'s frontmatter `status`, `readiness`, and `## Questions` before creating the workspace:
  - Proceed directly when `status: accepted` or `readiness: decision-ready` (with no unresolved blocking `Evidence Gap:` or blocking `Open Question:`).
  - If `readiness: not-ready`, `review-ready`, or unresolved blocking questions/gaps remain: in interactive planning (`planner`), confirm explicitly with the user before creating a plan from an unfinished decision; in non-interactive execution (`worker`), block and report the unresolved items.

## Workspace Verification Checks

Before finishing initial creation or correction, confirm:
- `tasks.json` passes `validate-task-structure` against `~/.config/opencode/schemas/task-packet.schema.json`;
- `tasks.md` lists every task `taskId`, `purpose`, and `dependencies` edge in the exact order of `tasks.json`;
- every copied source file exists unchanged and all links inside the plan use relative paths; and
- no temporary draft file remains in the workspace.
