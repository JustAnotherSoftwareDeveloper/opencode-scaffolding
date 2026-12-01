# Evaluation And Environment Changes

This page answers whether a dependency belongs in a Python project and which effects a
decision authorizes. It covers the candidate record and its per-field evidence classes,
the four outcomes, package identity, the six effect classes, and what a check, sync, or
install does not prove. It refuses the adjacent question of what a lock, sync, install,
or workspace command does for a named manager and version; that is the sibling manager
commands and workspace placement question, which this page treats as evidence and does
not restate. It evaluates no candidate, runs no command, and changes no state.

## Ordered Inventory

1. The six-field candidate record, with the evidence class each field actually has.
2. The four outcomes and the metadata-only rule that defers a decision.
3. Package identity as a set of evidence layers and its limits.
4. Declaration, interpreter, resolution, and installation as distinct authorization
   layers.
5. The six effect classes and the non-transfer of authorization between them.
6. What a lock check, sync, or install does not prove.
7. A reduced no-add record and a deferred candidate.
8. Observable failures and diagnostics.
9. Limits, evidence, and ownership routes.

## Record The Candidate Before Deciding

An evaluation begins with a capability and a constraint, not with a package's
popularity. Standard-library surfaces, existing project code, and already approved
dependencies are considered before another component. The six fields below are recorded
before the outcome, because each carries a different evidence class and a different
scope:

- **Exact distribution and version.** `name==version`, or an exact URL or commit, with
  the expected index and the owner or scope that name should route to. Evidence class:
  a publisher statement until the artifact is obtained. A floating tag is not an
  identity, and version identity is defined by PEP 440 (Final).
- **Required API or capability.** The module, attribute, command, or behavior the need
  depends on, and what the project uses if the candidate is absent. Evidence class:
  project evidence when the existing path has been inspected or exercised; otherwise a
  documented claim.
- **Declared Python and platform range.** The publisher's `Requires-Python` specifier
  and platform or ABI conditions for that version, with the page that states them.
  Evidence class: installer-facing metadata, not a tested target.
- **Install path.** Index wheel, source distribution, version control, or local path,
  and the manager and version that would fetch or build it. Evidence class:
  install-path evidence once the artifact form for the target is identified; a
  documented wheel does not prove a wheel exists for that interpreter, platform, and
  ABI.
- **Maintenance, security, and license evidence for that version.** Release history and
  support statements for the named version, a published security policy or response
  channel where one exists, known vulnerabilities relevant to the version and use, the
  declared license expression and shipped license files, the relevant transitive
  components, and the intended use. Evidence class: publisher or registry statement. A
  recent release, a badge, a clean known-issue check, or a scanner match is not proof of
  suitability, security, or policy approval.
- **Authorized project check.** The exact check, target interpreter, platform, and
  configuration that would exercise the need, when such an effect is authorized.
  Evidence class: project evidence only when the check actually ran. "None authorized"
  is a recorded value, not a gap to be filled by inference.

The fields are not interchangeable. A publisher statement identifies what to
investigate; install-path evidence identifies what the selected manager would obtain for
the target; project evidence records what a check actually exercised. A record that
holds only the first two supports a documentation-level conclusion, not a compatibility
result.

## Choose No-Add, Add, Replace, Or Defer

The decision is one of four outcomes, and each states the evidence class it rests on.
A conclusion drawn from publisher metadata alone is not a compatibility finding for the
project.

- **No-add.** Existing project code, a standard-library surface, or an already approved
  dependency covers the need. Name the capability that covers it. Rests on project
  evidence; without that evidence the outcome is defer, not a favorable comparison.
  Adding a component anyway moves an existing responsibility and changes the resolved
  graph for no evidenced gain.
- **Add.** A concrete need and the candidate record support the component within known
  constraints. State the declaration the change would touch, the install path, the
  manager and version that would obtain it, and the authorized target check. Rests on
  documented claims, install-path evidence, and project evidence. Without the last
  class, the metadata-only rule applies.
- **Replace.** An evidenced shortfall or defect in the current component, together with
  an understood migration impact, justifies the change. The impact includes the
  declaration, the lock, the installed environment, and the consumer effects of running
  two versions during a transition. Rests on project evidence of the defect plus
  candidate evidence. A replacement decision does not authorize the removal that ends
  the transition.
- **Defer.** Material evidence or an owner's decision is missing. Name the smallest next
  authorized check or the owner decision that would resolve the gap. A candidate whose
  needed API is documented but whose target behavior and install path are unchecked is
  deferred; it is never recorded as supported or incompatible. Nothing is installed
  speculatively while the gap is open.

A no-add that names the covering capability needs no candidate audit; add and replace
need the candidate's graph and an authorized target check. When the only evidence in the
record is publisher metadata, a resolution record, or a lock, the outcome is defer, with
the missing target check named. Those are not an authorized target check, and none of them
establishes that the candidate works on the target. This page uses the distinction among
declaration, resolved graph, lock, and installed state as a decision boundary and does not
restate it.

## Check Package Identity And Its Limits

Identity is a set of evidence layers, not a name comparison. A familiar name is not a
check, and a record that cannot attribute a publisher states a limitation rather than an
identity. The evidence is read in this order:

1. **Exact candidate.** The distribution name, the exact version, the expected index, and
   the owner or scope the name should route to. Version identity and ordering are defined
   by PEP 440 (Final). A local version label (`+label`) is a local identifier; the public
   index must not allow one, so it never substitutes for an index identity.
2. **Release record for that version.** The index metadata for the exact version states
   the declared Python floor, the declared dependencies, and the license expression. It
   is a publisher statement, and it does not establish that an artifact for the target
   exists or that the API works there.
3. **Archive, not tree.** Identity is carried by the artifact's bytes. An extracted
   tree, a checkout, or an installed directory is none of the archive. A recorded digest
   is compared with the artifact at the artifact layer. This is a property of the PyPA
   wheel and sdist specifications (rolling text, read 2026-11-16), not of a file observed
   here. The source tree cannot answer an archive question.
4. **Expected-owner evidence, kept separate.** A matching digest establishes consistency
   between the record and the bytes, not who published them. Publisher-supplied names,
   maintainer fields, and repository links are claims; the expected owner and release
   process are separate evidence.
5. **Installed record at its own layer.** An installed `.dist-info` record lists what one
   environment installed. It is not published provenance and it is not the archive. The
   record is specification text read on 2026-11-16, not an observation of a particular
   environment.

These limits travel with the method: consistency is not authenticity; a version string
is not an artifact; a checkout or installed tree is not the archive; and no signature,
attestation, or publication check was performed for this page. A clean identity record
does not exclude unknown transitive components or a compromised release process.

## Separate Declarations, Interpreter, Resolution, And Installation

These are four authorization layers, not four names for one state. A declaration check,
an interpreter selection, a resolution or lock change, and an installation into an
environment answer different questions, and evidence taken at one layer does not transfer
to another. This page uses the distinction to bound authorization and does not restate the mechanism,
including why a lock's content is not an installed environment. A green sync does not
establish a fresh lock.

The environment is the installed layer where a sync or install writes. Its contents
describe one interpreter and platform at one moment; they establish neither the
declaration that produced it nor a resolution for another target. Which command reads or
produces which state, and what staleness means for the named manager and version, is the
sibling manager commands and workspace placement question, which this page treats as
evidence and does not answer.

## Classify The Requested Effect

Evaluation is read-only unless a concrete effect is authorized. Classify the requested
effect before proposing it, because the six classes below do not share one write set.
Authorization for one class is not authorization for another.

1. **Read-only inspection.** Reading the declaration, index metadata, lock, or installed
   state without rewriting any of them. It establishes only what was read. Whether a
   named invocation is truly non-writing is a command question for the manager and
   version, not a property of the label "check".
2. **Declaration change.** Adding, removing, or modifying a requirement, extra, or group
   in the project declaration. A recommendation to add or replace is not this
   authorization, and this class does not by itself rewrite a lock or an environment.
3. **Resolution or lock change.** Rewriting the recorded resolution for the locked target
   set. It changes a resolution record, not an installed environment.
4. **Environment sync or install.** Creating, removing, or linking installed
   distributions in one environment. It changes installed state, not the declaration or
   the lock.
5. **Source, index, or interpreter selection change.** Changing where requirements
   resolve from or which interpreter the environment belongs to, possibly without
   touching the declaration. It is not a lock change and not an install.
6. **Removal.** Removing a component's declaration and, through it, its resolved and
   installed presence. A replace decision describes a transition; it does not authorize
   the removal that completes it.

Approval to inspect does not authorize resolution. A recommendation to add does not
authorize a declaration edit. A declaration edit does not authorize a lock rewrite or a
sync, and a sync does not authorize a source, index, or interpreter change. An add or
replace decision does not authorize a removal. Before an authorized change, the record
names the project, the manager and version, the target interpreter and platform, the
source or index, the extras or groups involved, and the files or environment that may
change. Afterward it records what actually changed.

## What A Lock Check, Sync, Or Install Does Not Prove

For the project's manager and version, following the documented model read on 2026-11-16,
each of these establishes only its own scope:

- A lock-currentness check establishes whether the lock matches what that check compares.
  It does not establish a fresh resolution for another target, an artifact for that
  target, or that the project works. Whether a named invocation rewrites the lock, and
  what makes a lock stale, is the sibling manager question.
- A sync brings one environment to the selected resolution and can install or remove
  distributions. It does not prove that the lock was current, that another interpreter
  or platform would install, or that the environment's contents match a published
  archive.
- An install establishes one environment's installed state for one target. It does not
  establish application correctness, all-platform compatibility, security assurance, or
  a legal conclusion, and a successful install is not an API test.
- A check run after any of these proves only the check's scope, target, and
  configuration. A passing result on one platform does not establish another.

## Worked Records

### A Reduced No-Add Record

This record is illustrative and was not executed. A service already declares a client
and has a tested project-owned `fetch_json` wrapper; the request is to consider a second
HTTP client for one synchronous HTTPS JSON lookup.

- **Exact distribution and version.** The second client, named by the request; no release
  selected and no index artifact obtained. Evidence: request only.
- **Required API.** One synchronous HTTPS JSON lookup through the existing
  outbound-request boundary. Evidence: project code.
- **Declared range.** The project's existing Python and platform range, unchanged.
  Evidence: project declaration.
- **Install path.** Not chosen; no wheel, source distribution, version-control source, or
  local path was fetched.
- **Maintenance, security, and license.** Not audited for a candidate release, because no
  release was selected.
- **Authorized check.** The existing wrapper's tests already exercise the request,
  failure reporting, and explicit timeout. Evidence: project tests.

The outcome is no-add, because the existing declared client and the wrapper cover the
need. A second client adds a maintenance and configuration path without an unmet
requirement. The effects are none: declaration, lock, interpreter selection, and
environment stay unchanged. The record is reopened when an interface or workload need
cannot be met at the current boundary; a new evaluation then names a release and a target
check rather than reusing this decision. The decision is a project-fit result, not a
security, license, or comparative performance verdict about either client.

### A Deferred Candidate With Publisher Metadata Only

This case is illustrative and was not executed. A candidate's metadata documents the
needed API and a `Requires-Python` floor, and the index entry claims a wheel for the
version. Only the publisher's metadata was read: no artifact for the target interpreter
and platform was identified, and no authorized check ran.

The outcome is defer. The documented API and floor identify what to investigate; they do
not establish that the candidate works on the target interpreter, platform, and
configuration. The next evidence is one authorized check, or an owner decision if no
check is available. Neither "supported" nor "incompatible" is recorded, and no install
occurs.

## Failure And Diagnostic Inventory

Each entry is an observable outcome and the layer it belongs to.

- **Only publisher metadata is in the record and the outcome reads "add".** A documented
  claim has been treated as project evidence. The outcome is defer until an authorized
  check exists or an owner decision names the evidence.
- **The candidate's declared floor excludes the target interpreter.** The floor is
  installer-facing metadata. Record defer or no-add for that target rather than a general
  incompatibility finding about the package.
- **A required API is documented and the target check fails.** The failure is project
  evidence for that interpreter, platform, and configuration; it does not establish
  failure elsewhere.
- **A lock check passes while the authorized installed-state observation fails.** The
  check's scope was the lock, not the environment. The two results do not correct each
  other, and neither is proof of the other layer.
- **An install succeeds and the project check fails.** Install evidence is one target's
  installed state, not application correctness.
- **A matching digest is presented as proof of publisher identity.** Consistency between
  a record and the bytes is not authenticity; expected-owner evidence is a separate
  field.
- **An installed `.dist-info` record is presented as an archive or provenance record.**
  The record describes one environment's installation. The archive question is separate
  and belongs to the distribution pages.
- **A local version label appears in a candidate identity intended for publication.** The
  label is local, the public index must not accept it, and it is not an index identity.
- **A declared requirement is read as a compatibility result.** A declaration is decision
  input; it does not establish that the target check passed.

## Limits And Evidence

This page reports documented mechanism only: no candidate was resolved, installed,
built, imported, or checked, and no declaration, lock, or environment was changed for it;
every package, version, and environment in it is illustrative.

- The `Requires-Python` statement is PyPA Core Metadata (rolling text, read 2026-11-16).
  The page states no per-installer enforcement, because installers may consult the field.
  The mechanism is on the distribution metadata page named in the routes.
- The resolution, lock, and sync statements describe uv's documented project model as
  inspected on 2026-11-16. They are not evidence about pip, Poetry, Conda, or another
  manager, and no cross-manager equivalence is claimed.
- The artifact statements are specification-level. No build or install was performed, and
  no artifact or environment was inspected, so no archive membership is asserted.
- The installed-record statement is specification text (rolling, read 2026-11-16). The
  record's contents and the uninstall gate are stated on the installed-state page, not
  here.
- No manager is recommended, no migration policy is set, and no security, license,
  compatibility, or legal conclusion is drawn. A scanner match is not approval, and a
  clean known-issue check cannot exclude unknown problems.
- This page does not state declaration syntax, manager command behavior, artifact
  mechanics, installed-record details, or production behavior. It routes each and grants
  no operation, tool, edit, permission, sequence, approval, or completion authority.

## Ownership And Routing

This page owns the dependency decision and the authorization boundary: the candidate
record, the four outcomes, identity evidence, the six effect classes, and the limits on
what an environment change proves. It owns no declaration syntax, no artifact or
installed-record mechanism, no manager command behavior, and no production behavior. A
route is a reading pointer and grants no operation, tool, edit, permission, sequence,
approval, or completion authority.

- Operator and marker semantics are stated in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#specifier-operator-meaning`.
- The three-state distinction is stated in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`.
- What `Requires-Python` does and does not carry is stated in
  `python-package-distribution -> reference/metadata-and-declared-surface.md#requires-python`.
- Artifact members and selection rules are stated in
  `python-package-distribution -> reference/artifact-contents-and-selection.md#wheel-members-install-scheme-and-record`.
- Installed-state and editable-install evidence is stated in
  `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-installed-dist-info-record`.
- Command and workspace behavior for the named manager and version is the sibling manager
  commands and workspace placement question in this workspace. This page states no
  command effect and offers no substitute route.

Build and publication, production behavior, test design, and quality configuration are
separate outcomes. Nothing here authorizes a declaration edit, a resolution or lock
change, a sync or install, a source or index change, a removal, or a publication.
