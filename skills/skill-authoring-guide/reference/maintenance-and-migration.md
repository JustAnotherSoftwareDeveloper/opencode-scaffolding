# Maintenance And Migration

Use this reference when updating existing skills, migrating legacy metadata, or running
completion and inventory validation.

## Updating An Existing Skill

1. Read every file in `skills/<name>/` before editing so existing customizations and
   local contracts stay intact.
2. Scope the edit tightly (single file, references only, or full workspace) and leave
   unrelated files untouched. Keep `skill-template-library` edits separate.
3. Reconcile frontmatter to the current contract (`name`, `description`, `selection`,
   `class`) and remove obsolete routing, cue, facet, registry, scoring, or version fields
   rather than translating them into tags.
4. Run the completion gate once, after the last write. For a reference-only change,
   recheck the owning `SKILL.md` and every selected document, not only the edited
   reference.
5. Record the gate command and exit result, then perform a separate human review for
   clarity and effectiveness.

## Completion Gate

Run from the effective repository root (containing the root `Makefile` and
`skills/<name>/`):

```sh
make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'
```

Add `REQUIRE` only for operative disclosure files newly created or rewired in this run
that a reader must open:

```sh
make -C <effective-repo-root> check-skill 'SKILL=skills/<name>' 'REQUIRE=reference/a.md:reference/b.md'
```

- Quote assignments containing spaces.
- A reference-only change rechecks the owning `SKILL.md` and every selected document, not
  only the edited reference.
- A verified silent zero passes the automated stage. Human review remains separate for
  instruction quality and review-only checks.
- A nonzero exit, stale run (before the last write), or mismatched input blocks
  completion. Fix the workspace and rerun `check-skill`; never fall back to an older
  validator.
- `check-skill` already runs Bun's Markdown skill profile; do not add a separate per-file
  lint step.

## Full-Inventory Validation

After migrating multiple skills, run the repository-wide metadata sweep from the
repository root:

```sh
make validate-skill-meta
```

To check a subset of `SKILL.md` files directly without running the full `check-skill`
gate:

```sh
uv run --project scripts/python validate-skill-meta <paths>
```

`check-skill` enforces `FM-001`, `BODY-001`, `STEP-001`, `ROLE-001`, `LINK-001`,
`REF-001`, `ROUTE-001`, `SCRIPT-001` (zero executable scripts under `skills/`),
`PLACE-001`, and `TABLE-001`.

Historical reports and archives under `.analysis/`, `.proposals/`, `.plans/`, and
`archive/` are preserved as history, not active skill guidance.

## Common Maintenance Pitfalls

- **Running `check-skill` before the final edit:** Any later write invalidates earlier
  gate output. Always run once after the last write.
- **Checking only an edited reference file:** Always pass the owning skill workspace
  (`SKILL=skills/<name>`) so `SKILL.md`, links, and routes are rechecked together.
- **Retaining obsolete frontmatter:** Replace old routing/facet/cue schemas outright;
  do not keep them as compatibility data.
- **Writing implementation-facing tags:** Tags describe the user request, inputs, and
  outputs — not internal script names or implementation details.
- **Turning `use_when`/`not_for` into a second tag list:** Keep them as short,
  discriminative conditions against nearest neighboring skills.
- **Mixing template edits into skill maintenance:** Edit `skill-template-library` in its
  own bounded task.
- **Treating a silent zero as full review:** `check-skill` verifies structure and
  metadata only; always check clarity, token bloat, and worker compatibility separately.
