# Schema Index

The canonical JSON Schema for skill frontmatter is
`scripts/python/src/lib/skill_metadata/skill-selection.schema.json`. Authoring rules for
required fields, grouped tags, roles, and bounds live in
`skill-authoring-guide -> reference/frontmatter-rules.md` and
`skill-authoring-guide -> reference/tagging-guide.md`.

## Profile Shape

```yaml
name: example-skill
description: "Use when producing a specific result for a specific request."
selection:
  role: owner
  tags:
    actions: [produce]
    inputs: [request]
    outputs: [artifact]
    topics: [example domain]
    environments: [repository]
    constraints: [bounded writes]
  use_when: [the request asks for the example artifact]
  not_for: [unrelated documentation lookup]
class: operation
```

Per-skill output schemas belong inside the skill that owns the output, not here.
