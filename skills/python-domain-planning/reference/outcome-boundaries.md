# Outcome Boundaries

This page answers which of the five Python project-change outcomes owns a request,
how a requested result differs from the effects a request authorized, and what each
evidence class closes before the next owner acts. It refuses the adjacent question of
how to execute any outcome: the procedure, tools, writes, and completion judgment
belong to the operation that owns the outcome. It also refuses the layer question of
where an observation sits in a project, which the sibling planning page answers.

## What This Page Uses, In Order

1. The five outcomes, each with a clue written against its nearest competitor.
2. The requested-result and authorized-effects split.
3. A decompression inventory for five compressed Python phrases.
4. One named scope-mismatch diagnostic.
5. A cross-owner evidence-class roster with one bound and one route per class.
6. A surprising-result inventory with Python discriminators.
7. Three combined-owner worked cases.
8. The non-absorption rules consolidated from the retired workflow pages.
9. Limits, diagnostics, and the ownership footer.

## The Five Outcomes

The five names are the family's fixed vocabulary for a request. Each clue is written
against the outcome it is most often confused with. The roster is provisional: it
fixes which outcome owns a request, not an orchestration rule, sequence, or delegation.

- **Production behavior.** The requested result changes what a caller of the project
  observes from production code. Its nearest competitor is test-only work: a failing
  test is evidence about the behavior, not a request to change tests, and the
  production owner carries directly coupled regression tests with the change.
- **Test-only work.** The authorized effect is limited to test cases, fixtures, helpers,
  or layout, and production source stays untouched. Its nearest competitor is
  production behavior: exposing a defect in a test is not authorization to repair it,
  and a request that already asks for the repair belongs with production behavior.
- **Dependency and environment work.** The request decides add, no-add, replace, or
  defer for a distribution, or changes declarations, resolution, a lock, or an
  environment. Its nearest competitor is package artifact work: a resolved version is
  not a built artifact, and a declaration is not an installed consumer result.
- **Standalone quality work.** The request is a scoped check, a report, or explicitly
  authorized quality configuration, and no source or test remediation is included. Its
  nearest competitor is production behavior: a diagnostic is a finding for an owner,
  not a repair authorization.
- **Package artifact and consumer work.** The request asks what a built wheel or sdist
  contains, or whether an installed distribution imports and exposes its promised entry
  points. Its nearest competitor is dependency and environment work: resolution can
  succeed while no artifact exists for the target, and an artifact can be built while
  its install still fails.

## Requested Result And Authorized Effects

The requested result is the observable outcome the requester wants. The authorized
effects are the files, environment, artifact, or external state a change may touch.
They are separate facts. A request can name a result without authorizing the effect
that produces it, and an authorization can cover an effect without making its result
the requested outcome. Ask the requester when a different reading changes the outcome
name, widens the file or environment set, or adds publication or deployment.

### Decompression Inventory

Each phrase below compresses materially different outcomes. The phrase alone
authorizes none of them, and its readings do not form a sequence.

**"make the package release ready."** The readings are:

- a caller-visible behavior fix: production behavior, with production source and
  directly coupled regression tests as the authorized effects;
- a built-wheel import and entry-point check: package artifact and consumer work, with a
  build and a temporary install as the authorized effects;
- a declaration, lock, or environment refresh: dependency and environment work, with
  only the named declaration, lock, or environment change authorized;
- a check report: standalone quality work, with read-only diagnostics and any named
  cache or report destination authorized;
- a test-only change: test-only work, with test paths as the authorized effects.

**"add type checking and make it pass."** The readings are:

- checker selection, configuration, and a run: standalone quality work, with a
  configuration edit only if separately authorized, plus report and cache destinations;
- an annotation or source change until the checker is green: production behavior, with
  source and directly coupled tests as the authorized effects;
- a checker dependency or development-group addition: dependency and environment work,
  with the declaration, lock, or environment change authorized;
- a typed surface or `py.typed` marker delivery: package artifact work, with package
  data, metadata, build, and install effects authorized.

"Make it pass" does not authorize source edits when only a report was requested.

**"move the project to uv."** The readings are:

- a manager, declaration, lock, or environment change: dependency and environment work,
  with those files and that environment as the authorized effects;
- an artifact rebuild with a different backend: package artifact work, with build
  configuration, artifacts, and install evidence as the authorized effects;
- a configured quality-command change: standalone quality work, with quality
  configuration authorized only when the request names it;
- an import, layout, or source rewrite: production behavior, with source and directly
  coupled tests as the authorized effects.

The phrase does not by itself authorize a lock rewrite, a source edit, or a build.

**"the wheel is broken."** The readings are:

- an archive that omits a promised file or metadata member: package artifact work, with
  build configuration, artifact, and install evidence as the authorized effects;
- a resolved version with no artifact for the target: a dependency and artifact
  boundary, with the dependency decision and the build treated as separate effects;
- incorrect installed behavior: production behavior, with source and directly coupled
  tests as the authorized effects;
- a missing or failing installed entry point: package artifact and consumer work, with
  entry-point metadata, build, and install effects authorized.

The observation needs a diagnosis before any effect is chosen.

**"the test fails."** The readings are:

- a production defect: production behavior, with source and a coupled regression test
  as the authorized effects;
- test-only evidence of a defect: test-only work, with test paths as the authorized
  effects;
- a collection, import, or fixture problem: test-only work, with test configuration and
  test paths as the authorized effects;
- a check or report failure: standalone quality work, with diagnostics only;
- a package missing from the environment: dependency and environment work, with a sync
  or install authorized only when the request names it.

A failing test does not name its own owner.

### Scope Mismatch Diagnostic

**Scope mismatch.** A scope mismatch exists when producing the requested result
requires an effect the request did not authorize, or when the authorized effect cannot
produce the named result. A consumer-import check that would require a build and
install, and a request to make a test pass that would require a production edit, are
both scope mismatches. The mismatch is a question to the requester; it is not
permission, a work order, or a reason to widen scope.

## Cross-Owner Evidence-Class Roster

Each class appears once. The bound is this page's statement of what the evidence
closes; the mechanism behind the bound stays on the owner page. Each route names the
owner page that states that mechanism.

- **Declared support.** A declared Python range is an installer-facing floor and not a
  tested target, so a declaration closes neither a run nor a support matrix. Route:
  `python-package-distribution -> reference/metadata-and-declared-surface.md#requires-python`.
- **Resolved lock.** A lock closes the resolution one named manager recorded for its
  locked target set; it records no environment and no artifact. Route:
  `python-project-reference ->
  reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`.
- **Installed environment.** An installed environment closes what one interpreter and
  platform contained at one moment; it is not resolution for another target and not
  artifact content. Route: `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-installed-dist-info-record`.
- **Tested target.** A tested target closes the interpreter, platform, and dependency
  set that a particular run exercised; it is neither the declared range nor an untested
  target. Route: `python-project-reference ->
  reference/runtime-and-importability.md#declared-support-is-a-floor-not-a-tested-target`.
- **Green Ruff run.** A Ruff 0.17.3 green exit closes a negative result for the selected
  rules over the files that invocation read; it does not close the repository, a rule
  outside the selection, or runtime behavior. Route:
  `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#ruff-configuration-discovery`.
- **Green type check.** A Pyright 1.1.414 green exit closes the analyzed program in its
  mode; it does not close unannotated bodies, `Any` boundaries, unresolved imports,
  suppressed diagnostics, or runtime values. Its runtime-silence consequence is that an
  annotation validates nothing at run time. Route: `python-project-reference ->
  reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`;
  per-construct runtime gaps are stated at `python-source-style-guide -> reference/annotations-and-typing-idioms.md#per-construct-gaps`.
- **Pytest pass.** A pytest 9.2.0 pass closes the assertions of the executed items; it
  does not close a case the invocation did not select or a requirement that no
  assertion expressed. Route: `python-project-reference ->
  reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`.
- **Coverage percentage.** A coverage.py 7.17.2 percentage closes execution inside its
  measured universe; it is not a defect rate, a contract, or a result comparable across
  modes, execution cores, or providers. Route: `python-project-reference ->
  reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`.
- **Wheel import versus checkout import.** A wheel import closes the installed
  distribution's importable surface for its target, while a checkout or editable import
  closes the development copy; the second is not consumer evidence. Route:
  `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#checkout-importability-limits-checkout-evidence`.

## Surprising Results

An observation that looks like a defect can belong to a different evidence class. Each
item names the discriminator that decides the class and what stays open.

**A changed file is absent from a green check.** Under Ruff 0.17.3 or Pyright 1.1.414,
the discriminator is the configuration file the invocation resolved, the target version
it assumed, and whether the invocation read the file. Absence decides only that the
selected program did not report on that file; it does not establish that the file is
clean, that another tool omitted it, or that an exclusion pattern is wrong. The
selection and invocation question is the
[Green Ruff run and Green type check bounds](#cross-owner-evidence-class-roster);
the result bound is at `python-project-reference ->
reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.

**Coverage moves after a test move.** Under coverage.py 7.17.2, the discriminator is the
mode, the measured source set, test-file inclusion, and whether the set of possible
items changed. The observation decides that the measured universe changed; it does not
establish a behavior regression or a lost assertion. The coverage configuration
question is the [Coverage percentage bound](#cross-owner-evidence-class-roster); the
recording and comparability bound is at `python-project-reference ->
reference/test-evidence-and-coverage.md#comparability-across-modes-cores-and-providers`.

**The checkout works and the installed package fails.** Under CPython 3.11 and later,
the discriminator is the copy an import reports through `module.__file__` or
`sys.path`, whether the environment is editable, whether the import path belongs to a
namespace portion rather than a regular package, and whether the installed entry-point
record exists. The observation decides that the run exercised a different copy or
surface; it does not decide that the archive omits a file, that the code is defective,
or that an install is broken. The artifact-versus-checkout question is the
[Installed environment and Wheel import versus checkout import
bounds](#cross-owner-evidence-class-roster); import resolution is at
`python-project-reference -> reference/runtime-and-importability.md#editable-install-as-an-exposure-limit`.

## Combined-Owner Worked Cases

Each case names both owners, the evidence each closes, and what neither establishes.

**A behavior fix with directly coupled regression tests, plus a separate check
request.** The production owner changes the behavior and carries the regression test
that fails before and passes after. The quality owner, only when a report is separately
requested, names the tool version, configuration, analyzed set, and result. The writer's
evidence closes the changed behavior and its coupled test; the quality report closes the
selected program. Neither establishes that a built wheel imports, that another target is
supported, or that the quality run authorized the fix.

**A feature that needs a package.** The dependency owner records no-add, add, replace,
or defer, and applies declaration, lock, or environment effects only when each is
separately authorized. The production owner implements against the API that dependency
evidence supports and adds directly coupled tests. The dependency record closes the
decision and any authorized environment effect; the writer's tests close the requested
behavior in the resolved environment. Neither establishes that an artifact for the
target exists or that a built distribution ships the dependency; artifact evidence
remains with distribution.

**A quality report that exposes a production defect.** The quality owner reports the
exact invocation, version, configuration, analyzed set, and diagnostic. The production
owner, under a separate authorization, reproduces the behavior and changes the smallest
production scope with a coupled regression test. The quality report closes what the
selected program reported; the writer's change closes the behavior and its test. Neither
establishes that the defect is the only failure, that assertions cover the contract, or
that the report authorized remediation.

## Non-Absorption Rules

The retired workflow pages stated these boundaries in their notes and repeated
authority blocks. They appear once here.

- A production fix and its directly coupled regression tests are one production
  outcome; independent test-only work and standalone quality work are separate outcomes
  with their own authorization.
- A diagnostic, a failing test, or a dependency recommendation is evidence, not
  permission to edit source, tests, configuration, declarations, locks, environments, or
  artifacts.
- Evaluation-only dependency work ends at the decision record; add, replace, remove,
  lock, install, and sync effects each require the authorization the request names, and
  no-add and defer are valid outcomes.
- A dependency declaration is not an artifact. A failed install does not authorize a
  declaration change, and artifact work does not choose dependencies.
- Common metadata fields, tags, artifacts, and entry points are not implicit
  requirements; publication, upload, registry administration, provenance policy, and
  deployment stay outside all five outcomes.
- One build, install, check, test run, or coverage result closes only the target,
  configuration, and evidence class it names; an unavailable environment is a blocker,
  not install permission, and untested targets stay unproven.
- A diagnostic invocation can write caches or reports without a source edit; autofix,
  source formatting, and suppression generation are source or test changes, not
  quality outcomes.
- A configured coverage threshold is a gate, not proof, and a coverage result does not
  establish assertion adequacy or defect containment.
- Legal, security, and license questions outside the project's evidence scope need the
  responsible owner; this page creates no approval gate.

## Failure And Diagnostic Inventory

- A green check is reported while a changed file has no diagnostic. The file was outside
  the selected program or its rule selection; the observation is not a clean-file
  verdict.
- A coverage percentage moves with no source edit. The mode, source set, or test
  inclusion changed; the observation is not a behavior regression.
- A checkout import passes while an installed import fails. The runs resolved different
  copies or entry-point surfaces; the observation is not an install verdict.
- A lock is current while the environment lacks a declared package. The lock and the
  environment are different facts; the observation is not a resolution failure.
- A quality report names a production defect. The report is a finding for the production
  owner; it is not remediation authority.
- A dependency decision recommends add while declarations and locks are unchanged. The
  recommendation is a decision record; it is not an effect.
- A wheel builds while a clean install fails. The build result is artifact evidence; it
  is not consumer evidence.
- A test fails while only a test outcome was requested. The failure is test-only
  evidence; it does not authorize a production fix.

## Limits And Evidence

This page reports documented mechanism drawn from the owner pages and the named tool and
specification documentation; no build, install, import, check, test run, coverage
measurement, or probe was performed for it, and every example is illustrative.

The family scope is Python 3.11 and later. CPython material is a 3.15.2 rendering with
the 3.11.18 branch consulted where a claim depends on it; PyPA, uv, Ruff, Pyright,
pytest, and coverage.py documentation is rolling as inspected on 2026-12-01. The named
tool versions are Ruff 0.17.3, Pyright 1.1.414, pytest 9.2.0, and coverage.py 7.17.2.

The Ruff default-rule account stays version-framed: the documentation reports 59 default
rules before 0.16.0 and 413 from 0.16.0, with preview as a separate surface. A rule
count is not portable across versions, and this page states no universal default set.

The editable-install expectation remains a live gap. The installer-side statement that
consumer behavior follows regular installs and the backend's stated non-guarantees,
both read in the documentation inspected on 2026-12-01, do not resolve each other.
Under either reading, a checkout or editable import is not consumer evidence, and this
page takes no side in the disagreement.

The unstated pytest single-interpreter default, the numeric process status of an
unhandled exception, the `.py`-versus-extension precedence, the Ruff outcome for a path
that matches no files, and the Pyright rendered-site access remain unasserted gaps, not
rules.

No project policy, compatibility promise, completion claim, planner, decision owner, or
approval gate is created here. No reader-comprehension measurement exists; this page
claims a vocabulary and checkable bounds, not measured clarity.

## Ownership And Routing

This page owns the five-outcome vocabulary, the requested-result and authorized-effects
split, the decompression readings, the cross-owner evidence bounds, the surprising-
result inventory, and the consolidated non-absorption rules. It states no procedure and
executes nothing.

- Production behavior execution: the production behavior role.
- Test-only execution: the test-only role.
- Dependency and environment execution: the dependency and environment role.
- Standalone quality configuration and checks: the standalone quality role.
- Package artifact build and install: the package artifact and consumer role.

The mechanisms behind the evidence-class bounds are on the owner pages named in the
roster. The layer question is refused here; the adjacent planning page owns which layer
an observation belongs to.

These routes are reading pointers. They grant no operation, tool, edit, permission,
sequence, approval, or completion authority. This page creates no planner, decision
owner, or approval gate.
