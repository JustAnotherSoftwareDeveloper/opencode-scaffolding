# Snippets

Store reusable, class-neutral blocks in `snippets/` for use by templates and
generated skills.

- The required profile skeleton uses `name`, `description`, `selection`, and `class`.
- Grouped tags answer what the skill does, consumes, produces, concerns, runs in,
  and refuses.
- `use_when`, `not_for`, and `supports` are semantic profile fields, not
  dispatch instructions or execution steps.

Class-specific frontmatter examples live in `templates/*.SKILL.template.md`.
The profile contract is indexed in `schemas/index.md`.

Both snippet entries below are illustrative templates, not normative workspace
content. Replace every `<...>` placeholder with the concrete name or path declared
by the containing skill before use; an unresolved placeholder is not a valid
invocation. The generic and Node snippets use `<script-name>` for the registered
Node script key and `<file-stem>` for the CLI filename stem; the key and stem can
differ (the `lint:md` key runs `src/cli/lint-md.ts`).

- `snippet-script-invocation.md` — Illustrative Markdown template for invoking a
  Python, Node, or Shell script from a skill.
  Usage: a skill procedure references this snippet when it needs to call a script step.
- `snippet-node-script-invocation.md` — Illustrative Markdown template for invoking a
  Node script with `bun run --cwd` from a skill.
  Usage: a skill procedure references this snippet when it needs to call a Node script step.

Entries are plain text or code blocks, with no external links.
