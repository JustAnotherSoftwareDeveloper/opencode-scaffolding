# Gotchas

- **Obsolete frontmatter is retained** — Replace it with the current `name`,
  `description`, `selection`, and `class` fields; do not preserve the old shape as
  compatibility data.
- **Tags describe implementation** — Rewrite them as request-facing actions,
  inputs, outputs, topics, environments, or constraints.
- **Conditions become a second tag list** — Keep `use_when` and `not_for` concise
  and conditional.
- **Template work is mixed into maintenance** — Send template-library changes to
  the separate template workflow.
- **Historical material is treated as active guidance** — Preserve it when
  required, but exclude it from active inventory validation.
- **The gate is run before the last write** — A run before the final edit, a partial
  run, or a run on different input is staging evidence, not completion. Rerun after the
  last write.
- **A silent zero is treated as full completion** — It passes the automated stage only;
  the separate human review still decides meaning, clarity, and review-only items.
- **Missing or stale evidence is accepted** — A nonzero exit, or missing, unknown,
  stale, or mismatched evidence, blocks. Fix the state and rerun against the new state.
- **A reference-only change checks only the reference** — Recheck the owning `SKILL.md`
  and every selected document.
- **The gate is bypassed with an old validator** — Do not fall back to an old validator
  when the gate fails; fix the workspace and rerun the gate.
- **The shell sweep is dropped** — Keep `make -C scripts/shell validate-skill-meta` and
  the shell `lint` call until a separately accepted replacement exists.
- **Compatibility commands are treated as the gate** — The metadata and shape
  compatibility commands remain, but they do not replace the gate.
- **Rule conditions are copied into guidance** — Point to the gate and the authoring
  policy instead of restating conditions.
