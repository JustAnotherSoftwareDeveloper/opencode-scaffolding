---
name: python-domain-planning
description: "Use as planning reference for Python project change work: which outcome owns a request, what evidence closes a handoff, and which project layer an observation belongs to."
selection:
  role: reference
  tags:
    actions: [explain, plan]
    inputs: [Python project request]
    outputs: [planning context]
    topics: [outcome boundaries, Python project layers]
    environments: [Python application, Python service, Python package, Python library]
    constraints: [no side effects]
  use_when:
    - a request needs Python project change planning, outcome ownership, or project-layer identification
  not_for:
    - executing or editing a Python project, skill, or plan
class: planning
---
# Python Domain Planning Reference

This reference describes how Python project outcomes fit together, which operations
own them, and what evidence connects their work. It provides planning context, not
an execution procedure, permission to act, or evidence that a change is complete.

## Scope

Scope covers change planning for Python 3.11 and later projects: applications,
services, packages, and libraries. Within that scope the reference states which
outcome owns a request, what evidence closes a handoff, and which project layer an
observation belongs to.

Work on Python 3.10 or earlier falls outside this scope, because the workspace's
version statements begin at 3.11 and an earlier claim would carry no bound.

The repository's deterministic utilities under `scripts/python/` have their own
script contracts, so their conventions stay repository-local and do not define
project defaults.

## Provisional Five-Outcome Roster

These five names fix which outcome owns a request. The roster is provisional: it
names outcomes, not an orchestration rule, sequence, or delegation contract. The
procedure, tools, writes, and completion judgment belong to the operation that
owns the outcome.

- **Production behavior.** A caller-visible change in production code, with directly
  coupled regression tests. Its nearest competitor is test-only work: a failing test
  is evidence about the behavior, not a request to change tests. Owned by
  `python-project-writer`.
- **Test-only work.** Test cases, fixtures, helpers, or layout with production source
  untouched. Its nearest competitor is production behavior: exposing a defect in a
  test is not authorization to repair it. Owned by `python-project-test-writer`.
- **Dependency and environment work.** A decision to add, not add, replace, or defer
  a distribution, or a change to a declaration, resolution, lock, or environment. Its
  nearest competitor is package artifact work: a resolved version is not a built
  artifact. Owned by `python-project-dependencies`.
- **Standalone quality work.** A scoped check, a report, or explicitly authorized
  quality configuration with no source or test remediation. Its nearest competitor is
  production behavior: a diagnostic is a finding for an owner, not a repair
  authorization. Owned by `python-quality-workflow`.
- **Package artifact and consumer work.** What a built wheel or sdist contains, or
  whether an installed distribution imports and exposes its promised entry points. Its
  nearest competitor is dependency and environment work: resolution can succeed while
  no artifact exists for the target. Owned by `python-package-distribution`.

When a request mixes outcomes or compresses several wishes into one phrase,
[Outcome Boundaries](reference/outcome-boundaries.md#the-five-outcomes) gives the
clue that separates each outcome from its nearest competitor, the requested-result
and authorized-effects split, the decompression inventory, and the cross-owner
evidence-class roster.

## Passive Contract

This reference states which outcome owns a request, what evidence closes a handoff,
and where authority stops. It states no procedure, steps, tools, writes, delegation,
approval, or completion claim, and it creates no planner, execution workflow,
decision owner, or approval gate.

Existing project configuration and compatibility promises take precedence over any
proposed default. A proposed default applies only to a new or unconfigured project
when the request permits a choice.

Executable source-based plan production remains with `plan-writer`. This reference
supplies the planning vocabulary and the evidence-class roster a plan consults, and
it does not create, validate, or approve a plan.

## Scope Exclusions

- General source conventions: `python-source-style-guide`, because this workspace
  names ownership and layer boundaries and source style sits outside both.
- Tool behaviour, runtime semantics, import mechanics, and API contracts:
  `python-project-reference`, because that reference carries the publisher-level
  mechanism and this workspace routes to it rather than restating it.
- Script authoring under `scripts/python/`: `skill-script-python-writer` and
  `skill-script-python-test-writer`, because deterministic repository utilities
  follow their own script contracts.
- Executing, editing, or approving a change: the operation that owns the outcome,
  because this reference supplies context and holds no authority.

## Docs

The [reference index](reference/README.md) routes a requested outcome to its owner
entrypoint and to the local page that carries the structural context; a route is
navigation only and creates no delegation, sequence, or permission.

For the layer question, [Python Project
Layers](reference/python-project-layers.md#ordered-inventory) gives the layer
inventory, the observation that identifies each layer, and the mixed-clue worked case
that resolves a checkout, lock, check, and test result against each other.

For the publisher-level mechanics behind a layer, explicitly load the named
`python-project-reference -> reference/runtime-and-importability.md#ordered-inventory`
page; this workspace states the layer distinction and does not restate that
reference's canonical page.
