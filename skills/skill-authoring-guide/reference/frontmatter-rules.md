# Selection Profile Fields

Every `SKILL.md` starts with YAML frontmatter containing four required top-level fields:
`name`, `description`, `selection`, and `class`.

```yaml
---
name: example-skill
description: "Use when producing a specific result for a specific request."
selection:
  role: owner
  tags:
    actions: [produce]
    inputs: [source material]
    outputs: [validated result]
    topics: [target subject]
    environments: [repository]
    constraints: [deterministic]
  use_when:
    - the request matches the owned operation
  not_for:
    - the request belongs to a neighboring skill
  supports: [related-skill]
class: operation
---
```

## Required Fields

- `name`: lowercase letters, numbers, and single hyphens; matches the skill directory;
  max 128 characters. Keep `name` stable after publication.
- `description`: one trimmed, single-line trigger statement in third person (max 1024
  characters) naming what the skill does and when to invoke it.
- `selection.role`: `owner` (directly fulfills the request), `support` (contributes a
  bounded capability to another skill), or `reference` (passive context; required for
  `planning` and `documentation`).
- `selection.tags`: at least one non-empty group from `actions`, `inputs`, `outputs`,
  `topics`, `environments`, `constraints`.
- `class`: one of `operation`, `delegated`, `inline`, `planning`, or `documentation`.

## Optional Fields And New-Workspace Policy

Within `selection`, `aliases`, `use_when`, `not_for`, and `supports` are optional to the
schema. For any **new** skill workspace, include `use_when` and `not_for` so selection
boundaries are explicit against neighboring skills. Omit unused optional fields rather
than writing empty arrays.

- `aliases`: small set of alternate request phrases resolving to this canonical `name`.
- `supports`: directional list of canonical skill names this skill assists (cannot name
  itself; must exist in the active inventory).
- Top-level optional fields: `version`, `license`, `compatibility`, `metadata`,
  `permission` — include only when needed.

Obsolete fields (`relationships`, `cues`, `facets`, `routing`, `schema_version`) fail
validation. Keep every string trimmed and single-line (max 128 chars; descriptions 1024;
other optional text 256) and each array 1–32 unique items in authored order.
