# Class Boundary Rules

## Side Effects, Delegation, And Steps

- **Active classes (`operation`, `delegated`, `inline`):** May produce side effects and
  define numbered execution steps in `SKILL.md`. Only `delegated` participates in
  delegation pipelines; `operation` and `inline` do not sub-delegate.
- **Passive classes (`planning`, `documentation`):** Produce no side effects, invoke no
  tools, and define no execution steps in `SKILL.md`.

## Asymmetric Loading And Non-Transitivity

- **Worker task budget:** An ordinary canonical task assigns **1 `operation` owner** plus
  **0–2 `documentation` skills** as passive context.
- **Planning separation:** Ordinary execution tasks do not load `planning` skills; only
  the scoped planning collector (during `breakdown-tasks`) or direct primary agents load
  them.
- **Non-transitivity:** Loading a `documentation` or `planning` skill provides passive
  context only. It never loads further skills automatically, adds imperative steps, or
  transfers write, tool, delegation, or completion authority. Any additional passive
  skill requires its own explicit skill-tool load.
- **Passive workflow documents:** Reference workflow docs (built from
  `common-workflow.md`) describe phases and handoffs only; the consuming operation owns
  all commands, edits, and validation.

## Cross-Skill Interaction

- Link to files inside the current skill using ordinary relative Markdown links.
- Never write relative Markdown hyperlinks into a sibling skill directory. Reference
  another passive skill using `skill-name -> path[#anchor]` syntax (see
  `skill-authoring-guide -> reference/cross-references.md`), and load that skill via the
  skill tool before relying on it.
- Executable scripts are the sole exception because they operate on filesystem paths at
  runtime rather than skill prose.

## Script Delegation Criteria

Offload work to a deterministic script when it is repeatable, token-heavy, or benefits
from strict parsing/libraries (YAML, JSON Schema, ASTs, batch transforms) and has
well-defined CLI/stdin/stdout I/O.

- **Default runtime:** Python (`uv run --project ...`).
- **Node/Bun (`bun run --cwd ...`):** Choose only when core logic needs a Node-specific
  library (`remark`, `mdast`, `typescript`, `babel`) without a mature Python equivalent.
- **Bash (`make -C ...`):** Choose for thin CLI wrapping (`git`, `jq`, `shellcheck`),
  multi-command pipelines, or environment/tool introspection.
- **Keep in LLM prose** when the work requires judgment, creative synthesis, adaptive
  debugging, or handles variable/ambiguous inputs.
