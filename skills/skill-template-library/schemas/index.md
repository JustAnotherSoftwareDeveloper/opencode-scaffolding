# Schema Index

Skill metadata has one shared profile contract. The detailed authoring contract is
`../reference/selection-profile.md`, and the canonical machine schema is
`scripts/python/src/lib/skill_metadata/skill-selection.schema.json`, owned by the
Python metadata package. This page is a concise pointer, not a second binding source.

## Illustrative Shape

The block below is an illustrative shape example, not a validated profile and not a
claim of validator support. Replace every value with the declaring skill's own.

```yaml
name: example-skill
selection:
  role: owner
  tags:
    actions: [produce]
    inputs: [request]
    outputs: [artifact]
    topics: [example domain]
    environments: [repository]
    constraints: [bounded writes]
  aliases: [example operation]
  use_when: [the request asks for the example artifact]
  not_for: [unrelated documentation lookup]
  supports: [skill-template-library]
class: operation
```

## Required Decisions

A new workspace records four decisions through existing fields:

- **Trigger** — `description` plus `selection.use_when`.
- **Non-trigger** — `selection.not_for`.
- **Ownership role** — `selection.role`.
- **Scope** — `selection.use_when`, `selection.not_for`, `tags.constraints`, and
  `tags.environments`.

`name`, `description`, `selection`, and `class` are required. Within `selection`,
`aliases`, `use_when`, `not_for`, and `supports` are optional to the schema. `use_when`
and `not_for` remain optional to the schema and validator but are required authoring
decisions for new workspaces; existing workspaces are not retroactively failed. See
`../reference/selection-profile.md` for the detailed contract and field semantics.

Per-skill output schemas remain part of the producing skill's contract; this directory
indexes metadata profiles rather than copying those schemas.
