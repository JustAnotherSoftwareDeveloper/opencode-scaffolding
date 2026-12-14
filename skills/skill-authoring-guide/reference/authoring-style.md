# Authoring Style

Write skills for an executing coding agent, not a compliance auditor. Every line shares
the context window with the user's code and conversation history.

## Assume High Baseline Intelligence

Do not explain programming basics, standard-library fundamentals, or common tool
concepts the model already knows.

- **Token-cost test:** Keep a paragraph only if the agent would make a mistake without
  it. Cut language-101 tutorials, generic "write clean code" advice, and boilerplate
  disclaimers ("this example is illustrative", "no reader-comprehension measurement
  exists", "grants no authority").
- **No word-count targets:** Never expand a skill to match another family's word count.
  Shorter, higher-signal skills outperform encyclopedic manuals.
- **Pin breaking thresholds, not point releases:** Name version thresholds that actually
  change behavior (for example, `Python 3.12+` for PEP 695 or `Ruff 0.16+` for default
  rules). Do not pin exact point releases (`uv 0.13.5`, `CPython 3.15.2`) or instruct
  agents to halt when an installed version differs.

## Match Specificity To Fragility (Degrees Of Freedom)

Choose instruction tightness based on how fragile the step is:

- **High freedom (principles and heuristics):** Use for design, debugging, or prose
  review where multiple valid paths exist.
- **Medium freedom (preferred patterns and short examples):** Use for house conventions,
  project idioms, or structured outputs where context matters.
- **Low freedom (exact commands or deterministic scripts):** Use for fragile, repeatable,
  or high-consequence steps (schema validation, packet initialization, migrations). Point
  to an executable script rather than describing mechanical logic in prose.

## Prioritize Gotchas And Contrastive Examples

Put project-specific rules, non-obvious edge cases, and real observed failure modes into
a focused `## Gotchas` section or directly at the step where they occur.

- Prefer a 5-line good/bad or before/after example over a 30-line prose explanation.
- State a concrete default for new work while letting existing project configuration take
  precedence.

## Design For Worker Compatibility

When authoring an `operation` or `delegated` skill, write for the `worker` runtime:

- **Packet-supplied authorization:** The delegation packet authorizes the task. Never
  instruct a `worker` (which cannot call `question`) to "ask the user before editing" or
  "obtain separate authorization to read docs." Define concrete `BLOCKED:` conditions
  only for genuinely missing required inputs or real safety conflicts.
- **Output alignment:** Keep `Expected Output` concise and compatible with
  `schemas/worker-result.schema.json`. Avoid multi-matrix reporting ceremonies that compete
  with doing the actual task.
- **Respect the 2-doc budget:** Ordinary worker tasks receive 1 operation plus 0–2
  documentation skills. Avoid multi-skill ping-pong chains that require loading 4+ skills
  to complete routine work.

## Use Positive Framing And Semantic Prose

Write active, imperative prose with exact field names and consistent terms. State what
the agent **should do** rather than stacking "do not" or "never" lists; reserve hard
prohibitions for real safety and scope boundaries.

Choose prose structure by meaning:

- Use bullets for independent peer rules.
- Use ordered lists only when sequence matters (`STEP-001` requires numbered steps in
  active skills and forbids them in passive `SKILL.md` entry points).
- Use paragraphs for tightly connected reasoning and definition lists for terms.
- Use one H1 per file, Title Case headings, fenced YAML for metadata examples, and
  headings that do not restate the skill name.

Do not use Markdown tables in filled content (`TABLE-001`). Use bullet lists, definition
lists, or subsection headings instead. A fenced table sample is permitted; a live table
fails `check-skill` with no path exemption.

## Selection Profile Vocabulary

Describe `selection` as evidence for direct selection. Name the six tag groups exactly:
`actions`, `inputs`, `outputs`, `topics`, `environments`, and `constraints`. Explain
`role`, `use_when`, `not_for`, and `supports` directly. Omit obsolete routing, cue,
facet, registry, ranking, or scoring vocabulary.

Keep `SKILL.md` as the lean entry point and place optional depth one hop away; see
[Progressive Disclosure](./progressive-disclosure.md).
