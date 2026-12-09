# Validation Checklist

The root `check-skill` gate is the completion check. Run it once after the last
write, then review separately. The gate's owning CLIs apply the rule conditions, and
`skill-authoring-guide -> reference/progressive-disclosure.md` states them; load
`skill-authoring-guide` through the skill tool before relying on those rule
conditions. This checklist records workflow evidence and does not restate them.

## Completion Gate

- Confirm the effective repository root is the directory that contains the root
  `Makefile` and the selected `skills/<name>/` workspace.
- Run the gate once after the last write:

  ```sh
  make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'
  ```

  When the change declares required disclosure details, add `REQUIRE` with their exact
  skill-relative paths:

  ```sh
  make -C <effective-repo-root> check-skill 'SKILL=skills/<name>' 'REQUIRE=reference/a.md:reference/b.md'
  ```

  Quote assignments that contain spaces.
- Record the effective root, selected workspace, exact input, and exit result. Report
  diagnostics only when the run emits them.
- A reference-only change rechecks the owning `SKILL.md` and every selected document,
  not only the edited reference.
- A nonzero exit, or missing, unknown, stale, or mismatched evidence, blocks
  completion. Fix the state and rerun the gate against the new state; an earlier,
  partial, or differently rooted run does not pass.
- A verified silent zero passes the automated stage. Human review remains separate and
  covers the review-only items and the prose judgments the gate does not decide, such
  as meaning, clarity, and discoverability.

The gate includes its own selected-document Markdown lint; do not add a separate
per-file lint step.

## Retained Compatibility And Inventory

These commands remain until their projections switch. They are not the completion gate
and do not replace it.

```sh
uv run --project scripts/python validate-skill-meta <paths>
uv run --project scripts/python python -m cli.validate_skill_md skills/<name>/SKILL.md
make -C scripts/shell validate-skill-meta
```

The last command is the existing shell sweep over `skills/*/SKILL.md`; it also runs
from the shell `lint` target. Do not fall back to an old validator when the gate fails.
