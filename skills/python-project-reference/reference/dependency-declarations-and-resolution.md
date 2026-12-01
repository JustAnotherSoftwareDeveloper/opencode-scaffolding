# Dependency Declarations And Resolution

This page answers what a Python dependency declaration means and what the artifacts around
it record: how a version is identified and ordered, what each specifier operator admits,
how one requirement is assembled from a name, extras, a version limit, and markers, and
why a declaration, a resolved graph, a lock file, and an installed environment are four
different facts. It refuses the adjacent question of what a manager command does to those
layers; lock and sync behavior, the staleness comparison, and workspace membership belong
to the dependencies workspace and appear here only as a routed consequence.

## What This Page Covers

1. Version identity and ordering.
2. Specifier operator meaning and pre-release exclusion.
3. Requirement anatomy: name, extras, version limit, markers.
4. Extras as published metadata and dependency groups as local declarations.
5. Declaration, resolved graph, lock, and installed state as four facts.
6. Resolution versus artifact availability, as a routed consequence.

## Version Identity And Ordering

The PyPA [version-specifiers specification](https://packaging.python.org/en/latest/specifications/version-specifiers/)
(rolling text; inspected 2026-11-16) defines a version as an optional epoch, a release
segment, and optional pre-release, post-release, development, and local segments. Ordering
compares the epoch first, then the release segment as an integer tuple with a shorter
segment zero-padded, so `1.7` and `1.7.0` name the same release and `1!1.0` outranks
`2.0`. Within one release the permitted suffixes order `.devN`, `aN`, `bN`, `rcN`, no
suffix, `.postN`; `c` sorts as `rc`. Local labels compare segment by segment, with a
numeric segment greater than a lexicographic one.

Two bounds belong to those rules. Ordering is specified for well-formed identifiers only:
the same specification records that `c` and `rc` with the same number may be ambiguous,
and a tool may reject the pair instead of ordering it. A local label is also a private
build marker rather than a publication channel: upstream projects are told not to use
one, and the public index must not accept it. Local labels take part in ordering but are
ignored by ordinary specifier matching, where only literal-equality comparison sees them.

## Specifier Operator Meaning

In the same PyPA version-specifiers specification (rolling; inspected 2026-11-16), a
specifier is a comma-separated set of clauses read as a logical AND. The clauses are not
interchangeable, and the per-operator exclusions are where most misreadings start.

`~=` is a compatible release: `~=2.2` is approximately `>=2.2, ==2.*`, so it admits
`2.9` and refuses `3.0`; `~=2.2.1` admits `2.2.x` and refuses `2.3`; and a one-segment
version such as `~=2` is invalid. `==` is exact match after zero padding, so `==1.7`
matches `1.7.0`, while a trailing `.*` asks for prefix matching. The specification
strongly discourages `==` for published dependencies while treating it as the tool for
repeatable application deployment, so the operator chosen records which job the file is
doing. `!=` inverts matching, including the wildcard form.

The ordered comparisons carry narrower exclusions than their spelling suggests. `>` must
not admit a post-release of the named version unless that version is itself a
post-release, while it does admit later releases, so `>1.7` admits `1.7.1` and refuses
`1.7.0.post1`; `<` must not admit a pre-release of the named version unless the named
version is a pre-release; and both exclude local versions. `===` compares the literal
string and normalises nothing, which is why the specification heavily discourages it.

Pre-releases, including developmental releases, are implicitly excluded from every
specifier unless a pre-release is already present on the system, explicitly requested, or
the only available version that satisfies the specifier. That is default resolver
behavior rather than a prohibition: the same specification section (rolling; inspected
2026-11-16) says tools may warn and should let the user change the policy. Post-releases
and final releases are not excluded by that rule.

## Requirement Anatomy: Name, Extras, Limit, Markers

The PyPA [dependency-specifiers specification](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)
(rolling; inspected 2026-11-16) defines one dependency as a distribution name, optional
extras, a version limit or a direct URL reference, and an optional environment marker, as
in `acme-client[http2]>=2.2,<3; python_version >= "3.11"`. The language draws its border
at one dependency: which dependencies a project should declare, and when each applies, is
a higher-level decision the syntax does not make.

- **Extras expand one distribution.** Requesting an extra adds that distribution's
  optional dependencies and unions them with its own requirements; an extra may compose
  another extra by referring to the project's own name.
- **A marker is a condition, not a version rule.** It evaluates to true or false for one
  deployment environment, and a false marker means the dependency should be ignored in
  that environment. The same requirement can therefore apply on one interpreter or
  platform and not on another.
- **Marker fields differ by carrier.** Published metadata uses the `extra` field to make
  an optional dependency conditional on the requested extra. The `extras` and
  `dependency_groups` fields are lock-file carriers: publishing tools should reject them,
  while locking tools may use them.

## Extras Published, Dependency Groups Local

Two declaration tables carry requirements to different destinations, and the PyPA
[`pyproject.toml`](https://packaging.python.org/en/latest/specifications/pyproject-toml/)
and [dependency-groups](https://packaging.python.org/en/latest/specifications/dependency-groups/)
specifications (rolling text; inspected 2026-11-16) separate them.

An extra is published metadata. Each key in `[project.optional-dependencies]` becomes a
`Provides-Extra` value, and each requirement under it becomes a `Requires-Dist` entry
whose marker clause checks the extra, so the dependency is considered only when that
extra is requested.

A dependency group is local. The dependency-groups specification (same rolling text,
inspected 2026-11-16) says groups are not included in any built distribution, and build
backends must not carry group data as package metadata: neither an sdist's `PKG-INFO` nor
a wheel's `METADATA` has a referenceable group field. "Not published" describes the
metadata interface, not the archive: the `[dependency-groups]` table can still travel
inside an sdist's `pyproject.toml`, where it serves local tooling and does not become a
consumer requirement.

```toml
[project]
name = "acme-service"
version = "1.0.0"
dependencies = ["acme-http>=2.2,<3"]

[project.optional-dependencies]
postgres = ["acme-postgres>=3"]

[dependency-groups]
test = ["pytest>=8"]
lint = ["ruff>=0.6"]
dev = [{include-group = "test"}, {include-group = "lint"}]
```

The extra appears in built metadata as `Provides-Extra: postgres` plus a `Requires-Dist`
entry conditional on it; the `dev` group leaves no such field and cannot be requested from
an installed distribution. The fragment is illustrative, uses names that promise no
compatibility, and was not built.

Group contents carry their own specified validation (same specification, inspected
2026-11-16). Keys are arbitrary user-defined names, normalised before comparison, and
duplicate names after normalisation should error. Values may be requirement strings,
`{include-group = "name"}` tables, or a mix; an include expands in place without
deduplication, and a cycle is forbidden and should error. Tools should error on
unrecognised data but should not eagerly validate every group, so an unused broken group
fails only when used; that guidance is SHOULD-level, and a stricter linter conforms. The
specification does not forbid an extra and a group sharing a name, advises against the
collision, and lets a tool treat it as an error.

## Declaration, Resolved Graph, Lock, Installed State

Four facts answer different questions, and no one of them proves the next.

- **Declaration.** The `pyproject.toml` text governed by the pyproject specification
  (rolling; inspected 2026-11-16): requirement strings, specifier sets, markers, extras,
  and groups. It records intent and constraints. It selects no version, and a range that
  admits a version is not a resolution.
- **Resolved graph.** The versions and edges a resolver selected for a target set. uv's
  [resolution documentation](https://docs.astral.sh/uv/concepts/resolution/) (rolling;
  inspected 2026-11-16) describes universal resolution, which merges project dependencies,
  extras, and dependency groups into one resolution that is portable across platforms,
  architectures, and Python versions. Two consequences are easy to miss: an incompatibility
  inside an unselected extra or group can still fail resolution, and a declared conflict
  permits separate resolutions but forbids installing both selections together. Because
  one resolution covers several targets, an entry may be conditional on markers, so
  reading one environment out of the lock is an inference rather than an observation.
- **Lock.** The manager's recorded resolution in a manager-specific file carrying that
  format's own version. It records what one manager resolved for its locked target set. It
  does not record what any environment contains, and whether it is current is a separate
  question.
- **Installed state.** What one environment, belonging to one interpreter and platform,
  contains at one moment. It can lack a locked distribution, carry a different version, or
  include packages no declaration names. It establishes neither resolution for another
  target nor the content of an artifact.

Whether a lock is current, what a command does about it, and which workspace members a
command covers are command behavior for a named manager and version, stated in the
dependencies workspace rather than here.

Resolution also stops short of delivery. A resolver finding compatible version metadata
does not establish that a compatible wheel exists for the target interpreter, platform,
and architecture, or that a source distribution builds there. Artifact members and
selection rules are stated in the distribution workspace rather than here.

## Worked Case: A Lock Admits A Version The Environment Lacks

Suppose a project declares `acme-http>=2.2,<3`, its `uv.lock` records `acme-http 2.5.0`,
and the selected `.venv` contains no `acme-http` at all. Read each fact separately:

- The declaration admits every release from 2.2 up to but excluding 3.0. It does not name
  2.5.0.
- The lock records 2.5.0 as the resolution for its target set. It does not record that any
  environment was ever brought to that resolution.
- The environment has nothing to report for the package. Its emptiness is not evidence
  that resolution failed.

A Python 3.11+ interpreter in that environment raises `ModuleNotFoundError` on import,
which is an observation about the installed layer only. Widening the range does not
install anything, and deleting the lock does not install anything either; both actions
change a different fact from the one the failure names.

The contrast sharpens the separation. If the environment instead carried `acme-http
2.2.3`, the lock and the installed distribution would disagree while each stayed
internally consistent. Whether that disagreement means the lock is out of date is the
command question this page routes rather than answers; whether 2.2.3 was resolved is
answered by the lock, and whether it is importable is answered by neither.

## Failures And Diagnostics

Each entry is an observable under the specification text cited above (rolling; inspected
2026-11-16) and the fact it locates.

- **A required package fails to import while the declaration looks satisfied.** The
  failure is installed state; whether the lock names the package is a separate fact from
  whether the range admits it.
- **The lock records one version and the environment reports another.** The two facts
  disagree, and neither corrects the other; currency is a command question.
- **No candidate satisfies a specifier although a newer pre-release exists.** The
  pre-release default excluded it; an explicit request or a changed policy is a deliberate
  act, not a specifier edit.
- **`~=2` is rejected as an invalid specifier.** Compatible release needs a multi-segment
  prefix.
- **`>1.7` refuses `1.7.0.post1`.** Ordered comparison excludes a post-release of the
  named version; this is specified behavior, not a missing release.
- **A requirement is ignored on one platform and applied on another.** A false marker
  removed it in that environment; the declaration still applies elsewhere.
- **A group include reports a cycle.** Includes expand in place, cycles are forbidden, and
  no deduplication is performed.
- **An extra and a group share a name.** The specification permits the pair, advises
  against it, and lets a tool reject it.
- **Resolution succeeds but installing the target fails.** The missing piece is an
  artifact for that target, routed to the distribution workspace, not a version range.

## Limits And Evidence

This page reports documented mechanism only: no resolver, lock, sync, build, or install
was run for it, and every version string, requirement, and environment in it is
illustrative.

- The packaging statements come from rolling PyPA specification pages inspected on
  2026-11-16. A later text can change a clause, and the bounds stated above still apply:
  ordering is specified for well-formed identifiers only, and several rules are
  SHOULD-level.
- The resolution statements describe uv's documented project model as inspected on
  2026-11-16. They are not evidence about pip, Poetry, Conda, or another resolver, and no
  cross-manager equivalence is claimed.
- Version ordering is written for tools that process distribution metadata. It ranks
  versions; it does not rank candidates for a project or predict a resolver's choice among
  matching releases beyond the specification's stated preference.
- Pre-release exclusion and group validation are defaults with stated exceptions, not
  absolute rules; an implementation may warn, validate more strictly, or expose a policy
  switch.
- A declaration's admission is not a resolution, a lock's content is not an installed
  environment, and an installed environment is not a compatibility result. Nothing here
  promises that a version, platform, or consumer works.
- This page does not evaluate a candidate, recommend a manager, authorize a lock or
  environment change, or state a command effect.

## Ownership And Routing

This page interprets declaration semantics and the layer distinction. It does not resolve,
lock, sync, install, build, evaluate a candidate, or promise compatibility. A route is a
reading pointer and grants no operation, tool, edit, sequence, approval, or completion
authority.

- Command behavior for lock, sync, staleness, and workspace membership is stated in
  `python-project-dependencies -> reference/manager-commands-and-workspace-placement.md#resolution-lock-and-installed-state-as-command-behavior`,
  the `Manager Commands And Workspace Placement` question.
- Artifact members and selection rules, including whether a resolved version has a usable
  artifact for a target, are stated in `python-package-distribution -> reference/artifact-contents-and-selection.md#wheel-members-install-scheme-and-record`,
  the `Artifact Contents And Selection` question.
