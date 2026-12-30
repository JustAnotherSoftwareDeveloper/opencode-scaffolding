# Skill Class Taxonomy

Every `SKILL.md` frontmatter declares `class` as one of five values: `operation`,
`delegated`, `inline`, `planning`, or `documentation`. Hybrid classes are not supported;
if a skill spans two classes, split it. When uncertain among active classes, default to
`operation`.

## Operation

Single bounded procedure that is independent, self-validating, and does not
sub-delegate. Normalize varied input shapes in `## Normalize Input` rather than creating
separate modes.

- **Side effects:** Allowed (file writes, tool calls, script invocations).
- **Delegation:** None.
- **Steps:** Numbered execution steps in `SKILL.md`.
- **Role:** `owner` (or `support`).
- **Scripts:** Natural home for deterministic Python, Bun/TypeScript, or Bash script calls.

## Delegated

Subtask receiver invoked inside a delegation pipeline (e.g., `breakdown-tasks`). Accepts
a structured delegation packet and returns the canonical worker envelope.

- **Side effects:** Allowed within packet boundaries.
- **Delegation:** Participates as a subtask receiver.
- **Steps:** Numbered execution steps in `SKILL.md`.
- **Role:** `owner`.

## Inline

Single-pass reasoning skill executed directly by a primary agent (e.g.,
`ask-question`, `display-tasks`, `dispatch-decompose`, `task-delegation`).

- **Side effects:** Optional direct tool calls; no multi-phase loop or sub-orchestration.
- **Steps:** Numbered execution steps in `SKILL.md`.
- **Role:** `owner`.

## Planning

Passive structural knowledge loaded during planning or architecture work (e.g.,
`skill-architect`, `planning-pipeline-architecture`). Answers how a domain is structured
and which outcomes belong to which owners.

- **Side effects:** None (no file edits, tool calls, or procedures).
- **Steps:** None in `SKILL.md` (passive sections only).
- **Role:** `reference`.

## Documentation

Passive data store for shared conventions, schemas, templates, and reference material
consumed by active skills (e.g., `skill-authoring-guide`, `markdown-writing-guide`).

- **Side effects:** None.
- **Steps:** None in `SKILL.md` (passive sections only).
- **Role:** `reference`.
