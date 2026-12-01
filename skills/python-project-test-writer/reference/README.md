# Test-Writer Index

Choose the page by the question you need answered. Each route leads with that question
and the clue that separates it from the neighboring question.

## Route By Question

- **Which value does a test prove, what does a double leave untested, and would the
  assertion fail on a wrong result?** Clue: a doubtful expected value or oracle, a
  replaced seam whose real boundary is unnamed, an assertion that would accept a wrong
  result, or a passing run read as proof that types were checked.
  [Test Design And Measurement § Where The Expected Value Comes From](test-design-and-measurement.md#where-the-expected-value-comes-from)
- **Why was a case not collected, which copy of the code did the run import, what state
  survived between cases, and why did a coverage percentage move?** Clue: a discovery
  root, naming pattern, or filter; a module-name collision or a checkout-versus-installed
  import; a case green alone and red with its neighbors; a changed coverage denominator.
  [Collection, Isolation, And Coverage § Collection Inputs And The Documented Defaults](collection-isolation-and-coverage.md#collection-inputs-and-the-documented-defaults)

## Applicability

The workspace covers test-only changes to cases, fixtures, helpers, and suite layout in
an existing Python project. Changing production behavior, including a regression test
coupled to that change, is outside it. Standalone quality configuration and checks,
dependency and environment decisions, artifact production, and the repository's
`scripts/python/` automation also stay with their own owners; those conventions are not
project defaults.

## Limits

Collection, isolation, and percentage facts are specific to the installed pytest
version, the active plugin set, the installed coverage.py version, and the project's own
configuration. A page's documented behavior is not evidence for another version, plugin
set, or project. Each answer page states its own evidence class; a claim holds only for
the version, mode, configuration, and evidence type it names.

## Boundaries

This index is a routing surface only. Every route is a reading pointer; it grants no
operation, tool, edit, permission, sequence, approval, or completion authority.
