# Source-Style Index

Choose the page by the source-level question you need answered. Each route names the
page that owns the question and the cue that separates it from its neighbors; the page
carries the mechanism, the worked cases, and the limits. This workspace is passive
source-convention context and selects no formatter, checker, or tool.

## Question Routes

- **Which evidence decides a style choice when two sources disagree?** The dispute is
  between a language rule, a configured check, maintained code, a publisher guide, and
  a caller contract, not a formatter or checker setting. Read
  [Method And Decision Order](python-source-style-guide.md#read-conflict-evidence-in-order).
- **Which import form, and which name can a caller observe?** The change touches a
  name, an import form, or an export list rather than a call's behavior. Read
  [Names, Imports, And Exports](names-and-imports.md#name-roles-and-what-enforces-them).
- **Does a layout or control-flow rewrite preserve the branches and values the code
  means?** The edit looks cosmetic but may move a statement, skip an operand, or change
  what a loop visits. Read
  [Readable Layout And Control Flow](readable-layout-and-control-flow.md#expand-dense-code-without-changing-decisions).
- **Does a default, class attribute, copy, or decomposition persist or alias state
  across calls?** The symptom appears after a call, a second instance, or a copy, not
  at the definition site. Read
  [Functions, Classes, And State](functions-classes-and-state.md#share-or-initialize-state-deliberately).
- **What does a comment or docstring establish, and where is it consumed?** A
  maintainer-facing note and a caller-facing contract are being confused, or a
  documentation format is in question. Read
  [Comments And Docstrings](comments-and-docstrings.md#comments-address-maintainers-docstrings-address-callers).
- **What does an annotation establish at parse, check, and run time?** The line is an
  annotation or typing construct, and the question is which observation applies rather
  than whether a runtime guard validates a value. Read
  [Annotations And Typing Idioms](annotations-and-typing-idioms.md#three-meanings).
- **Does a coroutine's failure reach its caller?** The failure crosses an `await`, a
  task boundary, or a dropped reference rather than a plain call. Read
  [Async And Error Boundaries](async-and-error-boundaries.md#a-dropped-task-has-no-caller).

## Applicability

Use only the part relevant to the source at hand. The pages cover Python 3.11+ source
conventions; runtime, packaging, or tool behavior appears only where a page explains a
source-level consequence, and a claim holds only for its named Python or tool version
and mode.

## Owner Routes

A question that leaves source style belongs to an owner, and naming that owner starts
no work.

- Runtime and import mechanics behind a source observation:
  `python-project-reference -> reference/runtime-and-importability.md#runtime-and-importability`.
- Rule selection, target selection, and formatter or checker mode:
  `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#tool-configuration-and-target-selection`.
- A consumer-visible package or documentation surface:
  `python-package-distribution -> SKILL.md#docs`.

## Index Boundary

This map is an index only: it answers nothing, and every route grants no operation,
tool, edit, permission, sequence, approval, or completion authority.