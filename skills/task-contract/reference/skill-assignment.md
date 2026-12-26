# Skill Assignment

Assign skills only **after** task slices, `contracts`, and `dependencies` are drafted. Every task's flat `skills` array contains **exactly one `class: operation` owner** followed by **zero to three `class: documentation` skills** (1–4 unique names total).

## Selecting the Operation Owner

1. Collect available operations once per request with `collect-skills --class operation`.
2. Choose a specialized `class: operation` skill when it clearly owns the task's domain lifecycle, artifact contract, or verification workflow (for example, `proposal`, `plan-writer`, `skill-factory`, `enterprise-python-writer`).
3. If two specialized operations partially overlap, pick the single skill that owns the task's primary outcome — or split the slice along the genuine domain boundary. Never assign two operation skills to one task, and do not distort a cohesive slice solely to fit a skill.
4. When no specialized operation semantically fits, assign the exact collector-winning `generic-executor` record.

## Selecting Passive Documentation Skills (0–3)

Collect available documentation skills once per request with `collect-skills --class documentation`:

- Add a `documentation` skill only when it supplies distinct, material guidance not already covered by the task's `context`, `contracts`, and listed files (for example, language conventions, `task-contract` for `plan-writer`/`plan-audit` tasks, or `markdown-writing-guide` when the task authors or substantively revises Markdown prose).
- Zero documentation skills is valid and preferred when none adds distinct value.
- Do not add documentation skills merely to fill the 3-skill cap.
- Do not assign `markdown-writing-guide` for deterministic Markdown rendering, mechanical path/link edits, or non-prose tasks.
- Never place a `class: planning`, `class: inline`, or `class: delegated` skill in any task's `skills` array.

## Verification and Fail-Closed Rules

- Reconcile every assigned skill against its exact collector-winning `name`, `class`, and `path`.
- Inspect a candidate skill's `SKILL.md` only when its collector `description` and `selection` metadata are insufficient to confirm fit; do not load every assigned documentation skill during decomposition or planning.
- Select skills semantically from the task outcome and collector metadata; never score, rank, clip, or fall back by lexical name similarity.
- Never use `generic-executor` to mask a collector failure, missing/stale record, class mismatch, or unresolved assignment. Block instead.
