---
name: python-source-style-guide
description: "Use when a request needs passive guidance on general Python source-style conventions."
selection:
  role: reference
  tags:
    actions: [reference, explain]
    inputs: [Python source-convention question]
    outputs: [source-style guidance]
    topics: [Python naming, imports, layout, control flow, functions, classes, state, comments, docstrings, annotations, async failures]
    constraints: [passive reference, preserve project conventions]
  use_when:
    - a developer or reviewer needs general Python source-writing conventions for new or existing code
  not_for:
    - a Python path alone or a question about project kind, supported runtimes, or source-tree placement
    - formatter, linter, type-checker setup or results; public API and typed-interface promises; or an implementation workflow
class: documentation
---
# Python Source-Style Reference

Use this passive reference when a developer or reviewer needs general Python
source-style guidance. The [method hub](reference/python-source-style-guide.md) sets
the decision order for a conflict, and the [index](reference/README.md) carries one
question and one discriminating clue per page.

## Scope And Exclusions

Scope covers Python 3.11 and later source conventions: how a name, layout, callable,
comment, annotation, or coroutine boundary reads at the source. Work on Python 3.10 or
earlier falls outside the scope, because every statement here is bounded at or above
3.11 and an earlier claim would carry no version bound.

Four questions leave this scope, and the boundary that decides each one is the
surface the answer belongs to:

- **Project kind, runtime support, and source-tree placement.** What a project is,
  what it declares it supports, and where a module sits decide import resolution and a
  compatibility claim; those are runtime and packaging facts, not source conventions.
- **Formatter, linter, and type-checker configuration or results.** Which rules run,
  at which target, and what a run reported is a configured tool outcome, not a reading
  of the source.
- **Public API and typed-interface promises.** A caller-visible promise and a checked
  client contract outrank source style and change on their own approval path.
- **An implementation workflow.** Editing, testing, and validating a change are
  operation work; this reference supplies context and holds no authority to perform it.

The repository's deterministic utilities under `scripts/python/` follow their own
script contracts. Their CLI, layout, and test conventions stay repository-local and
are not defaults for a target project.

## Documentation Files

Read the page that owns the current question. Every example in this workspace is
documentary and illustrative; no formatter, checker, test, or interpreter was executed
for it.

- **Which evidence decides a style choice when two sources disagree?** Read
  [Method And Decision Order](reference/python-source-style-guide.md). The dispute sits
  between a language rule, a configured check, maintained code, a publisher guide, and
  a caller contract, not between formatter settings.
- **Which import form makes a dependency clear, and which name can a caller observe?**
  Read [Names, Imports, And Exports](reference/names-and-imports.md). The change
  touches a name, an import form, or an export list rather than a call's behavior.
- **Does a layout or control-flow rewrite preserve the branches and values the code
  means?** Read [Readable Layout And Control
  Flow](reference/readable-layout-and-control-flow.md). The edit looks cosmetic but may
  move a statement, skip an operand, or change what a loop visits.
- **Does a default, class attribute, copy, or decomposition persist or alias state
  across calls?** Read [Functions, Classes, And
  State](reference/functions-classes-and-state.md). The symptom appears after a call, a
  second instance, or a copy, not at the definition site.
- **What does a comment or docstring establish, and where is it consumed?** Read
  [Comments And Docstrings](reference/comments-and-docstrings.md). A maintainer-facing
  note and a caller-facing contract are being confused, or a documentation format is in
  question.
- **What does an annotation establish at parse, check, and run time?** Read
  [Annotations And Typing Idioms](reference/annotations-and-typing-idioms.md). The line
  is an annotation or typing construct, and the question is which observation applies
  rather than whether a runtime guard validates a value.
- **Does a coroutine's failure reach its caller?** Read
  [Async And Error Boundaries](reference/async-and-error-boundaries.md). The failure
  crosses an `await`, a task boundary, or a dropped reference rather than a plain call.

## Boundaries

- Repository and API contracts outrank source style. A project's own conventions take
  precedence over any convention stated here, and a public API promise is not a
  source-convention question.
- Formatting, naming, module boundaries, and public API design are separate questions
  with separate owners. A formatter's output decides neither a name nor a module
  boundary.
- External guides are attributed examples, not norms. PEP 8, the Google Python Style
  Guide, and publisher-specific conventions are cited where they document a rule; none
  is adopted as this workspace's default.
- Nothing here selects or configures a formatter, linter, or type checker, and no
  section states a procedure.

## Passive Use

This reference makes no decision, selects no formatter or checker, authorizes no
source change, and reports no completion. A route names an owner and starts no work.

- Runtime and import mechanics behind a source observation:
  `python-project-reference -> reference/runtime-and-importability.md#runtime-and-importability`.
- Rule selection, target selection, and formatter or checker mode:
  `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#tool-configuration-and-target-selection`.
- The public-API promise and deprecation channels:
  `python-project-reference -> reference/api-contracts-and-deprecation.md#api-contracts-and-deprecation`.
- An authorized production change: `python-project-writer -> #docs`.

## Docs

See the [Documentation Files](#documentation-files) above for the page that answers
each question, or the [index](reference/README.md) for the discriminating clue.
