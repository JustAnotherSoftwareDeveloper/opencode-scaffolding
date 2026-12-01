---
name: python-quality-workflow
description: "Use when configuring Python quality tools or running scoped quality checks and reporting results without source or test remediation."
selection:
  role: owner
  tags:
    actions: [configure quality tools, run scoped checks, report quality results]
    inputs: [Python project configuration, scoped quality request]
    outputs: [quality configuration, scoped check report]
    topics: [Ruff, Pyright, pytest, coverage]
    environments: [Python application, Python service, Python package, Python library]
    constraints: [preserve project settings, no source or test remediation]
  use_when:
    - a request asks for standalone Python quality configuration or scoped checks/reports
  not_for:
    - a request asks to change production behavior or edit tests, fixtures, or helpers
    - a request asks only for general Python source conventions
    - a request concerns the repository's scripts/python/ automation workflow
class: operation
---

# Scoped Quality Workflow

Configure Python quality tools or run scoped checks and report their results. This
operation owns the configuration, invocation, effects, and report for those tools; its
documented mechanism covers Python 3.11+ and does not extend to earlier interpreters.
Never remediate production source, tests, fixtures, or helpers, even in a mixed request;
those changes require their own operation and authorization.

## Normalize Input

Identify the project and interpreter target, the quality outcome, the configured tools,
the invocation a wrapper, task runner, or CI job actually runs, paths, policy context,
report audience, and authorized effects. Ask which tool the project configures instead
of inferring it from a filename. A request that names one tool authorizes neither every
tool nor a write. Separate a diagnostic-only request from a configuration-changing
request: each needs its own authorization, and repository access grants neither. Ask
when scope, tool, or permission is materially ambiguous. Isolate the independently
authorized quality part of a mixed request.

Keep `scripts/python/` procedures, pinned versions, wrappers, and settings local to that
workflow: they govern this repository's own script automation, not a target project, and
they are neither project defaults nor evidence for a project quality decision.

## Procedure

1. **Establish the effective analyzed set per tool.** Start from the invocation
   actually run, its working directory, and the resolved configuration. Establish each
   requested tool's analyzed or collected set from the tool's documented probe or
   configuration evidence, and record the probe or evidence used. Do not carry one
   tool's set into another tool's report. For how each tool establishes its target set
   and which documented probe exposes it, read
   [Quality Scope And Mutation](reference/quality-scope-and-mutation.md#establish-each-tools-target-set).

2. **Record the selection that governs the run.** For each Ruff invocation, record the
   selection triple: selected rules, effective target version, and preview state. For
   Pyright, record the effective mode and its included, excluded, and strict paths.
   Record the composition fields beside the triple, including Ruff `extend`, per-file
   ignores, and `fixable` or `unfixable`, with the configuration file each value comes
   from. Apply no family-wide rule set, target, mode, or threshold as a default.
   Preserve the project's existing tool, configuration, and compatibility unless the
   request authorizes a change, and surface a conflict instead of migrating it silently.
   For how configuration resolution and precedence choose the governing values, read
   [Tool Configuration And Target Selection](reference/tool-configuration-and-target-selection.md#ordered-inventory).

3. **Gate every effect against the per-tool write inventory.** Default to a
   diagnostic-only run. Before running, enumerate the writes the invocation can
   produce:

   - Ruff: its cache, source rewrites from `--fix` or `ruff format`, and suppression
     comments from `--add-noqa`.
   - Pyright: a report file only when a destination was requested.
   - pytest: caches and plugin artifacts, plus the code and fixtures the run executes.
   - coverage: `.coverage` data and any report artifact.

   Require the exact destination and a separate authorization for any creation or
   overwrite; a diagnostic-only request authorizes none of them. Give a proposed fix
   Ruff's safe or unsafe fix-safety label, and treat the label as intent rather than
   authorization or proof. For how Ruff classifies fix safety, read
   [Tool Configuration And Target Selection](reference/tool-configuration-and-target-selection.md#fix-safety-as-an-intent-label).
   Stop an autofix, formatting, suppression-generation, source-writing, dependency,
   lock, or unrelated CI or script change and name the authorization or owner it needs.
   For an authorized configuration change, review the diff and validate the edited
   setting with the installed tool before reporting it.

4. **Pin the version-sensitive dimensions.** Record the installed version of each tool
   and plugin, or an explicit unknown. Record the Ruff rules, the effective target
   version and whether inference or a passed configuration produced it, the preview
   state, and whether the result depends on the installed version's default rule set;
   the Pyright mode and the configuration file that took precedence; the fix-safety
   label of any proposed fix; and coverage line or branch mode, threshold, precision,
   combining, and plugin versions. If the resolved configuration, installed versions, or
   target-project documentation cannot establish a version-sensitive detail, name the
   affected behavior, the version boundary, the command that would settle it, and what
   remains unestablished until that command runs. Defer the detail as non-executable
   rather than filling it from an example.

5. **Record the invocation and split the read set from the diagnosed set.** Capture the
   exact command, the effective argument list after shell expansion, the working
   directory, the resolved configuration files, and each tool's read set and diagnosed
   set whenever they differ. Record the analyzed or collected count, the result
   categories, write status and destinations, and any coverage context. For the report
   field list, read
   [Quality Scope And Mutation](reference/quality-scope-and-mutation.md#report-fields).
   If a scope-relevant value remains unverified, say so instead of inferring it from a
   clean result.

6. **Separate results and bound the conclusion.** Keep tool or configuration errors,
   reported diagnostics, and test failures distinct from skips, unavailable commands,
   deferred checks, and inconclusive work. Compare counts or trends only within the same
   tool version, configuration, target set, paths, environment, and suppressions, or
   disclose the difference. If the analyzed, collected, or measured set is empty, report
   the effective arguments, the zero count, and the observed no-match behavior, or state
   the gap; a green exit over an empty set is not a pass over the intended source. A
   green result speaks only for the configured program and the diagnosed set; read
   `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`
   for what a green checker exit records. For coverage, report the measured universe and
   mode, and do not treat a percentage as a defect rate or as comparable across modes;
   read
   `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`
   for what the number counts and for the branch and import-time qualifications behind a
   percentage.

## Self-Validation

- The diff and command effects contain no source or test remediation, unauthorized
  write, dependency or lock change, or unrelated CI or script change.
- Every reported check has a non-empty, intended analyzed or collected set. Report a
  clean result over an empty or unintended target set as a scope gap, not as a pass.
- Every conclusion stays within the recorded tool, version, configuration, analyzed or
  diagnosed set, and coverage context; it implies no unrun check, compatibility,
  security, artifact, or policy approval.

## Expected Output

Return requested configuration changes, if any, and a scoped report for each check. Name
the tool and version, or an explicit unknown; the resolved configuration (Ruff selection
triple, Pyright mode and paths, or coverage settings); the analyzed or collected set and
the probe or evidence that established it; the exact invocation and effective arguments;
the read set and diagnosed set when they differ; separated results; write status and
every destination; and coverage context when applicable. State empty or unintended sets,
failures, evidence gaps, any blocker, and a bounded next step. Route source, test,
dependency, or artifact remediation to its owner operation rather than performing it.

## Docs

- [Quality index](reference/README.md) — start here to choose between the
  invocation-and-effects question and the configuration-and-selection question; it
  carries every reader question, page boundary, and applicability limit.
- [Quality scope and mutation](reference/quality-scope-and-mutation.md) — read when you
  must establish which files a check actually covered, why a changed file is absent from
  a green run, whether a command reports or writes, or what a pass may conclude.
- [Tool configuration and target selection](reference/tool-configuration-and-target-selection.md) —
  read when the question is which rule set, mode, configuration file, or target
  expansion a specific Ruff or Pyright invocation applies, or what a proposed tightening
  commits the project to.

Explicitly load the named documentation skill before reading a relevant module below.
References supply passive context, not project commands, permissions, or completion
evidence.

- `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program` —
  what a green checker exit records and what it leaves unchecked.
- `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports` —
  what a passing run and a coverage percentage establish.
- `python-source-style-guide -> reference/python-source-style-guide.md#method-and-decision-order` —
  only for a requested source-conventions outcome, not every formatter or style-rule
  request.

A route names an owner and grants no operation, tool, edit, permission, sequence,
approval, or completion authority.