---
name: python-project-reference
description: "Use when Python project context is needed for compatibility, layout, tooling, testing, dependencies, security, logging, or concurrency decisions."
selection:
  role: reference
  tags:
    actions: [reference, explain]
    inputs: [Python project context]
    outputs: [project guidance]
    topics: [project compatibility, project structure, project tooling]
    environments: [Python application, Python service, Python package]
    constraints: [passive, no side effects]
  use_when:
    - a request needs one or more project-level Python reference topics
  not_for:
    - a request asks to change Python source, tests, configuration, or distribution artifacts
    - a request is specifically about general naming, imports, docstring form, or annotation style
class: documentation
---
# Python Project Context Reference

Use this reference to reason about Python project constraints, tool behavior, and
common failure modes. Examples are explanatory; no target project has been inspected
or executed here.

This reference is passive: it does not make a project's decision, authorize changes,
select or run tools, validate a result, or report completion. Preserve this precedence:
existing project configuration and compatibility promises; applicable approved local
policy; then a proposed default only for a new or unconfigured project when a choice is
permitted. A link supplies context, not authority.

## Scope And Exclusions

This reference covers Python 3.11 and later; Python 3.10 and earlier is excluded.
CPython material is stated from documentation rendered as 3.15.2, and a page that
depends on a different branch names that bound where it applies.

- Source conventions: naming, imports, docstring form, and annotation style belong to
  the role route below, not to this reference.
- Project change work: source changes, tests, dependency and environment work, quality
  configuration, and distribution artifacts belong to their operation workspaces.

Workspace-specific rules for `scripts/python/` are owned by
`skill-script-python-writer`, and its CLI, test, and layout conventions are not defaults
for external user projects. Workers authoring `scripts/python/` may still load this
passive reference for general Python runtime, tooling, and testing mechanics.

## Route By Question

Each route starts with a question a reader can ask. The linked page owns the mechanism
and its version or mode bound; the [reference index](reference/README.md) adds the
discriminating clue for a symptom or a crossing concern.

- **Which interpreter ran, and which copy of the code did it import?** [Runtime And
  Importability](reference/runtime-and-importability.md) covers interpreter and
  `sys.path` order, layout, namespace packages, and `__init__.py` execution.
- **Is a requirement for consumers, for development, or only for this environment?**
  [Dependency Declarations And
  Resolution](reference/dependency-declarations-and-resolution.md) separates specifiers,
  markers, extras, groups, and the declaration, resolved-graph, lock, and installed
  states.
- **What did a check cover, and what does a clean result leave unchecked?** [Quality
  Scope And Check Effects](reference/quality-scope-and-check-effects.md) covers checker
  coverage, selected targets, and what `py.typed` obliges.
- **What does a passing run or a coverage percentage establish?** [Test Evidence And
  Coverage](reference/test-evidence-and-coverage.md) covers the collected set, the pass,
  and the recorded percentage.
- **Which source supplied a value, and can it reach an output?** [Configuration,
  Secrets, And Data
  Boundaries](reference/configuration-secrets-and-data-boundaries.md) covers the
  environment mapping, `tomllib`, `secrets`, and serializer exposure.
- **Which surface produced an output, and why is a record duplicated or incomplete?**
  [Logging And Records](reference/logging-and-records.md) covers hierarchy, propagation,
  configuration errors, and record content.
- **Did the work run in parallel, stop, or still complete?** [Async Tasks And
  Cancellation](reference/async-tasks-and-cancellation.md) covers the loop, task
  lifetime, cancellation, aggregation, and shutdown.
- **What may a consumer rely on, and what does a deprecation warning signal?** [API
  Contracts And Deprecation](reference/api-contracts-and-deprecation.md) covers the
  public promise, `__all__`, deprecation channels, and annotation contracts.
- **How should a name, import, docstring, or annotation be written?** This is the ninth
  route, by role: the `python-source-style-guide` documentation workspace owns general
  source conventions. Load
  `python-source-style-guide -> reference/python-source-style-guide.md` explicitly; its
  conventions are not project mechanics.

## Shared Boundaries

- A declaration is not execution. Declared support, a locked set, a green check, and
  a passing test are separate facts; none of them is a consumer result.
- A green check is not a consumer result. A passing Ruff or Pyright run records what
  reached the tool; it does not establish runtime correctness, test coverage, or a
  compatibility matrix.
- An example is not a compatibility matrix. Every example in this workspace is
  illustrative and was not built, installed, or executed for this page.

## Passive Use

Read the page that owns the question. Route when the question crosses a boundary.
This reference selects no tool, makes no decision, authorizes no change, and reports
no completion.

## Docs

Use the [reference index](reference/README.md) for domain questions and supporting
context.
