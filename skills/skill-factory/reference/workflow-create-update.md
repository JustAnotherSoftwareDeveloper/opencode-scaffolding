# Skill Factory Create And Update Workflow

This reference is the single normative procedure for creating or updating one skill
workspace at `skills/<name>/`. The entrypoint states the owned result and required
loads; this file states the procedure, the authoring evidence, the blockers, and the
commands. Do not restate this procedure in the entrypoint or in a template.

The workflow writes only the target skill workspace. It reads
`skill-template-library` as passive context and never edits or maintains
template-library content.

## Required Loads

1. Load `skill-authoring-guide` with the skill tool and read the canonical references
   that apply: frontmatter, grouped tags, trigger evaluation, authoring style, and
   progressive disclosure. Use `skill-authoring-guide -> reference/cross-references.md`
   for cross-skill pointer syntax. The guide owns authoring policy. Reading a skill's
   `SKILL.md` from disk never replaces its skill-tool load.
2. Load `skill-template-library` once with the skill tool. This is a single named
   passive load: it reads no files automatically and grants no write, execution,
   delegation, or transitive authority. After the load, read the exact template for the
   selected class:
   - `skills/skill-template-library/templates/operation.SKILL.template.md`
   - `skills/skill-template-library/templates/documentation.SKILL.template.md`
   - `skills/skill-template-library/templates/inline.SKILL.template.md`
   - `skills/skill-template-library/templates/delegated.SKILL.template.md`
   - `skills/skill-template-library/templates/planning.SKILL.template.md`

   For a reference-only workflow document, also read
   `skills/skill-template-library/templates/common-workflow.md`.
3. Load `markdown-writing-guide` only when a canonical packet declares it and it loads
   successfully, or for direct use outside a canonical packet when prose is authored or
   substantively revised. Before drafting in those cases, read
   `markdown-writing-guide -> reference/writing-quality.md`. Do not self-load an
   undeclared guide; the task author resolves its fit within the packet's
   two-documentation-skill maximum.

Read any additional class or maintenance reference from its canonical owner as passive
context. It does not replace this procedure.

## Procedure

1. Normalize the request. Identify the skill name, owned request, class, inputs,
   outputs, nearest neighboring skills, and the exact class-template path from Required
   Loads. For an update, read every existing file in the target skill directory before
   editing. For a create, confirm no existing workspace is being replaced. Stop with the
   `Required input missing` blocker when the owned request, class, inputs, or outputs
   cannot be normalized, or when the request spans more than one workspace.
2. Record the binding source for each profile decision. Field names, bounds, and
   optionality come from `skill-authoring-guide -> reference/frontmatter-rules.md`;
   grouped tags and triggers come from `skill-authoring-guide ->
   reference/tagging-guide.md` and `skill-authoring-guide ->
   reference/trigger-evaluation.md`; new-workspace decisions come from
   `skill-template-library -> reference/selection-profile.md`. Do not copy those rules
   here.
3. Set the profile. Write the required top-level fields `name`, `description`,
   `selection`, and `class`. Set `selection.role` to `owner`, `support`, or `reference`,
   then add only the grouped tags that change a selection decision. Add
   `selection.aliases`, `use_when`, `not_for`, and `supports` only when they improve
   direct selection. Record the four new-workspace decisions through those fields:
   trigger (`description` plus `selection.use_when`), non-trigger
   (`selection.not_for`), ownership role (`selection.role`), and scope
   (`selection.use_when`, `selection.not_for`, `tags.constraints`, and
   `tags.environments`). `use_when` and `not_for` remain optional to the schema but are
   required authoring decisions for a new workspace. Do not add `schema_version`,
   `cues`, `relationships`, `facets`, `routing`, `location`, `score`, `rank`, or
   `threshold`. Existing workspaces are not retroactively failed; bring one to the
   current contract only when it is deliberately revised.
4. Decide the structure before drafting. Name the main path and the mandatory content
   that stays in `SKILL.md`: selection and purpose, the owned outcome, the common-path
   start, mandatory gates and qualifications, the output shape or location, and any rule
   a reader needs to start or complete the common path. List the material that moves to
   references and the distinct reader, task, depth, or maintenance reason for each move;
   typical moves are conditional branches, exhaustive schemas and examples, fixtures,
   history, and maintenance or migration procedures. When references exist, require a
   one-hop route with a descriptive label and a stated use condition. No universal
   `## References` section or fixed placement applies; the class template's own index
   label may be used. Confirm no mandatory common-path rule is hidden in a reference and
   no canonical rule is duplicated. Apply
   `skill-authoring-guide -> reference/progressive-disclosure.md`; do not restate its
   rule statuses or budgets.
5. Write the body for the selected class. Operation, delegated, and inline workspaces
   keep numbered execution steps; planning and documentation workspaces add none.
6. Apply the class template and copy test. Identify every normative template,
   frontmatter block, snippet, or example the workspace reproduces. Handle
   template-marked illustrative or optional parts only as their labels direct.
   - **Raw copy test.** Reproduce each normative surface exactly as it appears in the
     library, substituting only the placeholders the template declares or applying the
     declared omit handling for an optional slot. Do not repair normative text. Parse
     every copied fenced YAML block with the project YAML parser and validate every
     copied skill surface with the validators in step 8. Record the source path, every
     declared substitution or omission, and the exact command and result. A raw copy or
     declared-slot failure blocks; do not repair it silently.
   - **Final instantiation.** After the raw copy test passes, produce the final
     workspace. Apply template-marked non-copy handling: omit notes the template
     explicitly marks for removal and handle explicitly optional or illustrative parts
     as their labels direct. Any other change, including replacing a template-oriented
     instructional sentence with concrete prose, is an authored change; validate it as
     the resulting artifact with the same validators and per-file lint. Never report
     authored or adapted content as a verbatim copy.
   - **Authoring evidence.** Record both stages, not as approval: the raw source and
     declared substitutions or omissions, the template-marked non-copy handling, any
     authored changes, and the final artifact path that passed validation. Every
     permitted difference from the raw copy is template-marked or recorded as an
     authored change; no unmarked exception exists.
7. Reconcile decisions and claims once. For every decision with two candidate statements,
   record one item: the decision, each candidate statement with its file and section, the
   single binding source with its file and section, and the resolution or an open review
   dependency. Two readers must reach the same answer without reading-order dependence;
   do not average, merge, or keep both statements as normative. Then map every operative
   claim that uses "must", "required", or "every" to the check that decides it: a
   validator, a parse, the copy test, or an explicit judgment item, with result pass,
   fail, or judgment open. A claim with no executable check maps to an explicit judgment
   item; do not imply deterministic enforcement. If no single binding source can be
   identified, report an open review dependency rather than completion. Both records are
   authoring evidence, not approval.
8. Validate. Run both validators on every changed `SKILL.md`:

   ```sh
   node scripts/validate-skills.js skills/<name>/SKILL.md
   uv run --project scripts/python python -m cli.validate_skill_md skills/<name>/SKILL.md
   ```

   Parse every changed fenced YAML block with the project YAML parser. Run Markdown lint
   per file on each modified Markdown file:

   ```sh
   bun run --cwd ~/.config/opencode/scripts/node lint:md -- <path>
   ```

   That lint is a per-file check, not a repository-wide gate. Pass an absolute path, or a
   path resolved from the lint command's working directory
   (`~/.config/opencode/scripts/node`); a repository-relative path does not resolve from
   the repository root. Both validators must pass, including the class step shape from
   step 5.
9. Review and complete. Perform a separate human review of the structure decision,
   semantic form choice, trigger discrimination, and reconciliation adequacy. A judgment
   item left open is a review dependency, not completion. Validators and lint do not
   establish prose clarity, comprehension, navigation quality, or task success.

## Create And Update Differences

Only these actions differ:

- Create establishes a new selection profile and the four new-workspace decisions. Update
  re-derives only the affected profile and preserves content outside the requested
  change.
- Create writes a new workspace. Update replaces obsolete metadata with the current
  profile shape and does not carry forward routing, registry, scoring, location,
  version, or schema-version migration data; it updates affected examples and evaluation
  cases together with the profile.
- Bring an existing workspace to the current contract only when it is deliberately
  revised; do not retroactively fail an untouched workspace.

## Named Blockers

Stop before producing an unverified workspace and report one of these blockers:

- `BLOCKED: Template library unavailable — <path or reason>` when the passive load or
  the exact class template cannot be read.
- `BLOCKED: Copy test failed — <path> — <parse or validation error>` when a reproduced
  normative surface does not parse, validate, or substitute.
- `BLOCKED: Required input missing — <reason>` when the owned request, class, inputs, or
  outputs cannot be normalized.
