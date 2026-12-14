# Create And Update Workflow

This reference defines the procedure for creating or updating one skill workspace at
`skills/<name>/`. Write only inside that target workspace; keep `skill-template-library`
read-only.

## Required Loads

1. Load `skill-authoring-guide` with the skill tool and read the references that apply:
   `frontmatter-rules.md`, `tagging-guide.md`, `authoring-style.md`,
   `progressive-disclosure.md`, and (for updates or migrations)
   `maintenance-and-migration.md`.
2. When creating a new skill or restructuring one, load `skill-template-library` with
   the skill tool and read only the matching class template:
   - `skills/skill-template-library/templates/operation.SKILL.template.md`
   - `skills/skill-template-library/templates/documentation.SKILL.template.md`
   - `skills/skill-template-library/templates/inline.SKILL.template.md`
   - `skills/skill-template-library/templates/delegated.SKILL.template.md`
   - `skills/skill-template-library/templates/planning.SKILL.template.md`
   - `skills/skill-template-library/templates/common-workflow.md` (reference-only
     workflow docs)
3. Load `markdown-writing-guide` when authoring or revising prose in direct use, or rely
   on it inside a canonical packet only when declared and already loaded. Read
   `markdown-writing-guide -> reference/writing-quality.md` before drafting.

## Procedure

1. **Normalize the request.** Identify the skill `name`, owned outcome, `class`, inputs,
   outputs, and nearest neighboring skills. For an update, read every existing file in
   `skills/<name>/` first and preserve unrelated customizations. For a create, confirm
   no existing workspace is being overwritten. Return `BLOCKED: Required input missing`
   if the owned outcome, class, or target workspace cannot be determined, or if the
   request spans multiple workspaces.
2. **Design the selection profile and disclosure layout.**
   - Write `name`, `description`, `selection`, and `class` per
     `skill-authoring-guide -> reference/frontmatter-rules.md` and `tagging-guide.md`.
     Include `use_when` and `not_for` on every new skill; omit unused optional fields.
     On updates, remove obsolete routing, cue, facet, registry, or scoring fields.
   - Decide what stays on the common path in `SKILL.md` versus what moves to one-hop
     `reference/` files per `skill-authoring-guide -> reference/progressive-disclosure.md`.
     Keep short, cohesive skills in a single `SKILL.md`.
3. **Draft the workspace from the class template.**
   - Instantiate the matching class template, replacing every `<<...>>` placeholder and
     removing template-only notes.
   - Keep numbered execution steps in active classes (`operation`, `delegated`, `inline`)
     and none in passive `SKILL.md` files (`planning`, `documentation`).
   - Apply `skill-authoring-guide -> reference/authoring-style.md`: assume high baseline
     intelligence, match degrees of freedom to fragility, lead with concrete gotchas and
     short examples, prefer positive directives, keep `TABLE-001` (no live Markdown
     tables), and ensure worker compatibility (no "ask before editing" or brittle
     point-version halts in `operation`/`delegated` skills).
4. **Verify trigger discrimination.** Check the frontmatter against positive requests,
   near-miss neighbor prompts, and unrelated prompts per
   `skill-authoring-guide -> reference/trigger-evaluation.md`. Adjust the smallest line
   that causes overlap.
5. **Run the completion gate once, after the last write.** This applies to every create,
   update, maintenance, or migration edit, including a documentation-only change. Resolve
   the effective repository root (containing the root `Makefile` and `skills/<name>/`)
   and run:

   ```sh
   make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'
   ```

   Add `REQUIRE` only for operative disclosure files newly created or rewired in this
   run that a reader must open:

   ```sh
   make -C <effective-repo-root> check-skill 'SKILL=skills/<name>' 'REQUIRE=reference/a.md:reference/b.md'
   ```

   Quote assignments containing spaces. Record the effective root, workspace, exact
   command, and observed exit code. A silent zero passes the automated stage. A nonzero
   exit, or missing, unknown, stale, or mismatched evidence, blocks completion. A run
   before the last write, a partial run, or a run on different input does not pass. Fix
   the workspace and rerun the gate. Do not fall back to an old validator when the gate
   fails.
6. **Review effectiveness.** Separately verify instruction clarity, token economy,
   discoverability, and worker usability; `check-skill` validates structure and metadata
   only.

## Named Blockers

- `BLOCKED: Template library unavailable — <path or reason>` when the required class
  template cannot be read.
- `BLOCKED: Completion gate failed — <root> — SKILL=<workspace> — <evidence>` when the
  post-write `check-skill` gate exits nonzero or evidence is stale or missing.
- `BLOCKED: Required input missing — <reason>` when the skill name, owned outcome,
  class, or single-workspace scope cannot be normalized.
