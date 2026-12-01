# Python Project Layers

This page answers one question: when an observation about a Python project
arrives, which layer does it belong to, and which owner page resolves it? It
refuses the adjacent mechanism question — what a lock, artifact, import, check,
or measurement does internally — because each of those belongs to the page named
in the inventory. It also refuses the outcome question, which is whether a
request belongs to dependency work, production change, test-only work,
standalone quality work, or distribution work.

## Ordered Inventory

The eleven layers are ordered from the project's declaration to the data its
runtime handles. Each entry states the observation that identifies the layer,
the layer it is most often confused with, and the one route that resolves the
mechanism. Every entry reaches its owner page directly.

1. **Declaration.** The observation is a `pyproject.toml` table that names the
   project, a dependency, a supported Python floor, or an entry point. It is
   confused with resolution and lock, because a declared value and a resolved
   value are different objects, and with the artifact, because a declaration and
   an archive member are different objects. Route:
   `python-package-distribution -> reference/metadata-and-declared-surface.md#requires-python`, bounded by the
   PyPA declaration text inspected 2026-11-16.

2. **Resolution and lock.** The observation is a lockfile that records concrete
   versions for a target, or a resolver report naming that target. It is
   confused with declaration, because a lock is not a declared range, and with
   installed environment, because a lock is not a statement about one
   environment. Route:
   `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`,
   bounded by the uv 0.13.5 project model inspected 2026-11-16.

3. **Installed environment.** The observation is a `.dist-info` directory beside
   an importable package, a `direct_url.json`, or a console script in a named
   environment. It is confused with resolution and lock, because an environment
   is a state and not a graph, and with the artifact, because an installed
   record is not archive membership. Route:
   `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-installed-dist-info-record`,
   bounded by the installed-record specification inspected 2026-11-16.

4. **Artifact.** The observation is a wheel or sdist file and its member list,
   or a build report that names one. It is confused with installed environment,
   because an archive is not an install, and with import and layout, because a
   member exists whether or not an interpreter reaches it. Route:
   `python-package-distribution -> reference/artifact-contents-and-selection.md#wheel-members-install-scheme-and-record`,
   bounded by the wheel and sdist specification statements inspected
   2026-11-16.

5. **Import and layout.** The observation is `module.__file__` or
   `package.__path__` as an interpreter reports them, or an import that succeeds
   only from the repository root. It is confused with installed environment,
   because the object an import names need not be the installed content, and
   with the artifact, because importability is not membership. Route:
   `python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`,
   within the Python 3.11+ scope rendered as CPython 3.15.2, with the 3.11.18
   branch consulted where a boundary differs.

6. **Checker.** The observation is a `ruff check`, `mypy`, or `pyright` exit
   status and diagnostic list, together with the configuration and target that
   produced it. It is confused with test collection, because a checked file and
   a collected test are different sets, and with measurement, because a
   diagnostic is not a percentage. Route:
   `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`,
   bounded by Ruff 0.17.3, Pyright 1.1.414, and mypy documentation rolling on
   2026-11-16.

7. **Test collection.** The observation is a collected node-ID list, a
   collection error before any test body runs, or a module imported twice or not
   at all under one invocation. It is confused with checker, because collection
   is not a check, and with measurement, because a collected item is not a
   measured line. Route: `python-project-test-writer -> reference/collection-isolation-and-coverage.md#collection-inputs-and-the-documented-defaults`,
   bounded by the pytest 9.2.0 collection and import-mode documentation
   inspected 2026-11-16.

8. **Measurement.** The observation is a coverage report carrying its mode and
   execution core, or a percentage that moves without a production edit. It is
   confused with test collection, because a percentage answers a different
   question from a collected-item count, and with checker, because a diagnostic
   count and an execution percentage are different results. Route:
   `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`,
   bounded by coverage.py 7.17.2 and pytest 9.2.0, with statement-versus-branch
   mode and the execution core inside the bound.

9. **Runtime and concurrency.** The observation is a task still pending at
   shutdown, a `CancelledError` reaching a caller, or a thread-and-loop trace. It
   is confused with observability, because a log record is a report about an
   event and not the event, and with measurement, because execution recording is
   a different observation from task lifetime. Route:
   `python-project-reference -> reference/async-tasks-and-cancellation.md#taskgroup-as-a-lifetime-bound-and-failure-aggregator`,
   within the Python 3.11+ scope rendered as CPython 3.15.2, with the 3.11.18
   branch differences stated on that page.

10. **Observability.** The observation is a log record, a handler chain, a
    duplicate line, a missing field, or a failed `dictConfig`. It is confused
    with runtime, because a record is not the event it describes, and with
    configuration and data, because logging configuration is a separate
    configuration subject. Route:
    `python-project-reference -> reference/logging-and-records.md#hierarchy-and-effective-level`,
    bounded by the CPython 3.11+ `logging` documentation inspected as 3.15.2.

11. **Configuration and data.** The observation is a value read from
    `os.environ`, a parsed TOML mapping, a serialized document, or a redacted
    field in one output. It is confused with declaration, because a parsed
    mapping is not a project declaration, and with observability, because one
    output's redaction is not a statement about another output route. Route:
    `python-project-reference -> reference/configuration-secrets-and-data-boundaries.md#the-environment-mapping-captured-once-exported-on-mutation`,
    within the Python 3.11+ scope rendered as CPython 3.15.2, with the 3.11.18
    branch difference appearing in that page's TOML section.

## Extras And Groups As An Ownership Consequence

A dependency group is local to the project; an extra is published. That is the
whole distinction a planning reader needs, and it is an ownership consequence
rather than a mechanism: a group observed in a development environment says
nothing about the installed artifact's requirements, and an extra named in a
requirement is not a group. The rule, its include and cycle semantics, and the
worked case are stated in
`python-project-reference -> reference/dependency-declarations-and-resolution.md#extras-published-dependency-groups-local`,
against the PyPA dependency-group and metadata specifications inspected
2026-11-16. This page states the consequence only.

## Worked Case: Five Clues In One Tree

The tree contains `pyproject.toml`, `uv.lock`, `src/pkg/`, and two green results:
`uv run pytest` and `ruff check`. Each clue places the project at one layer; none
of them proves a neighbouring layer.

- **`pyproject.toml`** establishes the declaration layer: the project has a
  declared name and dependency set. It does not establish resolution,
  installation, or delivery. A question about what the declaration contains goes
  to the distribution metadata page named in entry 1.
- **`uv.lock`** establishes the resolution-and-lock layer: the project has a
  recorded resolution for some target. It does not establish that the lock is
  current against `pyproject.toml`; currentness is a command question for the
  dependencies owner, and the layer distinction is the reference page's.
- **`src/pkg/`** establishes the import-and-layout layer: the checkout has one
  src-layout package. It does not establish that an archive contains it or that
  a test run imported it.
- **Green `uv run pytest`** establishes a pass at the test layer. The extent of
  that pass — which cases were collected, which assertions ran, and what was
  measured — is the test and measurement owners' bound, not a fact this
  observation carries.
- **Green `ruff check`** establishes a result at the checker layer. It does not
  establish a type-check result, a test result, or coverage; the extent of the
  check is the quality owner's bound.

Three facts would change this reading, and each belongs to an owner: whether the
lock is current against the declaration, which rules and target the linter
resolved, and which copy of `pkg` the tests imported. Until those are answered,
the five clues are consistent with several states of the project.

## Ordered Read: The Checkout Works And The Installed Package Does Not

Read five owner pages in this order. Each step eliminates one layer before the
next is worth asking, and the mechanism stays on the page named; the entry
number points to that layer's route in the inventory above.

1. **Artifact membership** — entry 4,
   `reference/artifact-contents-and-selection.md`: is the failing module or
   script a member of the installed archive? If it is absent, no later layer can
   supply it. Wheel and sdist statements are specification-level, inspected
   2026-11-16; no build was performed.
2. **Declared metadata and entry points** — entry 1,
   `reference/metadata-and-declared-surface.md`: does the installed distribution
   declare the name, version, and entry point being invoked? If the invocation
   names a surface the metadata does not declare, the import layer is not the
   question. PyPA metadata text, inspected 2026-11-16.
3. **Installed state** — entry 3,
   `reference/installed-state-and-consumer-evidence.md`: is this a regular
   install, an editable or linked install, or a record pointing at the source
   tree? A checkout observation and a consumer observation are not
   interchangeable. Installed-record specification, inspected 2026-11-16;
   editable-install evidence is stated on that page.
4. **Import and layout** — entry 5,
   `reference/runtime-and-importability.md`: which copy does the running
   interpreter resolve, is the package regular or namespace, and did the package
   initializer run? CPython 3.15.2 rendering in a Python 3.11+ scope.
5. **Command and environment placement** — the dependencies owner's
   `reference/manager-commands-and-workspace-placement.md`: did the install
   target the environment whose script directory is on `PATH`, and in a
   workspace, the member the consumer invokes? uv 0.13.5 documented project
   model, inspected 2026-11-16.

The order is a routing order, not a causal claim. Step 1 rules out the archive,
step 2 the declared surface, step 3 the install mode, step 4 the import
resolution, and step 5 the environment the command reached.

## Failure And Diagnostic Inventory

- **A lock is present and `uv run` works, but a second environment cannot import
  the package.** The observation belongs to the installed-environment layer, not
  the lock layer; a lock result cannot answer it. Read installed state first,
  then import.
- **`ruff check` is green and a type checker still reports.** These are
  checker-layer results from different programs; neither converts into the
  other. The checker configuration owner separates the selected sets.
- **A coverage percentage falls after a test file moves and no production file
  changes.** The observation is a measurement-layer observation; the collected
  set and the measured set are separate questions. Use the measurement owner for
  the number and the test owner for the move.
- **A dependency group is installed in CI and the artifact's consumer lacks the
  package.** The group is local to the project and the extra is the published
  surface. This is an ownership question for the dependency page, not an install
  failure.
- **A console command runs from the repository and fails after a clean install.**
  The declaration layer is satisfied and the installed layer is not; read
  metadata and entry points, then installed state.
- **One event appears as two log records.** The duplicate belongs to the
  observability layer. A runtime observation does not explain output routing.
- **A cancelled call returns and the side effect appears later.** The observation
  belongs to the runtime and concurrency layer. A log line that reports the
  effect is observability evidence about the report, not about lifetime.
- **`os.environ` contains a key and the application rejects the value.** Presence,
  text type, and validation are configuration-layer facts; the declaration layer
  does not validate environment text.

## Bounds By Layer Group

- **Specification and manager group — declaration, resolution and lock,
  artifact, installed environment.** PyPA specification text is rolling and was
  inspected 2026-11-16; the uv statements describe uv 0.13.5's documented
  project model. The wheel, sdist, metadata, and installed-record statements are
  specification requirements, not observations of a built or installed artifact,
  and no manager other than uv is covered.
- **CPython group — import and layout, runtime and concurrency, observability,
  configuration and data.** The pages are a CPython 3.15.2 rendering inside a
  Python 3.11+ scope, with the 3.11.18 branch consulted where a boundary differs.
  The 3.11 introduction markers for `TaskGroup`, `uncancel`, and `tomllib` are
  the branch facts the owner pages state.
- **Tool group — checker, test collection, measurement.** Ruff statements hold
  for 0.17.3, Pyright for 1.1.414, pytest for 9.2.0, and coverage.py for 7.17.2;
  mypy statements are rolling as inspected 2026-11-16. Mode is part of each
  bound: `--strict` versus `strict`, statement versus branch coverage, and the
  execution core are the modes those pages bound.

## Limits And Evidence

This page reports documented mechanism only: no resolver, build, install,
import, check, test run, or measurement was performed for it, and its examples
are illustrative.

Two disagreements stay with their owners and are not reconciled here: the two
documented accounts of Ruff's default rule set, which the quality pages date
rather than merge, and the editable-install expectation, where the packaging
statement and the backend's stated position describe different obligations. A
reader who needs either side's rule goes to the named owner page.

The page names layers and owners. It does not establish that a project is
correct, that a check covered a change, or that a distribution is usable, and it
selects no project policy. The distinctions are planning context, not completion
evidence.

## Ownership And Routing

This page owns layer identity and confusion. It states which layer an observation
belongs to and which page resolves the mechanism; it states no mechanism itself.
A page that needs the distinction reproduces one sentence — "Which layer an
observation belongs to is stated in Python Project Layers" — and routes here.

The eleven entries above carry the one route for each layer, and the
extras-versus-groups section carries that consequence's owner route. The
adjacent outcome question is answered by [Outcome Boundaries](outcome-boundaries.md),
which owns the outcome roster and the evidence-class bounds.

Every route above is one hop to an owner page. No route passes through a second
answer page, and no route targets a retired path. A route is navigation only: it
carries no operation, tool, edit, permission, sequence, approval, or completion
authority, and it does not load another skill transitively.
