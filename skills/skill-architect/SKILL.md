---
name: skill-architect
description: "Use as a passive planning reference for OpenCode's five-class skill architecture, ownership boundaries, non-transitive loading, script selection, and platform layout."
selection:
  role: reference
  tags:
    actions: [architect skill family]
    inputs: [skill architecture question]
    outputs: [passive architecture context]
    topics: [skill ownership, class boundaries, platform layout, script selection]
    constraints: [five-class contract, passive reference]
  use_when:
    - a request needs skill-class architecture, ownership boundaries, or script-root layout context
  not_for:
    - authoring skill files, running workflows, or reviewing an existing skill
class: planning
---

# Skill Architect

Passive planning reference for the five-class OpenCode skill architecture, ownership
map, non-transitive context boundaries, and platform script-root layout.

## Family Ownership Map

- `skill-architect` (`planning`) — Five-class architecture, boundaries, and platform layout.
- `skill-factory` (`operation`) — Create or update one skill workspace.
- `skill-reviewer` (`operation`) — Read-only conformance and effectiveness review of one skill.
- `skill-authoring-guide` (`documentation`) — Frontmatter, tags, style, progressive
  disclosure, cross-references, and maintenance rules.
- `skill-template-library` (`documentation`) — Class templates, schema index, and script
  snippets.
- Canonical metadata JSON Schema:
  `scripts/python/src/lib/skill_metadata/skill-selection.schema.json`.

## Reference Files

- [Class Taxonomy](class-taxonomy.md) — The five valid skill classes (`operation`,
  `delegated`, `inline`, `planning`, `documentation`) and their contracts.
- [Class Boundary Rules](class-boundary-rules.md) — Side effects, delegation,
  non-transitive passive loading, cross-skill pointers, workflow handoffs, and script
  delegation criteria.
- [Class Decision Flow](class-decision-flow.md) — Choosing the right class and choosing
  between Python, Node/Bun, and Bash scripts.
- [Platform Layout And Discovery](platform-layout-and-discovery.md) — Skill directory
  layout and Python, Node, and Shell script-root resolution order.
