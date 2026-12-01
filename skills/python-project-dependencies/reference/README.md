# Dependency And Environment Reference

This index routes two reader questions about a Python project's dependencies and the
environment changes a decision can authorize. The [dependencies
entrypoint](../SKILL.md) owns the procedure, input normalization, authorization,
validation, and reporting; the two answer pages carry the rules, bounds, worked cases,
and evidence limits for the questions below.

## Route By Question

- **Does a candidate dependency belong, and what does an approval cover?** Clue: the
  request weighs a candidate against a concrete need, selects no-add, add, replace, or
  defer, or asks which declaration, lock, environment, source, or removal effect an
  authorization covers.
  [Evaluation And Environment Changes § Choose No-Add, Add, Replace, Or
  Defer](evaluation-and-environment-changes.md#choose-no-add-add-replace-or-defer)
- **For the named manager and version, what does a lock, sync, install, or workspace
  command do, and where does a dependency edge belong?** Clue: the request turns on a
  recorded command effect, a staleness rule, a lock flag, workspace membership, or
  root-versus-member placement rather than on whether the dependency is justified.
  [Manager Commands And Workspace Placement § Resolution, Lock, And Installed State As
  Command Behavior](manager-commands-and-workspace-placement.md#resolution-lock-and-installed-state-as-command-behavior)

## Keep Evidence Layers Distinct

Declaration, selected interpreter, resolved graph, lock, and installed state are
separate evidence layers, and a result in one does not prove another. A declaration is
not a resolution, a lock is not an installed environment, and a selected interpreter is
not a tested target. Each question is answered from its own layer.

## Read-Only Limit

Evaluation is read-only unless the request explicitly authorizes a concrete change.
Reading a declaration, a lock, or an environment establishes only what was read. A
recommendation does not authorize a declaration edit, a resolution or lock change, a
sync or install, a source or index change, or a removal.

## Applicability

The workspace covers dependency decisions and the authorized declaration, lock,
environment, source, or index changes that follow from them in a Python project. It does
not own declaration semantics, artifact production or publication, production behavior,
test design, or standalone quality configuration.

## Limits

A manager or command statement holds only for the manager and version named beside it;
another manager or release is a separate reading. Each answer page states its own
evidence class, and a claim holds only for the version, mode, configuration, and
evidence type it names. No page here recommends a manager, sets migration or retirement
policy, or concludes application correctness, security, license, or cross-platform
compatibility from a lock, sync, or install.

## Boundaries

This index is a routing surface only. It answers nothing and states no mechanism. Every
route is a reading pointer; it grants no operation, tool, edit, permission, sequence,
approval, or completion authority.
