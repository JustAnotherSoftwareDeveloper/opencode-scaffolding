---
name: skill-architect
description: "Use as a passive planning reference for OpenCode's skill domain: five-class skill architecture, deterministic script offloading, centralized package layout, ownership boundaries, and verification gates."
selection:
  role: reference
  tags:
    actions: [architect skill family, plan script offloading]
    inputs: [skill architecture question, skill script planning request]
    outputs: [ownership boundary guidance, script offloading plan]
    topics: [skill ownership, class boundaries, deterministic script offloading, centralized scripts]
    constraints: [five-class contract]
  use_when:
    - "a request needs skill-domain architecture, ownership boundaries, script offloading criteria, or centralized script layout"
  not_for:
    - "authoring skill files, writing scripts, running workflows, or reviewing an existing skill"
    - "planning or slicing tasks inside scripts/python/ once Python is selected (use python-domain-planning)"
class: planning
---

# Skill Domain Architecture

Passive planning reference for the OpenCode skill domain: the five-class skill contract,
deterministic script offloading, runtime escalation, centralized package-managed script
architecture, ownership boundaries, and verification gates.

## Family Ownership Map

Skills and deterministic helper scripts share one domain. All executable helper scripts
live exclusively under centralized `scripts/{python,node,shell}/` — never inside
`skills/`, `agents/`, or ad-hoc folders. Assign each outcome to its single owner:

- `skill-architect` (`planning`) — Five-class architecture, script offloading criteria,
  Python → Bun/TypeScript → Bash runtime escalation, centralized-only `scripts/` placement
  and architecture, and ownership boundaries.
- `skill-factory` (`operation`) — Creates or updates one skill workspace under `skills/`.
- `skill-reviewer` (`operation`) — Performs read-only conformance and effectiveness review
  of one skill workspace.
- `skill-script-python-writer` (`operation`) — Default script owner and centralized-script
  branch of the Python skill family under `scripts/python/` (`src/{lib,cli}`, `uv`, Click,
  100% unit branch coverage). Owns OpenCode's workspace contracts; once Python is selected,
  `python-domain-planning` owns vertical slicing and passive guide routing (see
  [Script Offloading And Ownership](script-offloading-and-ownership.md)).
- `skill-script-node-writer` (`operation`) — Ecosystem-only script owner under centralized
  `scripts/node/` (`src/{lib,cli}`, `cleye`, Bun/TypeScript, 100% unit coverage) when
  npm/`remark`/TS APIs are required. Defers general TypeScript/Bun conventions to passive
  `typescript-style-guide`, `typescript-tooling-guide`, and `typescript-testing-guide`.
- `skill-script-bash-writer` (`operation`) — Last-resort script owner for thin,
  `Makefile`-driven, macOS Bash 3.2-compatible scripts under `scripts/shell/` (minimal
  `lib/shared/common.sh`, 100% `bashcov`) only when Python and Bun/TypeScript genuinely
  cannot fit.
- `skill-authoring-guide` (`documentation`) — Frontmatter, tags, style, progressive
  disclosure, cross-references, and maintenance rules.
- `skill-template-library` (`documentation`) — Class templates, schema index, and script
  invocation snippets.
- Canonical metadata JSON Schema:
  `scripts/python/src/lib/skill_metadata/skill-selection.schema.json`.

External user applications, libraries, and services belong to the external project owners
listed in [Script Offloading And Ownership](script-offloading-and-ownership.md), never to
`skill-script-*-writer`.

## Reference Files

- [Class Taxonomy](class-taxonomy.md) — The five valid skill classes (`operation`,
  `delegated`, `inline`, `planning`, `documentation`) and their contracts.
- [Class Boundary Rules](class-boundary-rules.md) — Side effects, delegation,
  non-transitive passive loading, cross-skill pointers, and worker loading budgets.
- [Class Decision Flow](class-decision-flow.md) — Choosing the right skill class and
  deciding whether a step belongs in LLM prose or a deterministic script.
- [Script Offloading And Ownership](script-offloading-and-ownership.md) — Offloading
  criteria, strict Python → Bun/TypeScript → last-resort Bash ladder, centralized-only
  placement ban on stray scripts, expansive `src/lib/` + thin `src/cli/` hygiene, and 100%
  unit coverage gates.
- [Platform Layout And Discovery](platform-layout-and-discovery.md) — Skill workspace
  layout (zero executable scripts) and centralized Python, Node, and Shell script roots.
