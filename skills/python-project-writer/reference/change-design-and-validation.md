# Change Design And Validation

An authorized production change is bounded by project facts that look interchangeable and
by checks that answer narrower questions than a green result suggests. This page answers
which facts bound a Python change and how far validation reaches: it separates seven
project facts, reconciles clues that appear to disagree, traces which artifact each check
covered, keeps five validation promises apart, selects regression cases from the caller
surfaces the change touches, and states what a report may claim. It refuses the
caller-contract question — what a caller observes in returned values, failures, timing,
and side effects — which belongs to the sibling Behavior And Caller Contracts page, and
leaves test design, quality configuration, dependency decisions, and artifact production
to their owners.

The subject is production Python source and directly coupled regression tests in a
project that supports Python 3.11 or later. Project facts are observations of the
project, not a support matrix; a declared range, one selected interpreter, one green run,
and one installed environment answer different questions.

## Ordered Inventory

1. The seven project facts that bound the change, each with its owner.
2. A reconciliation procedure for clues that disagree, with one worked Python case.
3. The artifact trace: source tree, built wheel, and editable install as the evidence
   axis.
4. The five validation promises, extended with the artifact each check read.
5. Regression scope selected from caller surfaces, with containment rules.
6. A validation boundary for failure and timing behavior, routed to the sibling page.
7. The report fields and the per-claim evidence class.
8. The observable diagnostics, the limits of this page, and its ownership.

## Establish Effective Project Context

Start from the package or module the change touches, not from the repository root. A
`pyproject.toml`, a virtual environment directory, or a green command in the terminal
history does not by itself identify which interpreter ran, which artifact was read, or
which consumer the change reaches. Inspect the invocation, the configuration it selected,
and the environment it used, then keep these seven facts distinct.

- **Interpreter.** On CPython 3.11 and later, `sys.executable` and `sys.version` report
  which executable and version ran in the process. This fact does not describe what the
  project declares or what a consumer installs, and an import may resolve to a different
  copy than the one under test. Layout and import-resolution mechanics are stated in
  `Runtime And Importability` through the route in [Ownership And Routing](#ownership-and-routing).
- **Virtual environment.** Which on-disk environment supplies that interpreter and its
  installed packages, and whether the invocation used it by path or by activation.
  Environment changes and their effects are stated in `Evaluation And Environment
  Changes` through the dependencies route in the ownership section.
- **Declared support.** What the distribution metadata promises about Python versions.
  The declaration, the selected interpreter, and the tested target remain separate
  facts; the declaration half is stated in `Runtime And Importability` through the
  ownership route.
- **Resolved dependencies.** Which versions a resolver selected for its target set, and
  what the lock records. The distinction among declaration, resolved graph, lock, and
  installed state is stated in `Dependency Declarations And Resolution` through the
  already-direct route recorded in the ownership section.
- **Tests.** Which cases were collected and which assertions actually ran. For the
  pytest version the project resolves, a green run may omit a case that was never
  collected, so the run's scope is a separate fact from the source change, and
  `prepend` changes what is importable. Collection, import-mode, and fixture mechanics
  are stated in `Collection, Isolation, And Coverage` through the test-writer route in
  the ownership section.
- **Static checks.** Which invocation ran, the tool and version it used, and the files
  it examined; the configuration it selected is a named input, not a selection this page
  teaches. Checker scope is stated in `Quality Scope And Mutation` through the quality
  route in the ownership section.
- **Installed distribution.** In the environment and with the installer the project
  used, what it contains and which installed form supplied the imported code. The
  exposure limit is stated in `Runtime And Importability` through the ownership route,
  and the installed record is a distribution-workspace question.

The distinction among all seven is the point of the list: no fact substitutes for
another. An observation that disagrees with another clue is a finding to report, not a
prompt to pick the more convenient fact.

## Reconcile Conflicting Project Clues

A project can present clues that look contradictory while each is accurate for its own
question. Reconcile them by asking which fact each clue belongs to and which artifact it
describes; do not average them, and do not let the most recent command decide. An
unresolved clue is a report item.

Suppose a project declares `requires-python = ">=3.11"` in `pyproject.toml`, its
`.venv` reports Python 3.9.18, its test suite is green in that environment, and its CI
records a Python 3.11.18 job that is also green. The change touches
`acme_metrics/report.py`. The following values are illustrative and were not executed
for this page.

1. **Attach each clue to a fact.** The declaration is the declared-support fact, the
   `.venv` version is the interpreter and environment fact, the local green suite is the
   tests fact, and the CI job is a tested-target observation.
2. **Read the declaration for what it says.** The metadata records the project's
   declared Python range. It does not state which interpreter ran locally, and it does
   not create a test matrix.
3. **Read the environment for what it ran.** The local suite executed on 3.9.18, which is
   outside the declared range. Its green result is evidence about that interpreter,
   platform, and dependency set only; it cannot be transferred to 3.11.
4. **Read the test run for what it collected.** A green run supports the cases and
   assertions it collected. The suite may not import the affected module at all, and a
   passing case does not establish the requirement behind it.
5. **Read the CI job as one target.** The 3.11.18 job is a tested target if it ran the
   changed code in a comparable environment; it is not evidence for 3.12, for another
   platform, or for a consumer installation.
6. **Name the unresolved conflict.** Declared support and the local environment disagree.
   The resolution is an authorized environment or declaration change, not another run in
   the same `.venv`. Until that change is authorized, report the local observation, the
   declared range, and the untested target as separate facts.

The same procedure applies to an installed-vs-locked disagreement or to a green check
that did not include the changed file. The first is an installed-state question for the
dependency owner; the second is a check-scope question for the quality owner. In both
cases this page records the observation and the boundary; it does not resolve the other
owner's mechanism.

## Trace Which Artifact Each Check Covered

A production change can be read at three artifacts, and each check reads one. The trace
is the evidence axis for every later claim in the report.

- **Source tree.** The working copy that a checkout import reads. A test or smoke check
  that imports from the checkout establishes behavior of that copy. On CPython 3.11 and
  later an import may resolve to a different copy than the one under test; the path
  mechanics are stated in `Runtime And Importability` through the ownership route.
- **Built wheel.** For the backend, frontend, and build the project uses, the archive
  that build produced from the source tree. Artifact members and selection rules are
  stated in `Artifact Contents And Selection` through the distribution route recorded in
  the ownership section.
- **Editable install.** An installed form whose import path resolves into the source
  tree, for a backend and installer that support it. The installed record and the
  backend's non-guarantees are stated by the distribution owner, and the exposure limit
  is stated in `Runtime And Importability` through the ownership route.

The worked trace is a sequence of observations, not a command recipe. A test run in the
checkout imports `acme_metrics` from `/work/acme/acme_metrics/` and passes. A wheel
named `acme_metrics-1.0.0-py3-none-any.whl` is built into `dist/`. A fresh virtual
environment installs that wheel, and importing `acme_metrics` there reports a
`site-packages` path. An editable installation into a second environment reports a
source-tree path instead. No build or install was run for this page.

Read the trace in order. The passing checkout run is a source-tree observation. The wheel
filename names an archive, and the built wheel is recorded as its own artifact. The
fresh-environment import is an installed-distribution observation in that environment,
and the editable import is a source-tree observation recorded as an editable artifact. A
failure at any step is diagnosed at the artifact where it appears: a missing module in the
wheel is an artifact observation, an import that succeeds from the checkout and fails
after installation is an installed-state observation, and a run that reports a source
path from an installed environment is an exposure observation.

Name the artifact for every check, including one that ran in the checkout and one that
ran after installation, and keep each result attached to the artifact and environment it
exercised.

## Separate The Five Validation Promises

Choose checks from the promise the change affects rather than running a universal
checklist. Each promise below is answered per artifact, so a check on one artifact does
not answer the promise for another.

- **Behavior.** Exercise the requested new outcome and representative unchanged cases,
  including failure paths the change could accidentally hide or translate. State which
  artifact produced the observation. A passing case supports its collected case and
  assertion, not every requirement.
- **Compatibility.** Exercise public imports, existing calling patterns, return and error
  behavior, and selected typed-client expectations where the project promises them.
  Record the import path and environment used, and do not extend the result to an
  untested version, platform, or consumer. The public-API promise itself is stated in
  `API Contracts And Deprecation` through the ownership route.
- **Static conformance.** Run the configured formatter, linter, and type checks for the
  changed paths when authorized and available, and record the invocation, tool version,
  and analyzed files. The selected configuration is a named input; configuration and
  scope are stated by the quality owner route.
- **Runtime support.** Report the interpreter and platform combinations actually
  exercised. A skipped, unavailable, or deferred target remains untested; report the
  declared range and the executed target separately. The distinction between declared and
  tested support is stated in `Runtime And Importability` through the ownership route.
- **State and cleanup.** Use focused failure injection where the project supports it, and
  verify observable release behavior after success and after failure. A passing happy
  path does not establish that a context manager, descriptor, lock, or temporary file was
  released. The language's cleanup and exception behavior is documented in [Python errors
  and cleanup](https://docs.python.org/3.15/tutorial/errors.html).

The artifact axis extends each promise rather than adding a sixth. A behavior claim names
the source tree or the installed distribution; a compatibility claim names the import path
and environment; a static claim names the program the checker read; a runtime-support
claim names what executed; a cleanup claim names the process whose resources were
observed. When a check cannot name its artifact, its result is a diagnostic about the
invocation, not validation of the change.

## Scope Regression Cases From Caller Surfaces

Select cases from the surfaces the change can alter, not from the files it touched. The
caller-observable surfaces are the returned value, mutated argument or object state, the
failure channel, the public import path, timing, and side effects. For each surface the
change touches, add one case that observes it and one representative unchanged case.

The selection rule is direct: a changed return value needs a value assertion; a changed
in-place mutation needs an assertion about the mutated object; a changed exception needs a
case that observes the failure channel rather than only a successful return; a changed
export or name needs an import-path case; a changed timeout or cancellation path needs a
case that observes what the caller sees; a changed file, environment entry, log record, or
handler needs an observable for that effect. Include the failure paths that are easiest to
hide: a broad `except` that turns a failure into an empty result, a translated exception
that no longer reaches the documented type, a retry that hides a first failure, and a
cleanup path that runs only on success.

Apply these containment rules:

- Add or adjust only tests directly coupled to the authorized behavior change. Use the
  project's existing framework, layout, and fixture conventions.
- Do not migrate the fixture framework, reformat the suite, add a dependency, raise a
  coverage threshold, or introduce a coverage gate to make the change appear complete.
- Do not repair an unrelated defect, a pre-existing failure, or missing test
  infrastructure found along the way. Record it and name its owner.
- Route test-only work without a production change to the test-writer operation; route a
  dependency or environment correction to the dependencies operation; route an artifact
  or installation correction to the distribution operation.
- Keep the suite's existing scope; a discovered gap in another module is not permission
  to broaden the authorized change.

The caller-contract reasoning behind these surfaces is the sibling answer page's
question. This section decides only which cases the authorized change needs.

## Keep Failure And Timing Behavior Observable

Failure and timing are caller-observable surfaces, so a validation plan that omits them
can be green while the caller meets a different outcome. The contract itself — exception
translation and cause preservation, the uncertain outcome of a timeout, the deadline
budget across the operation, and the conditions a retry requires — is stated in
[Behavior And Caller Contracts](behavior-and-caller-contracts.md#when-the-effect-happens-timeout-deadline-and-retry).
This page keeps only the validation consequences:

- A changed failure path gets a case that observes the exception and its cause at the
  caller, rather than only a successful return.
- A changed timing or retry path gets a case that observes the wait, the effect, and the
  extra call as separate caller observations.
- A check that did not exercise the failure, timeout, deadline, or retry path is reported
  as a gap; an unexercised path is not a pass.

The sibling page owns the caller contract and routes its async mechanics. This section
sets what the change's validation must observe and report, not a second statement of the
rules.

## Report Each Claim With Its Evidence

Record changed paths, the behavior the change establishes, relevant project and tool
versions, exact authorized commands and their targets, and the result of each check. For
every check, name the artifact it read: source tree, built wheel, editable install, or an
environment into which a distribution was installed. Name checks that did not run,
were skipped, were unavailable, or remain deferred, and say why.

State the evidence class for each claim: a documented mechanism, a bounded probe, or
nothing run. An illustrative example is not a probe, and a command whose output was not
captured did not become an observation. Separate failures introduced by the change from
failures that were already present, and keep the earlier evidence with the earlier
failure.

Do not claim compatibility for untested versions, platforms, or consumers. Name the
artifact each check read and the environment it used, and keep each result with the case
and artifact it exercised; no single check establishes the support matrix. When a
request asks for a claim the evidence cannot support, report the gap and the bounded next
step.

## Failure And Diagnostic Inventory

- **A green suite runs on 3.9 while metadata declares 3.11 or later.** The declaration
  and the selected interpreter disagree; report both and the untested target.
- **A checkout test passes while the installed wheel fails to import.** The two checks
  read different artifacts; the installed-state owner diagnoses the installation.
- **An editable install passes while a regular install fails.** The two results come from
  different installed forms; the distribution owner diagnoses the installed form.
- **A type or lint check is green while the changed file is absent from its analyzed
  set.** The recorded analyzed files do not include that path; the quality owner
  diagnoses why.
- **A local run passes while a dependency present in CI is absent locally.** The two
  checks observed different environments; the dependency owner resolves the difference.
- **A test pass is claimed for an untested platform.** One environment is not a test
  matrix, and the evidence does not cover that platform.
- **A failure the change introduced is reported as pre-existing, or a pre-existing
  failure is reported as new.** The report has merged two evidence states; separate them
  and keep the earlier observation with the earlier failure.
- **A check is reported without the artifact it read.** The claim has no evidence axis;
  name the source tree, wheel, installed distribution, or environment.
- **An illustrative example is reported as a probe.** No command output was captured, so
  the example is documentary, not an observation.

## Limits And Evidence

This page reports documented mechanism only: no interpreter, environment, build,
install, test, or check was run for it, and every example is illustrative.

The family scope is Python 3.11 and later, with CPython behavior rendered from the 3.15.2
documentation. PyPA packaging statements and pytest are rolling documentation; each claim
about them holds for the tool, version, and configuration the target project resolves
rather than for every release. The artifact statements identify what a check reads; wheel
members, installer behavior, and backend guarantees are stated by their owners. No
reader measurement exists for this page, and no
compatibility, security, or deployment result is implied.

The examples use fictional project names, paths, and versions and were not executed. They
show the distinction a trace or a report must preserve; they are not evidence that a
particular command, backend, or installer behaves as shown. Where a project's clues
remain unresolved after the readings above, the page supplies no rule that would settle
them by preference.

## Ownership And Routing

This page owns the change's context-and-validation decision: the seven project facts and
their separation, the reconciliation of conflicting clues, the artifact trace, the five
validation promises, the regression-scope decision, and the report's evidence rules. It
owns no test, quality, dependency, distribution, async, or caller-contract mechanism.

The seven facts route as follows:

- **Interpreter and declared support.**
  `python-project-reference -> reference/runtime-and-importability.md#interpreter-and-syspath-order`
  states interpreter and path order;
  `python-project-reference -> reference/runtime-and-importability.md#declared-support-is-a-floor-not-a-tested-target`
  states the declaration half of support.
- **Virtual environment.** Environment changes belong to `python-project-dependencies`,
  whose `Evaluation And Environment Changes` page separates declarations, interpreter
  resolution, and installation.
- **Resolved dependencies.** Already direct:
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`.
- **Tests and collection.** A green run may omit a case, and `prepend` changes what is
  importable. Collection, import-mode, and fixture mechanics belong to
  `python-project-test-writer`, whose `Collection, Isolation, And Coverage` page states
  the collection inputs and documented defaults.
- **Static checks.** Checker scope and mutation belong to `python-quality-workflow`,
  whose `Quality Scope And Mutation` page states the five roles and what each establishes.
- **Installed distribution.**
  `python-project-reference -> reference/runtime-and-importability.md#editable-install-as-an-exposure-limit`
  states the exposure limit; the installed record is a distribution-workspace question.
- **Artifact contents.** Artifact members and selection rules belong to
  `python-package-distribution`, whose `Artifact Contents And Selection` page states wheel
  members, the install scheme, and the record.

Two adjacent questions route once more:

- **Public API promise.**
  `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`.
- **Caller-observable failure and timing.** The sibling behavior page owns the contract;
  the section above keeps only the validation boundary.

A route names a reading pointer. It grants no operation, tool, edit, permission, sequence,
approval, or completion authority; the operation entrypoint still decides what may be
edited or run, and a passed check is evidence only for the artifact it examined.