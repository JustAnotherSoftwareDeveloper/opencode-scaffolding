# Script Contracts

During initial creation, skill step 13 writes the completed draft to a `mktemp` file.
Run `init-task-packet` with that populated `DRAFT_PATH`; the sequence stops on a
publication error and removes the draft on success or failure. Move the published
packet to `tasks.json`, validate the state file, then render `tasks.md` from it.
Run the initial-publication sequence from the workspace directory (`$PLAN_DIR`).

```bash
status=0
PUBLISHED_PATH="$(uv run --project ~/.config/opencode/scripts/python init-task-packet \
  --output-dir "$PLAN_DIR" < "$DRAFT_PATH")" || status=$?
rm -f -- "$DRAFT_PATH" || status=2
[ "$status" -eq 0 ] || exit "$status"
mv "$PUBLISHED_PATH" "$PLAN_DIR/tasks.json" || exit
uv run --project ~/.config/opencode/scripts/python validate-task-structure \
  --state-file "$PLAN_DIR/tasks.json" \
  --schema ~/.config/opencode/skills/breakdown-tasks/schema/task-packet.schema.json \
  --auto-fix
uv run --project ~/.config/opencode/scripts/python render-task-markdown \
  --input "$PLAN_DIR/tasks.json" \
  --output "$PLAN_DIR/tasks.md"
```

`DRAFT_PATH` is the caller's populated temporary draft from skill step 13, removed
after publication. `PUBLISHED_PATH` is the path printed by `init-task-packet`.
Validation uses the state-file form only; do not combine a positional input path with
`--state-file`.

## Bounded Correction

For a bounded plan-owned correction from a caller request or optional findings,
work in the existing `$PLAN_DIR` and change only its `tasks.json` and `tasks.md`.
The request, a supplied finding extract, or an optional audit report defines what
may change. Proposal linkage is context only: the same sequence applies to a
standalone plan and to a proposal-linked plan, and neither mode requires a proposal
baseline.

Validate the existing `tasks.json` in place without automatic edits:

```bash
uv run --project ~/.config/opencode/scripts/python validate-task-structure \
  --state-file "$PLAN_DIR/tasks.json" \
  --schema ~/.config/opencode/skills/breakdown-tasks/schema/task-packet.schema.json
```

Inspect any errors and diff, apply only the fixes the request or exact finding IDs
authorize, and retry until validation succeeds. Block if a required fix falls
outside plan-writer's write scope.

After validation succeeds, regenerate only that workspace's existing `tasks.md` from
the authoritative `tasks.json`:

```bash
uv run --project ~/.config/opencode/scripts/python render-task-markdown \
  --input "$PLAN_DIR/tasks.json" \
  --output "$PLAN_DIR/tasks.md" \
  --overwrite
```

`--overwrite` is limited to the existing rendered task document in the same plan
workspace. It is not used for initial publication or to replace any other artifact.

A proposal baseline, an audit report, an audit manifest, and a fresh re-audit are
not correction preconditions, and correction never republishes the packet or creates
a new plan workspace. A targeted `plan-audit` is optional only when the caller
requests it and is never a routine step. These steps add no command or flag beyond
the existing validator and renderer options shown above.
