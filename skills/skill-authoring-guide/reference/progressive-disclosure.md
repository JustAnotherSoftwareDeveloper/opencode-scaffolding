# Progressive Disclosure And Conformance Rules

Keep `SKILL.md` lean and scannable so the agent gets everything needed for the common
path in one load without burning context on optional depth.

## How Loading Works

The skill tool returns `SKILL.md`. Supporting files in the skill directory are loaded
only when the agent explicitly opens them. Cross-skill pointers (`skill -> path`) require
an explicit skill-tool load of that target skill; see
[Skill Cross-References](cross-references.md).

## Keep Or Split Deliberately

Keep a short, cohesive skill in a single `SKILL.md` (aim for ~50–150 lines; treat 500
lines as a hard upper bound). Do not split a skill just to imitate a larger one.

Keep on the main path (`SKILL.md`):

- Selection profile, purpose, and owned outcome.
- Core workflow steps, mandatory gates, and real `BLOCKED:` conditions.
- Output shape/location and high-frequency gotchas.

Move to local `reference/` files only when keeping them inline would crowd the common
path:

- Conditional branches and specialized variants.
- Exhaustive schemas, field catalogs, and extended examples.
- Fixtures, migration notes, and deep reference tables (rendered as lists).

When references exist, link every operative reference directly from `SKILL.md` (or via
one populated index) with a label explaining what it contains and when to read it. State
each binding rule once in its owning file; never hide a mandatory common-path rule inside
a reference.

## Automated Gate (`make check-skill`)

Run `make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'` (with optional
`'REQUIRE=reference/a.md:reference/b.md'`) after the last write. The gate composes
Python structural checks and Bun Markdown checks over the skill's `SKILL.md` and
non-excluded Markdown files (templates, schemas, fixtures, examples, assets, and
generated files are excluded). Errors fail the gate; warnings exit zero.

Python-owned rules:

- **`FM-001` (Error):** `SKILL.md` exists with valid required frontmatter (`name`
  matching directory, `description`, `selection`, `class`) and allowed types/bounds.
- **`BODY-001` (Error):** `SKILL.md` has a nonempty body after frontmatter.
- **`STEP-001` (Error):** Active classes (`operation`, `delegated`, `inline`) contain
  numbered steps in `SKILL.md`; passive classes (`planning`, `documentation`) contain
  none (explanatory ordered lists are allowed inside references).
- **`ROLE-001` (Error):** `planning` and `documentation` skills use `selection.role:
  reference`.
- **`LINK-001` (Error):** Relative Markdown links resolve to existing files inside the
  same skill workspace (no broken links, no symlink escapes, no sibling-skill links).
- **`REF-001` (Error):** Cross-skill pointers follow `skill-name -> path[#anchor]` syntax
  and target an existing passive (`planning` or `documentation`) skill and file.
- **`ROUTE-001` (Warning; Error if in `REQUIRE`):** Operative disclosure docs are
  reachable from `SKILL.md` in one hop (or two hops via a populated index).

Bun-owned rules:

- **`PLACE-001` (Error):** Live prose contains no unresolved `<<...>>` placeholder.
- **`TABLE-001` (Error):** Live prose contains no Markdown tables (no path exemption;
  fenced samples are allowed).

## Review-Only Checks

These items are checked during human or `skill-reviewer` review, not by `check-skill`:

- **`H1-001`:** Exactly one H1 per file.
- **`HEAD-001`:** ATX headings, no skipped levels, Title Case below H1, headings do not
  restate the skill name, and cited heading anchors resolve.
- **`STEP-002`:** Consecutive unique numbering in ordered lists.
- **`DISC-001`:** Entry-point scannability and keep-or-split judgment (no fixed numeric
  line gate).
- **`DISC-002`:** No copied 3+ sentence blocks duplicated between `SKILL.md` and
  references.
- **Centralized scripts only:** Skill directories under `skills/<name>/` must not contain
  executable script files (`.py`, `.ts`, `.js`, `.mjs`, `.cjs`, `.sh`, `.bash`, or
  `.bats`); all deterministic helper scripts live exclusively in centralized
  `scripts/{python,node,shell}/` (non-executable templates inside skills use `.tmpl`).
- **Instruction effectiveness:** Token-cost discipline, baseline-intelligence filtering,
  worker compatibility, positive framing, and clear trigger discrimination.
