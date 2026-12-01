# Manager Commands And Workspace Placement

This page answers what a lock, sync, install, or workspace command does for uv 0.13.5:
which of the declaration, resolution, lock, and installed layers a command reads or
writes, what makes a lock stale, and where a dependency edge belongs in a uv
workspace. It refuses the adjacent question of what a specifier, marker, extra, or
dependency group means. Those declaration meanings, and the artifact selection rules
that decide whether a resolved version is deliverable, belong to their owner pages and
are routed here rather than restated.

Commands, paths, and workspace fragments in this page are illustrative and were not
executed.

## Version Scope Read First

Every command and workspace statement below is scoped to uv 0.13.5. The version bound is
read first because the same command name can carry a different write set in another
release.

- The scope is one manager and one version. A statement here is not evidence about
  pip, Poetry, Conda, PDM, or another manager, and the page draws no cross-manager
  equivalence.
- Specification text keeps its own bound. What a version, specifier, marker, extra, or
  dependency group means is packaging-specification text, not uv 0.13.5 behavior, and
  it is stated in the reference dependency page named in the routes.
- A command's documented effect belongs to the version that documents it. If the
  project's active uv version differs from 0.13.5, a statement here is a reading
  pointer for comparison, not a prediction about that executable.

## Ordered Inventory

1. Version scope.
2. Resolution, lock, and installed state as command behavior.
3. Staleness and the lock flags.
4. uv workspace membership and dependency placement.
5. Per-command effects.
6. Preflight a requested install or lock change.
7. Two worked cases: a member edge, and a local member versus an index release.
8. Failure and diagnostic inventory.
9. Limits, evidence, and ownership routes.

## Resolution, Lock, And Installed State As Command Behavior

uv 0.13.5 documents three facts that commands can affect separately: a resolution, a
lock file that records it, and one installed environment.

- **Resolution.** The versions and dependency edges the resolver selected for the
  workspace's locked target set. `uv lock` records that selection for the whole
  workspace.
- **Lock.** The file carrying the recorded resolution. Currentness is a comparison
  between that record and the project metadata, not a comparison against the index. A
  newer release does not by itself make the lock stale.
- **Installed state.** What one environment belonging to one interpreter and platform
  contains at one moment. A sync or install changes that environment; it does not
  change the declaration.

A command can write one layer while leaving the others as they were. `uv lock` records
a resolution and does not install into an environment. `uv sync` brings one environment
to the recorded resolution. `uv run` normally performs an automatic lock and sync before
running its command, which is why a `uv run` invocation is not a read-only check unless
its lock and environment effects are separately bounded.

A sync result records the environment step. In the uv 0.13.5 default mode the same run
brings the lock up to date before it syncs, and the flags in the next section decide
which of those steps a given invocation skips.

## Staleness And The Lock Flags

uv 0.13.5 defines staleness as a comparison against the project's metadata. It is not a
check that a release exists, that a selected environment matches the lock, or that an
artifact exists for the target.

- `--locked` makes the command error instead of updating the lock. It is a lock-write
  guard: the lock is not rewritten, and a request that would need a new resolution
  fails rather than resolving.
- `--frozen` skips the up-to-date check. The lock is used as it stands, so a stale lock
  is not detected, and the absence of an error is not evidence that the lock is current.
- `--no-sync` skips the environment check. It bounds the environment step, not the lock
  step.

The three flags cover different steps and are not interchangeable labels for
"read-only". A lock guard does not by itself say what happened to an environment, and
an environment guard does not say whether the lock is current.

## uv Workspace Membership And Dependency Placement

uv 0.13.5 documents a workspace as a set of packages that share one lock file and one
resolution.

- **Membership.** The `tool.uv.workspace` table lists `members` and `exclude`, and every
  matched directory must contain a `pyproject.toml`. The workspace root is itself a
  member.
- **One lock.** `uv lock` at the root locks the whole workspace, not one member at a
  time.
- **Root and member selection.** `uv run` and `uv sync` at the root act for the
  workspace by default; `--package` targets a named member.
- **Edge placement.** A dependency edge is declared in the member's own `pyproject.toml`;
  in the worked case below, that is the package that imports the library. A
  `tool.uv.sources` entry provides the local edge with `workspace = true` or a path to the
  other member. Adding the requirement to every member does not answer which member uses
  it.
- **Source precedence.** Root `tool.uv.sources` applies to members unless the member
  provides its own entry; the member entry wins.
- **Editable members.** A sync installs the project and workspace members as editable.
  That is installed-state behavior; what evidence an editable install provides for a
  consumer is stated in the distribution page named in the routes.
- **Unsuitable case.** uv documents the shared-lock workspace model as unsuitable when
  members need conflicting requirements or separate environments. Adding a workspace
  table does not make such a repository suitable; the shared lock does not answer its
  environment-separation question.

## Per-Command Effects

A command name does not carry one write set across managers or versions. The effects
below are the ones uv 0.13.5 documents.

- **`uv lock`.** Writes the workspace's recorded resolution. It does not install into an
  environment.
- **`uv sync`.** Brings one environment to the recorded resolution and changes the
  installed distributions. Extras are not synced by default; the `dev` group is synced
  by default; exclusions take precedence.
- **`uv run`.** Performs the documented automatic lock and sync, then runs its command.
- **`uv sync --package <member>` and `uv run --package <member>`.** Direct the operation
  at a member from the workspace root.
- **`--locked`, `--frozen`, and `--no-sync`.** Bound the lock and environment steps as
  stated above.

Only the commands and flags named here have documented effects on this page. An unlisted
invocation is not guessed; its effect is read from the version that documents it.

## Preflight A Requested Install Or Lock Change

These six checks are evidence inputs for uv 0.13.5, not an authorization. Read them in
order: each check uses the answer to the one before it, and an unanswerable check stops
the preflight with the missing input named. A completed preflight describes the request; it
does not perform the request or grant permission for it.

- **Effect and authorization.** Name the requested effect the operation entrypoint would
  classify: inspection, declaration change, resolution or lock change, environment sync
  or install, source or index selection, or removal. Stop when the request names no
  effect, or when the effect the entrypoint authorized does not match the effect that
  would run.
- **Manager and version.** Record the uv version the project uses and compare it with
  the version this page states. Stop when the version is unknown, or when it differs
  from 0.13.5 and the statement has not been re-read against that version.
- **Workspace root and target.** Identify the workspace root, the `members` and `exclude`
  matches, and the root or `--package` target. Stop when a matched directory has no
  `pyproject.toml`, or when the root and target member cannot be named.
- **Lock, environment, and target state.** Read the project metadata, the lock, the
  installed environment, and the target interpreter and platform as separate facts, and
  record whether the lock is current. Stop when the target interpreter or platform is
  unspecified, or when a fact needed to separate the layers cannot be read.
- **Edge placement and source route.** For each affected dependency, read whether the
  edge sits in the root or a member, and whether a root or member `tool.uv.sources` entry
  makes it local. Stop when the affected dependency is not declared in any member, or
  when the documented unsuitable case applies.
- **Flag effects and post-action evidence.** Name which of `--locked`, `--frozen`, and
  `--no-sync` apply and which layer each one guards, then name the lock diff, installed
  state change, and authorized check that will be recorded after the effect. Stop when a
  flag's documented effect is unavailable for the version, or when the proposed evidence
  is a lock or install result offered as proof of application behavior.

## Worked Case: A Member Edge And Its Placement

Consider an illustrative workspace under uv 0.13.5 that was not executed. The root
`pyproject.toml` declares `tool.uv.workspace` with `members = ["packages/*"]`, and
`packages/app` imports a library that `packages/lib` provides. The root and the two
member directories each contain a `pyproject.toml`, so all three are members.

The edge belongs in `packages/app`'s dependency declaration, because that is the package
that imports the library. A root `tool.uv.sources` entry maps the library to the
workspace member with `workspace = true`, or the app's own source table carries that
entry. The root declaration alone decides membership; it does not decide which package
uses the library, and adding the requirement to every member would change every member's
declaration without identifying the importer.

At the root, `uv lock` records one resolution for the workspace, and `uv sync --package
app` targets the app member. The sync installs the project and workspace members as
editable. If the members need conflicting requirements or separate environments, the
documented unsuitable case applies and the shared workspace does not answer the placement
question.

## Worked Case: A Local Member Versus An Index Release

In the same illustrative workspace under uv 0.13.5, suppose `packages/app` requires the
library by name. With no `tool.uv.sources` entry for that name, the resolver selects an
index release admitted by the declaration. With a root or member entry mapping the name
to `workspace = true` or a path, the resolver selects the workspace member instead. A
member entry wins over a root entry.

The two outcomes are different resolutions for the same requirement text. Read the
recorded lock and the effective source entry rather than inferring locality from the
requirement name or version range. The lock records one resolution for the workspace; it does not
record that any member's environment was synced to that resolution.

Changing the source placement is a project change. Whether the existing lock reflects
the new placement is the currentness question, and the documented staleness comparison
is against project metadata, not against the index. With `--locked`, a command that
would need a new resolution errors instead of rewriting the lock. With `--frozen`, the
currentness check is skipped and the existing lock is used as it stands, so the command
can proceed without establishing that the lock matches the new placement. `--no-sync`
is a third question: it skips the environment check, so an environment can remain at the
prior placement.

## Failure And Diagnostic Inventory

Under uv 0.13.5, each entry is an observable outcome and the layer that explains it.

- **Lock current; target install fails.** The currentness check compares the lock
  against project metadata and passes, then the install for the target interpreter and
  platform fails. The lock is a resolution record, and the failure is at the artifact
  layer. Record the passing lock check and the install failure as two facts; neither
  corrects the other, and the passing check is not evidence that a target artifact
  exists. Artifact members and selection rules are stated in the page named in the
  routes.
- **A stale lock reported as an artifact problem.** When the currentness check fails,
  the lock no longer matches project metadata and the artifact question was not reached.
  A resolution gap and an artifact gap produce different observations.
- **`--frozen` used to make a stale lock pass.** The check was skipped, not satisfied.
  The absence of an error is not evidence that the lock is current.
- **A workspace member resolved from the index while a local member exists.** No source
  entry mapped the name to the member; a version range alone does not select a local
  edge. Read `tool.uv.sources` at the root and in the member.
- **`uv run` rewrites the lock during what was meant to be a check.** `uv run` performs
  an automatic lock and sync. A read-only currentness question needs a mode whose lock
  effect is bounded, or a separate inspection.
- **A sync succeeds and another interpreter cannot import the package.** The sync
  brought one environment to the recorded resolution. Installed state belongs to one
  interpreter and platform; another environment is a separate fact.

## Limits And Evidence

This page reports uv 0.13.5 publisher documentation only: no uv command was run for it,
and every workspace, member, path, and command line in it is illustrative.

- The command and workspace statements describe one vendor's documented project model.
  They are not evidence about pip, Poetry, Conda, PDM, or another manager, and no
  cross-manager equivalence is claimed.
- Workspace membership, source precedence, and the unsuitable case are uv's documented
  model. They are not a packaging specification, and they are not a portability promise.
- A lock format is not a portability promise. Do not infer cross-tool equivalence or
  safe concurrent writes from a shared lock format.
- A lock check, sync, or install establishes only its own layer. Nothing here proves
  application correctness, all-platform compatibility, security assurance, or a legal
  conclusion.
- The page states no specifier, marker, extra, or group semantics and no artifact
  selection rule; those are routed to their owner pages.
- The page does not decide whether a dependency belongs, authorize a declaration, lock,
  sync, install, source, or removal effect, or report completion.

## Ownership And Routing

This page owns command and workspace behavior for uv 0.13.5: the command half of the
resolution, lock, and installed-state distinction, staleness, and workspace membership
and placement. It owns no declaration semantics, artifact selection, dependency decision,
or production behavior. A route is a reading pointer and grants no operation, tool, edit,
permission, sequence, approval, or completion authority.

- A dependency's placement in an extra or a dependency group is a declaration question,
  not a command effect. The extras-versus-groups rule and its include/cycle semantics
  are stated in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#extras-published-dependency-groups-local`.
- A command does not define what a specifier or marker admits; that is a declaration
  question. Operator and marker semantics are stated in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#specifier-operator-meaning`.
- The page uses the declaration, resolved-graph, lock, and installed-state distinction
  as evidence and does not restate the layer rule. The three-state distinction is stated
  in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`.
- The artifact question is separate from this page's resolution record. Artifact members
  and selection rules are stated in
  `python-package-distribution -> reference/artifact-contents-and-selection.md#wheel-members-install-scheme-and-record`.
- A synced workspace member being editable is a workspace behavior; the evidence an
  installed or editable distribution provides is a separate question. Installed-state
  and editable-install evidence is stated in
  `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-editable-install-as-a-wheel-pointing-at-the-source-tree`.

Build and publication, production behavior, test design, and quality configuration are
separate outcomes. Nothing here authorizes a declaration edit, a resolution or lock
change, a sync or install, a source or index change, a removal, or a publication.
