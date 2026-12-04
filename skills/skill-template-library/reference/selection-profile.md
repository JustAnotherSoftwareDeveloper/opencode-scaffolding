# Selection Profile Reference

Every active skill declares one direct-selection profile in its frontmatter.
The profile helps an author select the right class and relationship without
ranking, scoring, or path-based matching.

**Normative structure, illustrative values.** The field names, nesting, and rules in
this reference are normative. The concrete values in the example below are
illustrative: they show the shape of a profile, not content that any particular
skill must claim. Copy the structure, then decide each value for the declaring
skill.

## Required Shape

```yaml
name: example-skill
selection:
  role: owner
  tags:
    actions: [inspect, produce]
    inputs: [request]
    outputs: [artifact]
    topics: [example domain]
    environments: [OpenCode]
    constraints: [bounded writes]
  aliases: [example operation] # optional recognition-only wording
  use_when: [the request asks for the example artifact]
  not_for: [unrelated documentation lookup]
  supports: [skill-template-library]
class: operation
```

The four top-level fields are `name`, `description`, `selection`, and `class`.
Optional repository metadata may be added only when it is meaningful and
allowed by the shared validator.

`aliases` is optional metadata for recognizing requests owned by this skill. It does
not create a skill or canonical name, alter ownership, or change the selected skill's
class, output, or execution authority. The `name` remains the sole canonical identity
and must match the skill directory. Aliases are not inventory entries, routing rules,
scores, ranks, thresholds, delegation instructions, or compatibility metadata.

## Required Decisions for New Workspaces

A new workspace records four selection decisions. Each maps to an existing field; no
additional key is introduced.

- **Trigger** — `description` states the request the skill owns, and
  `selection.use_when` lists the positive conditions that make selecting this skill
  correct. `use_when` is optional to the schema but is a required authoring decision
  for a new workspace.
- **Non-trigger** — `selection.not_for` lists the nearest adjacent requests that must
  not select this skill. It is optional to the schema but is a required authoring
  decision for a new workspace.
- **Ownership role** — `selection.role` records `owner`, `support`, or `reference`. It
  states who performs the operation or supplies the context, not merely what the skill
  knows about.
- **Scope** — scope is expressed through `selection.use_when`, `selection.not_for`,
  `tags.constraints`, and `tags.environments`. There is no separate scope field; do not
  add one.

`use_when` and `not_for` remain optional to the schema and validator, which do not
require either field. This reference makes them required authoring decisions for new
workspaces. Existing workspaces are not retroactively failed; an existing profile is
brought to the current contract only when it is deliberately revised. This
requirement is authoring policy, not validator behavior.

## Profile Questions

- **Actions:** What verbs does the skill own?
- **Inputs:** What information or artifacts does it consume?
- **Outputs:** What artifact or decision does it produce?
- **Topics:** What subject matter does it cover?
- **Environments:** Where does it apply?
- **Constraints:** What boundary or safety condition matters?
- **Aliases:** Which alternate natural-language wording should an author recognize as
  a request for this skill? Keep recognition tied to the same canonical owner.
- **Use when:** What positive request conditions justify selection?
- **Not for:** Which nearby requests must not select it?
- **Supports:** Which other skill does this reference or assist? Support is
  directional and cannot target the declaring skill.

## Class and Role

- `operation`, `delegated`, and `inline` skills normally use
  `owner` because they perform or coordinate an owned operation.
- `planning` and `documentation` skills normally use `reference` because they
  provide passive context without executing a workflow.
- `support` is reserved for a skill whose primary purpose assists another
  skill without owning the user's operation.
- A profile must describe the skill's behavior, not its directory path,
  implementation language, or an unused tag category.

## Authoring Rules

- Keep values short, concrete, lowercase where ordinary language permits, and
  unique within each group.
- Preserve authored order; put the most discriminating values first.
- Omit an unused optional group such as `aliases` or `supports` rather than supplying
  an empty array. Do not omit `use_when` or `not_for` from a new workspace, because
  they carry required decisions.
- Use `not_for` for conditional boundaries and do not encode exclusions as
  negative aliases.
- Use aliases only as recognition aids. They must not override `description`, role,
  tags, conditions, or `name`, and must not authorize delegation or recursive loading.
- Validate local shape with the shared metadata validator and validate support
  targets against the complete active inventory.
