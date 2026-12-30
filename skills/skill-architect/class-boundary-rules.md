# Class Boundary Rules

## Side Effects, Delegation, And Steps

- **Active classes (`operation`, `delegated`, `inline`):** May produce side effects and
  define numbered execution steps in `SKILL.md`. Only `delegated` participates in
  delegation pipelines; `operation` and `inline` do not sub-delegate.
- **Passive classes (`planning`, `documentation`):** Produce no side effects, invoke no
  tools, and define no execution steps in `SKILL.md`.

## Asymmetric Loading And Non-Transitivity

- **Worker task budget:** An ordinary canonical task assigns **1 `operation` owner** plus
  **0–3 `documentation` skills** as passive context. Workers may also load materially
  relevant passive `documentation` or `planning` skills when justified and reported.
- **Planning separation:** Planning skills guide decomposition, proposals, and plan
  authoring; they never execute work or transfer write authority.
- **Non-transitivity:** Loading a `documentation` or `planning` skill provides passive
  context only. It never loads further skills automatically, adds imperative steps, or
  transfers write, tool, delegation, or completion authority. Any additional passive
  skill requires its own explicit skill-tool load.

## Cross-Skill Interaction

- Link to files inside the current skill using ordinary relative Markdown links.
- Never write relative Markdown hyperlinks into a sibling skill directory. Reference
  another passive skill using `skill-name -> path[#anchor]` syntax (see
  `skill-authoring-guide -> reference/cross-references.md`), and load that skill via the
  skill tool before relying on it.
- Executable scripts are invoked via their runtime command (`uv`, `bun`, `make`) using
  resolved script roots rather than skill prose links.

## Script Delegation Boundary

Deterministic, repeatable mechanical steps belong in tested scripts under `scripts/`,
not in fragile prose checklists. See
[Script Offloading And Ownership](script-offloading-and-ownership.md) for offload
criteria, the strict Python → Bun/TypeScript → last-resort Bash escalation ladder, and task
slicing rules.
