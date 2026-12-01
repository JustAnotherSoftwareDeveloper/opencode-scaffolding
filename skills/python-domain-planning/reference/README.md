# Planning Index

This index routes a Python project-change planning question to the operation that owns
the outcome and to the local page that carries its structural context. It answers no
project question itself and states no mechanism.

## Applicability

These routes apply to change planning for Python 3.11 and later project work:
applications, services, packages, and libraries. They do not apply to Python 3.10 or
earlier, to the repository's `scripts/python/` utility conventions, or to executing,
editing, or approving a change.

## Route By Requested Outcome

Each route names the requested outcome as a consumer question, the clue that
distinguishes it from its nearest competitor, the owner entrypoint, and one local note
anchor. The routes are navigation only.

- **Who owns a caller-visible production change and its directly coupled regression
  tests?** Clue: the request names a behavior, defect, or feature that a caller observes
  and whose regression test would fail before the change. Owner:
  `python-project-writer -> SKILL.md#procedure`. Local note: [Outcome
  Boundaries](outcome-boundaries.md#the-five-outcomes) states this outcome against its
  nearest competitor.
- **Who owns test-only work that must leave production source untouched?** Clue: the
  request names only test paths, fixtures, helpers, or test layout and excludes
  production edits. Owner: `python-project-test-writer -> SKILL.md#procedure`. Local
  note: [Outcome Boundaries](outcome-boundaries.md#the-five-outcomes) separates this
  outcome from the production repair.
- **Who decides a dependency, declaration, lock, or environment change?** Clue: the
  request names a package, version, declaration, lock, or environment effect, or asks
  whether to add a dependency. Owner: `python-project-dependencies -> SKILL.md#procedure`.
  Local note: [Outcome Boundaries](outcome-boundaries.md#non-absorption-rules) keeps an
  evaluation decision separate from the effects it recommends.
- **Who owns a scoped check, report, or explicitly authorized quality configuration?**
  Clue: the request asks for diagnostics or quality configuration and includes no source
  or test remediation. Owner: `python-quality-workflow -> SKILL.md#procedure`. Local
  note: [Outcome Boundaries](outcome-boundaries.md#the-five-outcomes) distinguishes the
  check from a production repair.
- **Who owns a package build, install, or consumer-import check?** Clue: the request
  names a wheel, sdist, install, entry point, or consumer import. Owner:
  `python-package-distribution -> SKILL.md#procedure`. Local note: [Outcome
  Boundaries](outcome-boundaries.md#the-five-outcomes) separates an artifact from a
  resolved dependency.
- **Which project layer does an observation belong to?** Clue: the request mixes a
  checkout import, a lock, a green check, and a test pass, and the responsible owner is
  unclear. Owner: [Python Project Layers](python-project-layers.md#ordered-inventory)
  names the owner page for each layer. Local note: [Outcome
  Boundaries](outcome-boundaries.md#surprising-results) reads an observation that looks
  like a defect.
- **Which evidence closes a handoff between two owners?** Clue: the request crosses
  owners and the open question is what each evidence class establishes before the next
  owner acts. Owner: [Outcome
  Boundaries](outcome-boundaries.md#cross-owner-evidence-class-roster) states one bound
  per evidence class. Local note: [Python
  Project Layers](python-project-layers.md#ordered-read-the-checkout-works-and-the-installed-package-does-not)
  gives the ordered routing read.

## Reference Depth

For the publisher-level mechanism behind an evidence class, load the named
`python-project-reference` page explicitly:
`python-project-reference -> reference/runtime-and-importability.md#ordered-inventory`,
`python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`,
`python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`,
and
`python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`;
the remaining reference pages cover configuration, logging, async, and API contracts.
Read the question's owner page first, then the reference page that states the mechanism.
This workspace states the layer distinction and does not restate those pages.

## Index-Only Limit

This index carries routes, applicability, and this boundary only. It states no
procedure, tool, write, delegation, approval, or completion claim, and a route grants no
operation, tool, edit, permission, sequence, approval, or completion authority. Naming
an owner creates no planner, decision owner, or approval gate.
