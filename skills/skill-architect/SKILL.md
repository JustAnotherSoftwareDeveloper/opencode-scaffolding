---
name: skill-architect
description: "Use as a passive planning reference for OpenCode's skill domain: five-class skill architecture, deterministic script offloading, runtime escalation, ownership boundaries, and script-root layout."
selection:
  role: reference
  tags:
    actions: [architect skill family, plan script offloading]
    inputs: [skill architecture question, skill script planning request]
    outputs: [passive architecture context]
    topics: [skill ownership, class boundaries, deterministic script offloading, platform layout]
    constraints: [five-class contract, passive reference]
  use_when:
    - "a request needs skill-domain architecture, ownership boundaries, script offloading criteria, or script-root layout"
  not_for:
    - "authoring skill files, writing scripts, running workflows, or reviewing an existing skill"
class: planning
---

# Skill Domain Architecture

Passive planning reference for the OpenCode skill domain: the five-class skill contract,
deterministic script offloading, runtime escalation, ownership boundaries, and platform
script-root layout.

## Family Ownership Map

Skills and deterministic helper scripts share one domain. Assign each outcome to its
single owner:

- `skill-architect` (`planning`) — Five-class architecture, script offloading criteria,
  runtime ladder, ownership boundaries, and platform layout.
- `skill-factory` (`operation`) — Create or update one skill workspace under `skills/`.
- `skill-reviewer` (`operation`) — Read-only conformance and effectiveness review of one
  skill workspace.
- `skill-script-python-writer` (`operation`) — Default script owner: create, edit,
  refactor, test, and verify deterministic Python scripts under `scripts/python/`.
- `skill-script-node-writer` (`operation`) — Ecosystem-only script owner: create, edit,
  test, and verify TypeScript/Bun scripts under `scripts/node/` when npm/remark/TS APIs
  are required.
- `skill-script-bash-writer` (`operation`) — Last-resort script owner: create, edit,
  test, and verify macOS Bash 3.2-compatible scripts under `scripts/shell/` only when
  Python and Node genuinely cannot fit.
- `skill-authoring-guide` (`documentation`) — Frontmatter, tags, style, progressive
  disclosure, cross-references, and maintenance rules.
- `skill-template-library` (`documentation`) — Class templates, schema index, and script
  invocation snippets.
- Canonical metadata JSON Schema:
  `scripts/python/src/lib/skill_metadata/skill-selection.schema.json`.

External user applications, libraries, and services belong to `python-project-*`,
`node-project-*`, or `generic-executor` — never to `skill-script-*-writer`.

## Reference Files

- [Class Taxonomy](class-taxonomy.md) — The five valid skill classes (`operation`,
  `delegated`, `inline`, `planning`, `documentation`) and their contracts.
- [Class Boundary Rules](class-boundary-rules.md) — Side effects, delegation,
  non-transitive passive loading, cross-skill pointers, and worker loading budgets.
- [Class Decision Flow](class-decision-flow.md) — Choosing the right skill class and
  deciding whether a step belongs in LLM prose or a deterministic script.
- [Script Offloading And Ownership](script-offloading-and-ownership.md) — When and why to
  offload repeatable mechanical work to scripts, the strict Python → Node → last-resort
  Bash escalation ladder, hybrid gate-plus-judgment design, and task slicing rules.
- [Platform Layout And Discovery](platform-layout-and-discovery.md) — Skill directory
  layout and Python, Node, and Shell script-root resolution order.
