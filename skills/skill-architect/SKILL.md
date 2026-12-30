---
name: skill-architect
description: "Use as a passive planning reference for OpenCode's skill domain: five-class skill architecture, deterministic script offloading, centralized package layout, ownership boundaries, and verification gates."
selection:
  role: reference
  tags:
    actions: [architect skill family, plan script offloading]
    inputs: [skill architecture question, skill script planning request]
    outputs: [passive architecture context]
    topics: [skill ownership, class boundaries, deterministic script offloading, centralized scripts]
    constraints: [five-class contract, passive reference]
  use_when:
    - "a request needs skill-domain architecture, ownership boundaries, script offloading criteria, or centralized script layout"
  not_for:
    - "authoring skill files, writing scripts, running workflows, or reviewing an existing skill"
class: planning
---

# Skill Domain Architecture

Passive planning reference for the OpenCode skill domain: the five-class skill contract,
deterministic script offloading, runtime escalation, centralized package-managed script
architecture, ownership boundaries, and verification gates.

## Family Ownership Map

Skills and deterministic helper scripts share one domain. All executable helper scripts
live exclusively under centralized `scripts/{python,node,shell}/` — never inside
`skills/` or ad-hoc folders. Assign each outcome to its single owner:

- `skill-architect` (`planning`) — Five-class architecture, script offloading criteria,
  runtime ladder, centralized `scripts/` architecture, and ownership boundaries.
- `skill-factory` (`operation`) — Create or update one skill workspace under `skills/`.
- `skill-reviewer` (`operation`) — Read-only conformance and effectiveness review of one
  skill workspace.
- `skill-script-python-writer` (`operation`) — Default script owner: build, refactor,
  test, and verify extensible Python scripts under centralized `scripts/python/`
  (`src/{lib,cli}`, `uv`, Click, 100% unit branch coverage). Extends the main Python
  skill family (`python-style-guide`, `python-architecture-guide`, `python-tooling-guide`,
  and `python-testing-guide`) with OpenCode workspace contracts.
- `skill-script-node-writer` (`operation`) — Ecosystem-only script owner: build,
  refactor, test, and verify extensible Bun + TypeScript scripts under centralized
  `scripts/node/` (`src/{lib,cli}`, `cleye`, 100% unit coverage) when npm/`remark`/TS
  APIs are required. Defers general TypeScript/Bun conventions to passive
  `typescript-style-guide`, `typescript-tooling-guide`, and `typescript-testing-guide`.
- `skill-script-bash-writer` (`operation`) — Last-resort script owner: build, edit,
  test, and verify thin, `Makefile`-driven, macOS Bash 3.2-compatible scripts under
  `scripts/shell/` (minimal `lib/shared/common.sh`, 100% `bashcov`) only when Python and
  Bun/TypeScript genuinely cannot fit.
- `skill-authoring-guide` (`documentation`) — Frontmatter, tags, style, progressive
  disclosure, cross-references, and maintenance rules.
- `skill-template-library` (`documentation`) — Class templates, schema index, and script
  invocation snippets.
- Canonical metadata JSON Schema:
  `scripts/python/src/lib/skill_metadata/skill-selection.schema.json`.

External user applications, libraries, and services belong to `enterprise-python-writer`,
`enterprise-typescript-writer`, `enterprise-java-writer`, `enterprise-kotlin-writer`,
`android-kotlin-writer`, `enterprise-go-writer`, `cloud-native-go-writer`, or
`generic-executor` — never to `skill-script-*-writer`.

## Reference Files

- [Class Taxonomy](class-taxonomy.md) — The five valid skill classes (`operation`,
  `delegated`, `inline`, `planning`, `documentation`) and their contracts.
- [Class Boundary Rules](class-boundary-rules.md) — Side effects, delegation,
  non-transitive passive loading, cross-skill pointers, and worker loading budgets.
- [Class Decision Flow](class-decision-flow.md) — Choosing the right skill class and
  deciding whether a step belongs in LLM prose or a deterministic script.
- [Script Offloading And Ownership](script-offloading-and-ownership.md) — Offloading
  criteria, strict Python → Bun/TS → last-resort Bash ladder, centralized-only placement
  ban on stray scripts, expansive `src/lib/` + thin `src/cli/` hygiene, and 100% unit
  coverage gates.
- [Platform Layout And Discovery](platform-layout-and-discovery.md) — Skill workspace
  layout (zero executable scripts) and centralized Python, Node, and Shell script roots.
