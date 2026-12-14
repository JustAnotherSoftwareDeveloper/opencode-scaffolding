# Skill Assignment

Assign skills only after task slices, `contracts`, and `dependencies` are drafted. Every task's flat `skills` array contains **exactly one `class: operation` owner** followed by **zero to two `class: documentation` skills**.

## Selecting the Operation Owner

1. Review the collector output from `collect-skills --class operation`.
2. Choose a specialized `class: operation` skill when it clearly owns the task's domain lifecycle, artifact format, or verification workflow.
3. If multiple specialized operations seem relevant, determine which one owns the task's primary outcome; never assign two operation skills to one task, and do not reshape a cohesive slice solely because two skills partially overlap.
4. When no specialized operation semantically fits, assign the exact collector-winning `generic-executor` record.

## Selecting Passive Documentation Skills (0–2)

After choosing the operation owner, check the `collect-skills --class documentation` array:

- Add a `documentation` skill only when it provides distinct, material guidance not already covered by the task's `context`, `contracts`, and listed files (for example, language style conventions, domain mechanics, or Markdown prose guidance for substantive prose authoring).
- Zero documentation skills is valid and preferred when none adds distinct value.
- Do not add documentation skills merely to fill the 2-skill cap, and do not automatically assign `markdown-writing-guide` for mechanical edits or JSON/table rendering.
- Never place a `class: planning` skill in any task's `skills` array.

## Verification & Fail-Closed Rules

- Reconcile every assigned skill name against its exact collector-winning `name`, `class`, and `path`.
- Inspect a candidate skill's `SKILL.md` only when its collector `description` and `selection` tags are not sufficient to confirm fit; do not load every assigned documentation skill during decomposition.
- Never score, rank, clip, or fall back by fuzzy/lexical name similarity.
- Never use `generic-executor` to hide a collector failure, stale/missing record, class mismatch, or unresolved assignment. Block instead.
