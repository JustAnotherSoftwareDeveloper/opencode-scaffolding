---
name: python-project-dependencies
description: "Use when evaluating Python dependencies or changing a project's dependency declarations, lock, or environment."
selection:
  role: owner
  tags:
    actions: [evaluate dependencies, change dependencies, manage project environment]
    inputs: [Python project, dependency or environment request]
    outputs: [evidence-based decision, authorized dependency outcome report]
    topics: [Python dependencies, Python environments, dependency evaluation]
    environments: [Python application, Python service, Python package, Python library]
    constraints: [preserve manager and compatibility, authorized dependency and environment effects]
  use_when:
    - a request asks whether to add, remove, replace, or defer a Python dependency
    - a request asks to change Python dependency declarations, resolution, lock, or sync state
  not_for:
    - a request asks to change production behavior or write tests without a dependency outcome
    - a request asks only for standalone quality configuration, checks, or reports
    - a request asks to build, publish, or deploy a Python distribution
class: operation
---

# Python Dependency Decision and Change Workflow

Evaluate dependencies or make a requested dependency/environment change in a Python
project. Evaluation is read-only by default, and a change happens only within the effect
the request authorizes. Production behavior, standalone tests and quality, distribution
artifacts, publishing, and deployment remain separate outcomes.

## Scope And Exclusions

This workspace scopes its documented dependency, manager, and environment mechanics to
Python 3.11+ and CPython. Report a request for an earlier interpreter or another
implementation as out of scope rather than answering it from these pages; their
statements give documented mechanics and version-bound evidence, not executed
observations for every target.

Script authoring under `scripts/python/` is also outside project scope. Those files are
this repository's own maintenance automation, owned by the `skill-script-python-writer`
and `skill-script-python-test-writer` contracts; their CLI, test, and layout conventions
are not defaults for a target project.

## Routing Boundaries

- **Declaration semantics.** What a specifier operator, marker, extra, or dependency
  group admits, and how a declaration differs from a resolved graph, lock, and installed
  state, lives in `python-project-reference ->
  reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`;
  this workspace uses that model as decision evidence and does not restate it.
- **Production behavior.** Repairing behavior that changed after an upgrade, with the
  regression cases coupled to it, belongs to `python-project-writer`. A dependency
  decision can explain the change; it does not authorize the source edit.
- **Test-only work.** New or repaired cases for existing behavior belong to
  `python-project-test-writer`; exposing a defect in a test is not authorization to
  change production source here.
- **Standalone quality work.** Checker, lint, coverage, or other quality configuration,
  invocation, and reporting belong to `python-quality-workflow`.
- **Distribution and consumer evidence.** Building or publishing an artifact, what a
  wheel or sdist contains, and what an installed distribution exposes belong to
  `python-package-distribution`. A resolved version is not an artifact, and a sync is
  not a consumer result.

## Normalize Input

Identify the project/root, capability or environment outcome, candidate if supplied,
compatibility/target constraints, policy/evidence, requested checks, and authorized
paths/effects. Default to read-only evaluation: repository access permits neither edits,
resolution, installs, lock updates, nor sync.

Classify the requested effect as exactly one of these six categories, and treat
authorization for one as authorization for only that one:

- read-only inspection;
- declaration change;
- resolution or lock change;
- environment sync or install;
- source, index, or interpreter selection change;
- removal.

Ask if a required candidate, scope, effect, or category is materially ambiguous. Do not
invent a candidate or support matrix; unspecified validation targets remain untested. A
recommendation never authorizes the effect it recommends.

## Procedure

1. **Inspect the project without changing it.** Identify project kind, Python/platform
   promises, manager/version, requirements, groups/extras, source/index settings,
   lock/resolution files, interpreter selection, and CI lock/sync behavior. Distinguish
   declared support, selected interpreter, resolved graph, and installed environment;
   one local environment does not prove all runtime targets.
2. **Establish evidence and precedence.** Preserve existing configuration and
   compatibility first, approved local policy next, and proposed defaults only for new
   or unconfigured projects when choice is permitted. Surface conflicts. Preserve the
   manager and its conventions unless change is authorized; uv is an optional suggestion,
   not a universal requirement or superiority finding.

   Ground version-sensitive APIs, commands, and behavior in permitted target-version
   evidence. Obtain separate scoped authorization before checking current external
   primary documentation. Record exact source, applicable version, access context/date,
   and limits; hashes do not prove freshness. If evidence, access, or authorization is
   missing, name the affected detail and needed source/version, defer it as
   non-executable, and give a bounded authorized refresh handoff.
3. **Evaluate the need and candidate.** First consider the standard library, existing
   code, and approved dependencies. For a candidate or material version change, inspect:

   - API/functional fit, Python/platform compatibility, and stability;
   - maintenance/support, security response, authentic source, and known vulnerabilities;
   - direct/transitive graph, install/build needs, and target artifact availability;
   - license metadata and shipped license evidence for the graph and intended use;
     escalate legal/policy decisions to the responsible owner.

   Retain evidence links, dates, gaps, and qualifications. Popularity, activity, badges,
   and scores prompt investigation, not verdicts. Invent no release-age or vulnerability
   thresholds, license allowlists, or universal approval process. The source basis is
   not a candidate audit, legal conclusion, or comparative tool ranking.
4. **Record the decision.** Choose **no-add** when need is absent or already met;
   **add** when concrete need and evidence support the candidate within constraints and
   approvals; **replace** when a concrete issue and understood migration impacts warrant
   it; or **defer** when material evidence or an owner decision is missing. Explain why
   and, for deferral, name the next check or decision owner. A recommendation does not
   authorize removal, migration, or installation.
5. **Preflight and apply only authorized effects.** Before a requested install or lock
   change, run the six checks at [Preflight A Requested Install Or Lock
   Change](reference/manager-commands-and-workspace-placement.md#preflight-a-requested-install-or-lock-change);
   they describe the request and grant no permission. Confirm exact files/environment
   before editing, resolving, installing, updating locks, or syncing. Stop when the
   preflight cannot be answered, or when the effect you authorized does not match the
   effect that would run. Preserve runtime requirements, consumer-facing extras, and
   development groups as distinct roles; groups are not automatically distribution
   metadata. Use the manager's target-version workflow to keep declarations and
   resolution consistent. Do not hand-edit or regenerate locks, broaden constraints,
   alter indexes, or install optional groups unless in scope. Review the diff and lock
   impact; do not make incidental source, test, quality, build, or publishing changes.
6. **Validate the requested outcome.** When applicable and authorized, use the manager's
   documented non-rewriting lock-currentness check; trusting an existing lock is not
   checking it against metadata. Record the classified effect and the authorization that
   named it, the manager version, the lock-currentness result, the target interpreter and
   platform, the groups and extras involved, package installation or removal effects, and
   the exact commands, versions, context, and results. Run requested project-configured
   checks in the resolved environment on stated targets, not an invented matrix or gate.
   Distinguish stale-lock, absent, skipped, unavailable, failed, deferred, and
   inconclusive checks from passes.

## Self-Validation

- The decision follows the recorded evidence, and every actual declaration, lock, and
  environment effect matches the authorization rather than merely the recommendation.
- The classified effect matches the effect that ran, and no second category was carried
  under one authorization.
- Declaration, selected interpreter, resolved graph, lock, and installed state stay
  distinct; a result at one layer is not reported as proof of another.
- A lock or sync result is metadata and environment evidence, not proof of application
  behavior.
- Every version- and platform-bound statement names its manager, version, interpreter,
  or platform; a local environment implies no other target.
- No neighboring outcome is claimed: no production behavior, test design, quality
  result, artifact, publication, or deployment outcome.

## Expected Output

Return the no-add/add/replace/defer decision with rationale, candidate/source identity,
precedence applied, the classified effect and its authorization, unresolved risk and
approval, changed paths and environment effects (or none), the non-rewriting
lock-currentness result, and exact validation evidence naming the manager version, target
interpreter, platform, and groups/extras. State untested targets, failures, deferrals,
blockers, and bounded next steps without claiming another operation's outcome.

## Docs

- [Evaluation and environment changes](reference/evaluation-and-environment-changes.md) —
  read when the question is whether a candidate belongs, what an approval covers, or
  which declaration, lock, environment, source, or removal effect an authorization
  names; start at [Choose No-Add, Add, Replace, Or
  Defer](reference/evaluation-and-environment-changes.md#choose-no-add-add-replace-or-defer).
- [Manager commands and workspace
  placement](reference/manager-commands-and-workspace-placement.md) — read when the
  question is what a lock, sync, install, or workspace command does for the named manager
  and version, or how to preflight a requested install or lock change; start at
  [Preflight A Requested Install Or Lock
  Change](reference/manager-commands-and-workspace-placement.md#preflight-a-requested-install-or-lock-change).
- [Dependency and environment index](reference/README.md) — route by reader question and
  page boundary; a route grants no operation, tool, edit, approval, sequence, or
  completion authority.

Explicitly load `python-project-reference` or `python-package-distribution` before
reading a relevant module below. Their passive context grants no effects, policy, or
completion evidence.

- `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state` —
  declaration, resolved graph, lock, and installed state.
- `python-project-reference -> reference/runtime-and-importability.md#declared-support-is-a-floor-not-a-tested-target` —
  declared support, interpreter, and import-resolution limits.
- `python-package-distribution -> reference/artifact-contents-and-selection.md#wheel-members-install-scheme-and-record` —
  artifact members and selection rules.
- `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-installed-dist-info-record` —
  installed record and consumer evidence.
