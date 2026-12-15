# Plan Writer Script Contracts

Run every command from the **target repository root** using `--project ~/.config/opencode/scripts/python` so workspace-relative paths resolve cleanly.

## Initial Publication

Write the complete draft packet JSON to a temporary file (`DRAFT_PATH="$(mktemp "${TMPDIR:-/tmp}/opencode-plan.XXXXXX.json")"`), then publish atomically to `$PLAN_DIR/tasks.json`, validate, and render `tasks.md`:

```bash
status=0
uv run --project ~/.config/opencode/scripts/python init-task-packet \
  --output-file "$PLAN_DIR/tasks.json" < "$DRAFT_PATH" || status=$?
rm -f -- "$DRAFT_PATH" || status=2
[ "$status" -eq 0 ] || exit "$status"

uv run --project ~/.config/opencode/scripts/python validate-task-structure \
  --state-file "$PLAN_DIR/tasks.json" \
  --schema ~/.config/opencode/schemas/task-packet.schema.json \
  --auto-fix

uv run --project ~/.config/opencode/scripts/python render-task-markdown \
  --input "$PLAN_DIR/tasks.json" \
  --output "$PLAN_DIR/tasks.md"
```

- `init-task-packet --output-file` validates against `schemas/task-packet.schema.json` and writes atomically without overwriting an existing file.
- `validate-task-structure` exit codes: `0` without `"fixed": true` = valid; `0` with `"fixed": true` = reread `$PLAN_DIR/tasks.json` and re-run to confirm clean exit; `1` = structural errors on stderr (fix and retry); `2` = unrecoverable (block).
- Do not pass `--overwrite` to `render-task-markdown` during initial creation.

## In-Place Bounded Correction

Validate the edited `$PLAN_DIR/tasks.json` **without** `--auto-fix`, then regenerate `$PLAN_DIR/tasks.md` with `--overwrite`:

```bash
uv run --project ~/.config/opencode/scripts/python validate-task-structure \
  --state-file "$PLAN_DIR/tasks.json" \
  --schema ~/.config/opencode/schemas/task-packet.schema.json

uv run --project ~/.config/opencode/scripts/python render-task-markdown \
  --input "$PLAN_DIR/tasks.json" \
  --output "$PLAN_DIR/tasks.md" \
  --overwrite
```

Limit `--overwrite` strictly to `$PLAN_DIR/tasks.md` inside the corrected workspace.
