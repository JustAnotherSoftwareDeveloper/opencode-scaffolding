# Skill Cross-References

## Syntax

Write a cross-skill pointer as one inline-code span: `<skill-name> -> <destination>`,
where `<destination>` is a relative Markdown path inside the target skill, a heading
fragment in its entry point, or both.

Examples:

- `skill-authoring-guide -> reference/frontmatter-rules.md`
- `task-contract -> reference/slicing-and-granularity.md#concrete-split-triggers`
- `markdown-writing-guide -> #documentation-files`

## Resolution

1. Reconcile the canonical skill name and class against the active skill inventory or
   collector output.
2. Load that skill through the skill tool before relying on its guidance. A prior load
   in the same invocation suffices; reading `SKILL.md` from disk does not satisfy this step.
3. For a document path, open the file relative to the loaded skill's base directory.
   Reject missing paths, missing heading fragments, and path traversal outside that
   skill.
4. For a heading-only fragment, read that section from the loaded skill content.
5. If a required target skill or document cannot be loaded, report the failure honestly
   and block only the dependent work.

## Authority And Local Links

Cross-skill pointers target passive `planning` or `documentation` skills only. Loading a
passive skill provides context and does not load transitively, execute a workflow, or
transfer ownership.

Use ordinary relative Markdown links for files inside the current skill workspace.
Do not use relative Markdown hyperlinks into sibling skill directories.
