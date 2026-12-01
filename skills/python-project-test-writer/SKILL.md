---
name: python-project-test-writer
description: "Use when adding or maintaining tests, fixtures, helpers, or test layout in an existing Python project without changing production behavior."
selection:
  role: owner
  tags:
    actions: [change tests]
    inputs: [existing Python suite, source-observed behavior, coverage configuration]
    outputs: [validated test-only changes, test result report]
    topics: [Python tests, test collection, coverage context]
    environments: [Python application, Python service, Python package, Python library]
    constraints: [test-only changes, preserve project conventions]
  use_when:
    - "a request asks for test-only changes to an existing Python suite: cases, fixtures, helpers, or layout"
  not_for:
    - a request asks to change production behavior, even when regression tests are also needed
    - a request asks only for standalone quality configuration, checks, or reports
    - a request concerns the repository's scripts/python/ automation workflow
class: operation
---

# Test-Only Change Workflow

Change cases, fixtures, helpers, or layout in an existing Python test suite without
changing production source. Production-behavior changes and their directly coupled
regressions belong to `python-project-writer`; this operation owns standalone test-only work.

This workspace scopes its documented mechanics and version-sensitive statements to
Python 3.11+ and CPython. Report a request for an earlier interpreter or another
implementation as out of scope rather than answering it from these pages. The repository's
`scripts/python/` automation and its test conventions belong to the script-specific workflow;
those conventions are not project defaults.

## Routing Boundaries

- A request to add, change, or repair tests for existing behavior belongs here when the
  requester seeks no production outcome.
- Production behavior and directly coupled regression tests belong to `python-project-writer`.
  When a test exposes a defect, record the observed behavior and hand off the production
  change and its coupled regression instead of editing source.
- Tests for this repository's `scripts/python/` utilities belong to
  `skill-script-python-test-writer`; its conventions are not general project defaults.
- Runner, coverage, and standalone quality configuration, invocation, and check scope belong
  to `python-quality-workflow`.
- Dependency and environment changes belong to `python-project-dependencies`.
- Build, artifact, and publication questions belong to `python-package-distribution`.

## Normalize Input

Identify the project/suite, behavior to verify, requested test outcome, and authorized
paths/effects. Obtain the resolved pytest and coverage.py versions, and establish whether a
type check, a coverage run, or both are in scope. Ask before editing if these are materially
ambiguous; repository access alone grants no permission. For mixed requests, isolate the
authorized test-only part or ask if separation would change the result. Standalone quality,
dependency/environment, distribution, publishing, and deployment outcomes remain separate.

## Procedure

1. **Inspect the suite and behavior contract.** Read relevant source, cases, fixtures,
   helpers, discovery/layout rules, runner configuration, collection/test commands,
   and applicable checks and versions. An implementation detail alone is not the test
   oracle. If coverage informs the task, inspect its effective measurement context
   before choosing cases or interpreting a percentage.
2. **Design focused cases.** Cover the requested contract, boundaries, and relevant
   failures with observable expected outcomes: assert returned values or state changes,
   and assert documented rejection behavior rather than merely calling the code. Reuse
   fixtures/helpers for understandable setup and cleanup; avoid order dependence and
   shared mutable state. Parametrize cases only when their structure genuinely fits.
   Preserve project configuration and
   compatibility first, approved local policy next, and proposed defaults only where
   choice is permitted for new or unconfigured projects. Surface conflicts; impose no
   universal framework, taxonomy, assertion count, test ratio/total, or coverage target.
3. **Verify version-sensitive tooling.** Use the project's documented commands and
   resolved pytest and coverage.py versions, not flags inferred from reference examples.
   The details that change with those versions include configuration resolution and its
   documented 9.0/8.1 exception, import mode, fixture caching and finalization, plugin
   autoload, and coverage's core and percentage arithmetic. Obtain separate scoped
   authorization before checking current external primary documentation. If evidence,
   access, or authorization is missing, record the affected behavior, the version
   boundary, the command that would settle it, and what remains untested, then give a
   bounded authorized refresh handoff.
4. **Edit only authorized tests.** Preserve production files and unrelated tests.
   Do not incidentally migrate frameworks/layout, add infrastructure or dependencies,
   or change locks, runtime, runner, coverage, or standalone quality configuration. If tests
   expose a production defect, record observed behavior and the conflicting contract;
   neither repair production source nor weaken assertions to hide it. Stop dependent
   edits and hand the production change and coupled regression to `python-project-writer`.
5. **Validate collection and outcomes.** Review the diff, validate collection for the
   relevant targets, then run authorized configured tests and applicable test-related
   checks. Do not invent a gate, broaden the suite without authorization, or repair
   unrelated failures. Record exact commands, targets, versions when known, and
   results; distinguish new failures from pre-existing ones.

   For practical case patterns and oracle design, see
   [Test Design And Measurement](reference/test-design-and-measurement.md). For fixture
   cleanup, isolation limits, and coverage interpretation, see
   [Collection, Isolation, And Coverage](reference/collection-isolation-and-coverage.md).

   For coverage, record the measured source universe/denominator, test-file inclusion,
   line/branch mode, exclusions, configured threshold, report artifact, and tool
   version when known. Say when coverage was not run. Passing tests cover only collected
   cases and assertions; coverage measures execution, not oracle completeness or defect detection.

## Self-Validation

- The diff is test-only and respects the authorized paths and existing suite contract.
- Collection evidence covers the intended cases and their parametrized instances, or the
  report states the limitation and affected targets.
- The report states whether the tests were executed only or also type-checked, and names
  the check that supplies the latter when one was run.
- When coverage applies, report context including the measured source universe and
  denominator, and imply no universal threshold or policy.
- Reported results identify actual collection/assertion scope and measurement context,
  without implying untested compatibility or policy approval.

## Expected Output

Return the test-only change and a concise report of changed paths/cases, collection,
exact test/check evidence, coverage context when applicable, and production defects
for handoff. When coverage applies, name the measured source universe and denominator,
test-file inclusion, line or branch mode, exclusions, configured threshold, and report
artifact. Distinguish passed, failed, skipped, unavailable, deferred, and inconclusive
work; state any blocker and bounded next step.

## Docs

- [Reference Index](reference/README.md) — every reader question and the boundary between
  the two pages.
- [Test Design And Measurement](reference/test-design-and-measurement.md) — which value is
  the oracle, what a double leaves untested, whether the assertion would detect a wrong
  result, and whether a passing run checked types as well as behavior.
- [Collection, Isolation, And Coverage](reference/collection-isolation-and-coverage.md) —
  why a case was not collected, which copy of the code the run imported, what state
  survived between cases, and why a coverage percentage moved.

Explicitly load the named documentation skill before reading a relevant module below.
References supply passive context, not permissions, project policy, or completion evidence.

- `python-project-reference -> reference/test-evidence-and-coverage.md` — what a
  collected set, a passing run, and a coverage percentage establish.
- `python-project-reference -> reference/runtime-and-importability.md` — layout,
  import resolution, and editable-install exposure.
- `python-project-reference -> reference/api-contracts-and-deprecation.md` — public
  and typed contracts.
- `python-project-reference -> reference/quality-scope-and-check-effects.md` — what a
  green checker exit records.
- `python-source-style-guide -> reference/python-source-style-guide.md` — test/helper
  source conventions.
