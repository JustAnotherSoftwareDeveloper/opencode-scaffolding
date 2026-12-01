# Quality Index

This folder indexes the supporting reference for the [standalone quality workflow](../SKILL.md). Its subject is standalone Python quality work — tool configuration, scoped checks, and reporting — with source and test remediation excluded; those outcomes stay with their owners.

This page is an index only: it answers nothing, and its routes grant no operation, tool, edit, permission, sequence, approval, or completion authority.

## Route By Question

- **Which files did the check actually cover, and did the command only report?** Choose this page when the question is about an invocation and the files it reached, not about which rules or settings governed it. Read [Quality Scope And Mutation](quality-scope-and-mutation.md#establish-each-tools-target-set).
- **Which configuration, rule set, mode, or Python target governs this Ruff or Pyright invocation?** Choose this page when the question is about the file, selection, mode, or target that governs a named tool, not about the files a run reported. Read [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-configuration-discovery).

## Concern-To-Section Map

- Which files a named tool actually covered: [Establish Each Tool's Target Set](quality-scope-and-mutation.md#establish-each-tools-target-set).
- Why a changed file is absent from a green check: [Diagnose A Changed File Missing From A Green Check](quality-scope-and-mutation.md#diagnose-a-changed-file-missing-from-a-green-check).
- Whether a command reports diagnostics or writes: [Distinguish Diagnostics From Writes](quality-scope-and-mutation.md#distinguish-diagnostics-from-writes).
- What a green result over a pattern that matched no files establishes: [When A Pattern Matches No Files](quality-scope-and-mutation.md#when-a-pattern-matches-no-files).
- Which rules and Python target a Ruff invocation selects: [Rule Selection And The Two Default Accounts](tool-configuration-and-target-selection.md#rule-selection-and-the-two-default-accounts).
- Which mode and paths a Pyright invocation applies: [Pyright Modes And Configuration](tool-configuration-and-target-selection.md#pyright-modes-and-configuration).
- Which fields bound a recorded result: [Report Fields](quality-scope-and-mutation.md#report-fields) and [Pytest And Coverage Report Scope](tool-configuration-and-target-selection.md#pytest-and-coverage-report-scope).

## Applicability

Commands and results depend on the installed tool versions and the project's own invocation; the pages state version-bounded mechanism, not project commands. Verify the target project's tools, versions, working directory, configuration, and scripts before relying on a described result. A source defect, test change, dependency or environment change, or package artifact stays with the operation that owns it.
