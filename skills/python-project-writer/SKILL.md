---
name: python-project-writer
description: "Use when changing production behavior in an existing Python application, service, internal package, or library."
selection:
  role: owner
  tags:
    actions: [change production behavior]
    inputs: [Python project, behavior change request]
    outputs: [implemented behavior, validated change report]
    topics: [production Python source, directly coupled regression tests]
    environments: [Python application, Python service, Python package, Python library]
    constraints: [bounded authorized changes, preserve compatibility]
  use_when:
    - a request asks to implement or modify production behavior in a Python project
  not_for:
    - a request asks only to add, change, or repair tests without changing production behavior
    - a request asks for standalone quality configuration or check/report work
    - a request asks to choose or change dependencies, environments, or locks
    - a request asks to build or change distribution artifacts, publish, or deploy
class: operation
---
# Production Behavior Change Workflow

Change production behavior in a Python application, service, internal package, or
library, including only the regression tests directly coupled to that change. Four
outcomes stay outside this operation, and each has an owner:

- A test-only request belongs to `python-project-test-writer`, which owns the test-only
  change workflow.
- Standalone quality configuration, invocation, and check/report work belongs to
  `python-quality-workflow`, which owns the scoped quality workflow.
- Choosing or changing dependencies, environments, or locks belongs to
  `python-project-dependencies`, which owns the dependency decision and change workflow.
- Building or changing distribution artifacts, publishing, or deploying belongs to
  `python-package-distribution`, which owns the distribution workflow.

Use the linked mechanics for Python 3.11 and later; they do not establish behavior
on Python 3.10 or earlier. Keep `scripts/python/` conventions with this repository's
utility scripts rather than applying them as defaults to a target project.

## Normalize Input

Identify the target project, intended observable behavior, actual target environment,
declared support, compatibility constraints, and authorized paths and effects. Ask
before editing if these are materially ambiguous; repository access alone grants no
permission. Stop any effect that needs additional authorization or an unresolved
project-policy decision.

## Procedure

1. **Inspect the affected behavior and its interpreter.** Trace implementation, callers,
   public imports, documented and typed interfaces, runtime, security, and reliability
   constraints, and the tests that observe them. Establish which interpreter and
   on-disk environment will run the checks from the invocation itself, not from a
   manifest, a lockfile, a `.venv` name, or a green command in terminal history. Bound
   the smallest authorized production edits and directly coupled regression tests;
   surface a conflict instead of silently migrating configuration.
2. **Establish declared support separately.** Read the distribution metadata's Python
   range and the compatibility promises the project publishes. A declared floor is
   installer-facing metadata, not a tested target: it neither describes the interpreter
   that ran nor guarantees a consumer's environment. Where declared support and the
   selected interpreter disagree, report both facts and name any authorized change that
   would resolve the difference.
3. **Resolve the typing surface and version-sensitive details.** Identify annotations,
   `__all__`, a shipped `py.typed` marker, and typed-client promises, and treat
   annotations as static metadata rather than runtime guards. Ground syntax, APIs, and
   commands in permitted target-project and version evidence; obtain separate scoped
   authorization before checking external primary documentation. Name the dimension at
   risk: `TaskGroup` and `uncancel` introduction versions, `tomllib` availability,
   per-construct typing gaps, pytest configuration and import-mode behavior, or tool
   defaults that vary by invocation. When a required fact is unavailable, record the
   affected behavior, the version boundary, and the command that would settle it, then
   defer that detail as non-executable instead of guessing.
4. **Implement the behavior and its test surface.** Make the bounded production change
   and its directly coupled regression tests; preserve unaffected names, imports,
   interfaces, supported versions, and local conventions, and keep sensitive values out
   of source, test output, logs, and reports. Establish the test surface from the
   project's configured pytest: a green run supports the cases and assertions it
   collected, an uncollected case supplies no evidence, and `prepend` changes what is
   importable. Select cases from the caller surfaces the change touches: returned value,
   mutated state, failure channel, public import path, timing, side effects, and cleanup.
   Do not migrate fixtures, add a dependency, raise a coverage gate, or repair an
   unrelated defect to make the change appear complete.
5. **Validate the installed distribution and report each artifact.** Run applicable
   project-configured tests and checks when authorized and available. Name the artifact
   every check read — source tree, built wheel, or editable install — and keep the five
   validation promises (behavior, compatibility, static conformance, runtime support,
   state and cleanup) separate for each artifact. A checkout or editable run supplies no
   consumer evidence, and the installed record belongs to the distribution owner. Record
   exact commands, versions when known, targets, and results; separate new failures from
   pre-existing ones; identify skipped, unavailable, deferred, or inconclusive checks. If
   an effect exceeds scope, stop that effect and name the owner or authorization it needs.

## Self-Validation

- The diff contains only authorized production changes and directly coupled tests.
- Each of the five surfaces — interpreter and environment, declared support, typing
  surface, collected tests, installed distribution — has its own evidence, and no
  inference from one supplies another.
- Each claimed result rests on checks of the artifact those checks actually read;
  untested compatibility, security, policy approval, and deployment stay unclaimed.
- The report names which caller-observable surface — returned value, mutated state,
  failure channel, public import path, timing, side effect, or cleanup — each added or
  changed regression case observes and which cases the run did not collect.

## Expected Output

Return the change and a concise report of observable behavior, changed paths, the target
environment and declared support, the typing surface, the collected test scope, and the
artifact each check covered with its exact validation evidence. State remaining gaps,
including untested versions, platforms, or consumer installs. If blocked or unchanged,
state why and the bounded next step.

## Docs

- See the [Reference Index](reference/README.md) for every reader question and page
  boundary.
- Read [Behavior And Caller Contracts](reference/behavior-and-caller-contracts.md) when
  the change may alter what a caller observes — a returned value, a mutated object, a
  failure channel, a public import path, timing, or a side effect.
- Read [Change Design And Validation](reference/change-design-and-validation.md) when the
  change crosses project boundaries or version-sensitive APIs, when project clues
  disagree, or when the question is how far validation must reach.

For domain context, explicitly load the named documentation skill before reading a
relevant module. These references are passive: they grant no effects, project policy,
or validation evidence.

- `python-project-reference -> reference/runtime-and-importability.md` — layout,
  import resolution, declared support.
- `python-project-reference -> reference/api-contracts-and-deprecation.md` — public
  API promise, export index, and deprecation channels.
- `python-project-reference -> reference/test-evidence-and-coverage.md` — test
  evidence and what a passing run establishes.
- `python-project-reference -> reference/quality-scope-and-check-effects.md` — what a
  green checker exit records.
- `python-project-reference -> reference/dependency-declarations-and-resolution.md` —
  interpreter and resolved-environment context.
- `python-project-reference -> reference/configuration-secrets-and-data-boundaries.md` —
  secrets and sensitive data.
- `python-project-reference -> reference/logging-and-records.md` — log and context
  records.
- `python-project-reference -> reference/async-tasks-and-cancellation.md` — task,
  thread, process, synchronization, and shutdown behavior.
- `python-source-style-guide -> reference/python-source-style-guide.md` — source
  conventions.
