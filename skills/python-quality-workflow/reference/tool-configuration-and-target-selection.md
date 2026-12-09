# Tool Configuration And Target Selection

This page answers which configuration file, rule set, target Python version, and
analysis mode a named Ruff or Pyright invocation applies, and what a proposed
tightening commits the project to. It refuses the adjacent question of what the
invocation actually analyzed, which files it read versus diagnosed, whether it wrote,
and what its exit result establishes; that question belongs to Quality Scope And
Mutation, not to configuration. It also refuses source remediation: a configuration
decision changes a tool's behavior, not the code the tool reports on.

## Ordered Inventory

1. Ruff configuration discovery and its precedence rules.
2. Target-version inference and its dependence on how configuration is supplied.
3. Rule selection, including the two documented default accounts, preview, and `ALL`.
4. The selection triple and its composition fields.
5. Fix safety as an intent label.
6. Formatter scope and its separation from lint.
7. Pyright's mode set, path selection, and configuration precedence.
8. Pyright's import environment and type-completeness measure.
9. Ruff file discovery and exit codes under shell expansion.
10. The pytest and coverage report fields this operation records.
11. The tightening procedure and its worked count case.
12. One configuration conflict that changes both the analyzed set and the rule set.

## Ruff Configuration Discovery

Ruff 0.17.3 reads configuration from `pyproject.toml`, `ruff.toml`, or `.ruff.toml`,
and all three accept an equivalent schema, with the `[tool.ruff]` prefix omitted in the
latter two. Discovery is hierarchical per analyzed file: Ruff applies the closest
configuration file in that file's directory hierarchy, resolves that file's relative
paths such as `exclude` globs and `src` against the configuration's own directory, and
ignores parent configurations. It does not merge settings across files. When several
configuration files sit in one directory, `.ruff.toml` takes precedence over
`ruff.toml`, and `ruff.toml` takes precedence over `pyproject.toml`
([configuration](https://github.com/astral-sh/ruff/blob/0.17.3/docs/configuration.md)).

Two Ruff 0.17.3 exceptions explain common configuration mismatches. A
`pyproject.toml` without a `[tool.ruff]` section is ignored during discovery, so a
project that keeps only `[tool.mypy]` or `[tool.pyright]` there has no Ruff
configuration at all. A file passed
with `--config` is used for every analyzed file, and that file's relative paths resolve
against the current working directory rather than the file's own directory.

For Ruff 0.17.3, inheritance is explicit. Without the `extend` field, no parent file
contributes settings; `extend = "../ruff.toml"` composes the named base with the
declaring file's own settings. Settings passed on the command line override every
resolved configuration file, and a dedicated flag overrides a `--config` key-value
override when both set the same option. `per-file-ignores` maps a file pattern to the
rules disabled for matching files, and `fixable`/`unfixable` decide which rules may be fixed when fixing is enabled,
not which diagnostics are reported
([settings](https://github.com/astral-sh/ruff/blob/0.17.3/docs/settings.md)). A per-file
ignore is configuration, not source, and it narrows the reported set for the
named pattern without changing another file's rule set.

## Target Version Inference

When no discovered configuration sets `target-version`, Ruff 0.17.3 falls back to the
minimum Python version compatible with `requires-python` in a `pyproject.toml` beside
the found configuration file. The inference is skipped when a configuration file is
passed directly, because that file then applies to all analyzed files. If no
configuration file is found, Ruff infers from the first ancestor `pyproject.toml`; when
no `requires-python` is available, the built-in default for 0.17.3 is `py311`
([configuration](https://github.com/astral-sh/ruff/blob/0.17.3/docs/configuration.md)).

In Ruff 0.17.3, the consequence is that identical source can be checked at two
targets in one repository. A service `pyproject.toml` declaring
`requires-python = ">=3.9"` yields `py39` inference for a discovered run, while a CI
step that passes `--config` skips inference and applies that file's `target-version`
or the built-in `py311`. Rules whose
availability or behavior depends on the target then differ, and the difference is a
configuration fact rather than a code change. Record the effective target with the run
instead of inferring it from the nearest `pyproject.toml`.

## Rule Selection And The Two Default Accounts

Ruff's rolling documentation states its default rule set two ways, and this page keeps
both visible. The rules page says Ruff enables rules from the `F`, `E`, `B`, `UP`, and
`RUF` categories by default, "as well as many more", omitting stylistic rules that
overlap with the formatter ([rules](https://docs.astral.sh/ruff/rules/)). The linter
page presents the default through a category block shown with preview enabled and
states that its first five categories compose the default rule set
([linter](https://github.com/astral-sh/ruff/blob/0.17.3/docs/linter.md)). Neither page
states which account governs a non-preview configuration, and this page does not choose
between them; a configuration that relies on "the default" is therefore not a portable
statement about the enabled rules.

The release history adds a version frame without withdrawing either wording. Before
Ruff 0.16.0 the stable default was 59 rules, restorable with
`select = ["E4", "E7", "E9", "F"]`; from 0.16.0 the stable default is 413 rules, and 18
pycodestyle and pyflakes rules, including `E401`, `E402`, and `F722`, were removed from
it. Ruff 0.15.2's preview mode had already expanded the default to 412 rules
([default rules](https://docs.astral.sh/ruff/default-rules/),
[0.16.0 release](https://astral.sh/blog/ruff-v0.16.0),
[0.15.2 notes](https://github.com/astral-sh/ruff/releases/tag/0.15.2)). Both statements
stay visible; what a run actually selected is the resolved rule list at its installed
version, not the word "default".

Preview and `ALL` are separate upgrade surfaces in Ruff 0.17.3. `preview = true` enables
unstable rules and fixes that may change without a major version; it is not implied by
selecting rules, and selecting `ALL` does not enable preview rules
([preview](https://github.com/astral-sh/ruff/blob/0.17.3/docs/preview.md)).
`select = ["ALL"]` selects every rule code in the installed version, while preview rules
remain gated by the preview flag, so an upgrade adds rules to the selected surface
without a configuration edit. Both surfaces make the effective rule set
version-dependent, which is why a report records the installed version, the explicit
selectors, and the preview state rather than a count.

## The Worked Selection Triple

The configuration below is illustrative and was not executed against a project.

```toml
[tool.ruff]
target-version = "py311"
preview = false

[tool.ruff.lint]
select = ["E", "F", "I"]
```

Read it as a selection triple: rules `["E", "F", "I"]`, target `py311`, preview
`false`. Two values are project decisions. `py311` declares the source's minimum
supported version instead of leaving it to inference or the built-in default, and `I`
adds import sorting to the `E`/`F` core. Because `select` is explicit, the triple keeps
its meaning across a Ruff upgrade; without it, the effective set is the installed
version's default, which is 413 rules in 0.17.3, and a version upgrade changes the
measurement.

Ruff 0.17.3 places composition fields beside the triple.
`extend = "../ruff.toml"` names a base configuration when a project wants shared
settings,
`[tool.ruff.lint.per-file-ignores]` narrows the selected rules for a pattern such as a
generated tree, and `fixable`/`unfixable` decide which selected rules may be fixed.
None of them changes the target or the preview state, so the triple is recorded even
when those fields are present.

## Fix Safety As An Intent Label

Ruff 0.17.3 labels each fix `safe` or `unsafe`. An unsafe fix "could lead to a change
in runtime behavior, the removal of comments, or both"; Ruff applies only safe fixes by
default, `--unsafe-fixes` opts in, and the full output always displays suggested fixes
whether or not they would be applied. Per-rule overrides through `extend-safe-fixes`
and `extend-unsafe-fixes` move individual rules between the labels, and JSON output
exposes each fix's `applicability`
([fix safety](https://github.com/astral-sh/ruff/blob/0.17.3/docs/linter.md)).

Safety is an intention to preserve behavior, not a proof that it did. The Ruff 0.17.3
documentation gives one counterexample: a fix that changes an exception's type is
labelled unsafe. The label does not cover whether the fixed code matches project
intent, whether a reviewer would accept the change, whether an unsafe fix removes a comment that carried
a contract, or whether the formatter would rewrite the result. `fixable`/`unfixable` is
a separate selection surface, because it decides which fixes are offered, not which are
safe. Not every diagnostic has a fix, so a completed fix run does not establish that
every finding was repairable.

A Ruff 0.17.3 fix writes source. Classifying a fix, or recording that a rule is
fixable, does not authorize running `--fix` under a diagnostic-only request; the write
is a source change even when the tool produces it.

## Formatter Scope

`ruff format` in 0.17.3 writes formatted files in place, while `ruff format --check`
exits non-zero when a file would change and writes nothing. The formatter is documented
as a drop-in replacement for Black that intends near-identical output and measured more
than 99.9% line identity on two large codebases, but its own documentation says it is
not intended to be used interchangeably with Black on an ongoing basis because of
conscious deviations
([formatter](https://github.com/astral-sh/ruff/blob/0.17.3/docs/formatter.md)). Treat
"Black-compatible" as a starting expectation, not a guarantee that existing Black
output is stable under `ruff format`.

The Ruff 0.17.3 formatter configuration surface is deliberately small: quote style,
indent style, line ending, and line width. The formatter does not select lint rules and
does not apply import sorting; the `I` family is a lint selection. Where a lint rule and
the formatter disagree, the documented resolution is to avoid the conflicting lint
rule. `E501` is a best-effort wrap in the formatter, so a strict line-length lint rule can still report a
line the formatter left long. A formatting pass establishes layout conformity to the
selected formatter; it does not establish rule compliance, runtime behavior, or design
quality. Formatting writes source and stays outside this page's authority.

## Pyright Modes And Configuration

Pyright 1.1.414 has four type-checking modes: `off`, `basic`, `standard`, and `strict`.
`standard` is the documented default. `strict` enables most type-checking rules, not
every possible project policy. It is also a path array: only the included paths listed
under `strict` receive strict analysis, and an included path outside that list is
analyzed in the configured mode. Per-diagnostic overrides can change a diagnostic's
severity, but in strict mode a per-rule override may only increase strictness, so the
setting is not a symmetric severity switch
([configuration](https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md)).

For Pyright 1.1.414, path selection is `include`, `exclude`, and `ignore`. `include`
defaults to the configuration file's directory and accepts `**`, `*`, and `?`
wildcards. `exclude` overrides what `include` matched, but an excluded file can still
be analyzed when a non-excluded source file imports it. `ignore` goes further and
suppresses diagnostics for a path even when it is included or reached through an
included file's transitive closure. The default excludes include `**/node_modules`,
`**/__pycache__`, `**/.*`, and `**/__editable__.*`, together with virtual environments
the tool detects; `useDefaultExcludes` defaults to true.

For Pyright 1.1.414, precedence decides which file is read. When `pyrightconfig.json`
and a `[tool.pyright]` table in `pyproject.toml` both exist, the JSON file always takes
precedence. Paths in the selected configuration, including `include`, `exclude`, and
`strict` entries, resolve relative to that configuration file. A second precedence sits
between configuration and command line: files named on the command line override the
files and directories configured in the selected file, so a CLI invocation can analyze
a different set from the configured project
([command line](https://github.com/microsoft/pyright/blob/1.1.414/docs/command-line.md)).

```json
{
  "include": ["src/reporting"],
  "exclude": ["src/reporting/generated"],
  "typeCheckingMode": "standard",
  "strict": ["src/reporting/new_rules"]
}
```

This configuration is illustrative and was not executed. It selects a source scope, a
stricter scope for one module tree, and the default mode; it does not specify a
dependency set, interpreter, platform, or import path.

## Pyright Import Environment And Type Completeness

Pyright 1.1.414 resolves imports from workspace code, extra paths, stub packages, typed
packages, typeshed, and the selected environment. A missing piece changes which imports
resolve and therefore which diagnostics appear. An editable install's runtime import
hooks cannot run inside the analyzer, so a runtime import that succeeds in the project's
environment need not resolve for Pyright. A configured virtual environment is not
mandatory when local code and stubs resolve every import, but an unresolved import
environment makes an apparent clean or noisy result hard to interpret
([import resolution](https://github.com/microsoft/pyright/blob/1.1.414/docs/import-resolution.md)).

Pyright 1.1.414's `--verifytypes` is a separate measure for an installed library that
ships `py.typed`. It reports public-symbol type completeness: public and private naming
conventions and `__all__` determine the interface denominator, and `--ignoreexternal`
changes how unknown external types are treated. It is not application annotation
coverage and not runtime API validation. A low `--verifytypes` result and a clean
application type check can both be true because they measure different objects
([typed libraries](https://github.com/microsoft/pyright/blob/1.1.414/docs/typed-libraries.md)).

The Pyright 1.1.414 command line also separates findings from failures. Pyright
1.1.414 exits 0 when no errors are reported, 1 when one or more errors are reported, 2
for a fatal error with no errors or warnings, 3 when the configuration file cannot be
read or parsed, and 4 for illegal command-line parameters. Codes 2, 3, and 4 report a failure of the run itself,
not a type finding, so a summary that maps every non-zero exit to "type errors found"
is wrong
([command line](https://github.com/microsoft/pyright/blob/1.1.414/docs/command-line.md)).

## Ruff File Discovery And Exit Codes

Configuration decides settings; discovery decides which files receive them. When Ruff
0.17.3 is passed a directory, it discovers files matching the documented default
inclusions — `*.py`, `*.pyi`, `*.ipynb`, `*.md`, and the three configuration filenames
— and applies the `exclude` and `extend-exclude` settings of each directory's
configuration. It also skips files omitted by `.gitignore` and related ignore files.
Files passed directly are always analyzed even when an exclude pattern matches them,
unless `force-exclude` is enabled. An `include` entry must match files:
`include = ["src"]` fails because it names a directory
([configuration](https://github.com/astral-sh/ruff/blob/0.17.3/docs/configuration.md)).

Ruff 0.17.3 separates a finding from a failure through its exit codes. Exit 0 means no
violations were found or fixed, exit 1 means violations were found, and exit 2 means an
invalid configuration, an invalid command-line option, or an internal error.
`--exit-zero` forces a zero exit after findings, and `--exit-non-zero-on-fix` makes a fix
write affect the exit status
([linter](https://github.com/astral-sh/ruff/blob/0.17.3/docs/linter.md)).

Shell expansion precedes the tool. Bash expands an unquoted glob word before Ruff runs,
so the argument list Ruff receives may differ from the text typed: an unmatched pattern
is left unchanged when `nullglob` is disabled, removed when it is set, and rejected
before execution when `failglob` is set
([filename expansion](https://www.gnu.org/software/bash/manual/bash.html#Filename-Expansion)).
Quoting a pattern stops the shell from expanding it, so the argument reaches Ruff as
written; pass a directory or explicit files when the intent is to let Ruff's discovery
apply the configuration's `include` and `exclude` rules. Ruff's outcome for a positional
path that matches no files is not stated in the inspected documentation, so this page
does not assert one; record the effective argument list and the selected count instead.

## Pytest And Coverage Report Scope

This operation records the measurement context of a requested test or coverage result;
it does not design cases, choose fixtures, or state a recording model. For a pytest
9.2.0 run, record the collected target set, deselections, skips, and setup failures.
Collection, import-mode, and fixture mechanics belong to the
`python-project-test-writer` operation, whose `Collection, Isolation, And Coverage`
material owns collection inputs and the documented defaults.

For coverage.py 7.17.2, record the measured source universe, whether tests are
included, report filters, exclusions, line-versus-branch mode, configured threshold and
precision, report artifact, data aggregation, and the pytest, coverage.py, and plugin
versions; when a plugin supplied an invocation override, record that plugin with the
run. A threshold is a configured gate, not proof. Coverage invocation and gate
configuration belong to the `python-project-test-writer` operation, whose
`Collection, Isolation, And Coverage` material owns coverage invocation and the
configured gate.

## Tightening An Established Configuration

A tightening is a configuration change measured against a recorded baseline, and the
comparability of the measurement is the condition on every inference drawn from it. The
baseline is the diagnostic set recorded with counts by rule, together with the installed
tool versions, the resolved configuration (the selection triple for Ruff; mode and path
selection for Pyright), the target set, and the environment. Comparability holds only
inside that tuple. One configuration element changes at a time, such as a rule family
added to `select` or a path added to `strict`, while the other members stay fixed, and
a count change is a measurement of the new configuration rather than a regression
verdict on the code. An interim carve-out takes the form of a per-file ignore, which is
configuration, not source; Ruff 0.17.3's `RUF100` reports unused suppressions, while
`--add-noqa` writes source comments and is a migration edit outside this operation. The
acceptance boundary is separate: the change is a configuration decision with its own
authorization, and no universal gate, percentage, or rule set follows from it.

An illustrative count case shows the tuple comparison, and its numbers are
hypothetical. A project on Ruff 0.17.3 records 40 findings with `select = ["E", "F"]`,
target `py311`, preview `false`, a two-directory target set, and one environment. It
changes only `select` by adding `I`; the installed version, target, preview state,
target set, and environment all stay fixed. The next run reports 63 findings. The 23 new
items are import-order diagnostics that the previous selection never requested; because
only the selection changed, the comparison is like for like, and they are not
regressions introduced by the change and not authority to edit source. The baseline is
the tuple, not the number.

The same comparison rule applies when the tool version is the deliberate change, and
the numbers here are hypothetical. A project that never set `select` and upgrades from
Ruff 0.15.x to 0.17.3 keeps its configuration, target, target set, and environment
fixed while moving from a 59-rule default to a 413-rule default, so its count is a
different measurement. The 18 rules removed from the default set at 0.16.0, `E402`
among them, can also make findings disappear without a code change. A configuration
change has the same property: for Pyright, adding a path to `strict` or raising a
diagnostic's severity changes the measurement, and the earlier baseline does not grade
the new diagnostics.

## Worked Conflict Of Two Candidate Configurations

The layout below is illustrative and was not executed; its tool statements are bounded
to Ruff 0.17.3 and Pyright 1.1.414.

```text
/work
  ruff.toml                     # [lint] select = ["E", "F"]
  services/api/
    pyproject.toml              # requires-python = ">=3.9"
                                # [tool.ruff] extend-exclude = ["generated"]
                                # [tool.ruff.lint] select = ["E", "F", "B"]
    app.py                      # B008: function call in a default argument
    generated/client.py
```

Under Ruff 0.17.3, a local run from `/work/services/api` executes `ruff check .`.
Ruff resolves the closest configuration for each file, which is
`services/api/pyproject.toml`; the rule set is `E`, `F`, and `B`; `generated` is
excluded from discovery; the `B008` finding in `app.py` is reported and the exit is 1.

Under Ruff 0.17.3, a CI run from `/work` executes
`ruff check services/api --config ruff.toml`. The passed configuration applies to all
analyzed files, so the configured rule set is `E` and `F`. Target inference from the
service's `requires-python` is skipped because the configuration was passed directly.
The root file does not exclude `generated`, so `generated/client.py` is analyzed as
well, and `B008` is not selected; the run can exit
0.

The two results differ in rule set, target, and analyzed set, and neither run is wrong.
"CI is green" is not evidence that the local finding was fixed. Record per invocation
the resolved configuration file or the passed file, the selection triple, the effective
target, the analyzed set, and the exit code. Do not reconcile the difference by editing
`app.py` or by adding an ignore to the generated tree under a diagnostic-only request.

Pyright 1.1.414 has a parallel case. If `pyrightconfig.json` sits beside a `pyproject.toml`
containing `[tool.pyright]`, editing the TOML changes nothing because the JSON file
takes precedence. Confirm which file was selected before attributing a changed result
to a settings edit.

## Failure And Diagnostic Inventory

- A rule is enabled in one run and absent in another. The resolved configuration
  differs, through the closest file or a passed `--config`, and the rule engine is not
  the explanation.
- A `[tool.ruff]` or `[tool.pyright]` edit has no effect. Either the `pyproject.toml`
  lacks `[tool.ruff]`, or `pyrightconfig.json` takes precedence over `[tool.pyright]`.
- Identical source behaves differently against a Python target. A directly passed
  configuration skipped `requires-python` inference, so the effective target differs.
- A file named directly reports while a directory run does not. Direct paths bypass
  `exclude` unless `force-exclude` is enabled.
- A formatter check reports a line-length difference while lint stays green. `E501` is
  not selected, or the formatter's best-effort wrap left the line long; the two
  surfaces disagree.
- A diagnostic count jumps after an upgrade with no code change. The default rule set
  expanded at 0.16.0 from 59 to 413 rules, or the preview state changed.
- A Pyright run fails with no diagnostics. Exit code 2, 3, or 4 reports a fatal error,
  an unreadable configuration, or illegal arguments, not a type finding.
- A generated file reports despite `exclude`. Pyright followed an import edge from a
  non-excluded file, or Ruff received the path directly.
- A clean Pyright run accompanies an unresolved import. The import environment does not
  match the run's interpreter, stubs, or extra paths.
- `--verifytypes` reports low completeness while the application type check is clean.
  The denominator is the installed library's public symbols, not the application.

## Limits And Evidence

This page reports documented mechanism for the named tool versions; no Ruff, Pyright,
pytest, or coverage command, configuration change, or project inspection was performed
for it.

Ruff statements hold for 0.17.3 unless the text names another version. The default-rule
statements are version events: 59 stable rules before 0.16.0, 413 from 0.16.0, and 412
in 0.15.2 preview. The removal list is explicit, and this page names only some of its
codes. The Ruff pages cited at a pinned tag are version-scoped; the rules, default-rules,
and release pages are rolling or publication records, not release-frozen statements.
Ruff's outcome for a positional path that matches no files is not documented in the
inspected sources, so it is not asserted here. `ALL` and `preview` are bounded by the
installed version, and a rule added in a later release enters an `ALL` selection without
a configuration edit. The shell-expansion rule is Bash's documented behavior, not a
cross-shell guarantee.

Pyright statements hold for 1.1.414 and are drawn from its repository documentation for
that version; its rendered documentation site is not claimed as inspected. The
strict-mode rule that per-rule overrides may only increase strictness, the default
excludes, and the exit-code table are version-bounded. The import-environment statement
describes resolution inputs, not a guarantee that a given project resolves.

pytest 9.2.0 and coverage.py 7.17.2 statements here are bounded to those versions and
limited to the report fields above; they state no measurement model and no threshold
rule.

No statement here crosses tools or establishes runtime behavior: a Ruff configuration
does not configure Pyright, a Pyright mode does not select Ruff rules, and neither
establishes that the other ran.

## Ownership And Routing

This page owns configuration resolution and selection for Ruff and Pyright. It does not
run a check, report an analyzed set, apply a fix, format a file, or edit source.

- Invocation, the effective analyzed set, read set versus diagnosed set, the per-tool
  write inventory, the general report field list, and the missing-file diagnosis are
  stated in
  [Quality Scope And Mutation](quality-scope-and-mutation.md#what-this-page-uses-in-order).

A finding leaves this page for its operation owner. A production-source defect exposed
by a lint, type, or format result belongs to the `python-project-writer` operation, and a
test or fixture change belongs to the `python-project-test-writer` operation. A
dependency, lock, or environment change is not incidental to quality configuration and
belongs to the `python-project-dependencies` operation.

Configuration changes for Ruff and Pyright stay with this operation and require their
own authorization; a diagnostic is evidence to report, not authority to repair the code
that produced it. These routes name owners and grant no operation, tool, edit,
permission, sequence, approval, or completion authority.
