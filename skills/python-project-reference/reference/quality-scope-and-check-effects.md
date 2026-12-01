# Quality Scope And Check Effects

This page answers what a green Ruff or Pyright exit records and what it leaves
unchecked. It refuses the adjacent question of which tool, rule set, target version, or
configuration to select, and how to invoke it; that question belongs to the quality
operation, not to a passive reference. The page interprets results. It does not run a
check, choose a configuration, or authorize a repair.

## Ordered Inventory

1. A green exit records a result about the invocation's selected program, not about the
   repository.
2. A checked scope, which is the check target, is not the same object as the effective
   diagnosed set.
3. A read set is not the same object as a diagnosed set.
4. Strict analysis is path-scoped, so a path outside the strict selection is not
   strictly checked.
5. Unannotated bodies, `Any`, and unresolved imports leave regions that a green type
   check does not cover.
6. `py.typed` is a recursive, shipped obligation on the distributing package.
7. A suppression removes diagnostics from the surface without changing behavior.
8. Annotation silence at run time is a consequence of the checker bound.
9. The combined bound is stated as an inference, not a quotation.

## A Green Exit And The Selected Program

For Ruff 0.17.3 and Pyright 1.1.414, a green exit establishes one negative result: the
invocation's selected program completed and reported no diagnostic that its
configuration asked it to report on the set it analyzed. It does not establish that a
changed file was in that set, that a rule outside the selection is satisfied, that an
unannotated body was checked, that an `Any` boundary was typed, that a suppressed
diagnostic is absent, that a package ships or honors its typed marker, or that the code
behaves correctly at run time.

Ruff 0.17.3 and Pyright 1.1.414 are different programs with different diagnostic
surfaces, so a green result from one is not a result from the other. For Ruff 0.17.3,
the green result is evidence about the selected lint rules and the files the invocation
read. A rule outside the selected surface can be violated while the run stays green,
and a file outside the read set is not examined at all. Which rules are selected, and
which target version those rules assume, are configuration facts that a report must
record; they are stated in the quality operation ([Ruff linter 0.17.3](https://github.com/astral-sh/ruff/blob/0.17.3/docs/linter.md)).

For Pyright 1.1.414, the green result is evidence about the analyzed program in the
mode in force. A mode name is not a summary of the program: the `include` and `exclude`
selection, import resolution, and suppression settings each change what is analyzed or
reported. A green result in one mode therefore does not establish a result in another
mode, and it does not establish that every file in the repository was read ([Pyright
configuration 1.1.414](https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md)).

## Check Target, Read Set, And Diagnosed Set

### Checked Scope And Effective Scope

For each tool on this page, the checked scope is the set of files or modules the
invocation selects for analysis; it is the check target. The effective scope is the set
on which the tool can actually produce a diagnostic after imports and suppressions are
resolved. The two are not the same object. A target can name a directory while a file
outside that directory is read to resolve an import, and a file can be read while its
diagnostics are suppressed. The report field that records the target, and the probe
that exposes the read set, belong to the quality operation; this page states only the
distinction.

For either tool, an empty read set is not evidence about the intended source. An
invocation that selects no files establishes nothing about the files the project meant
to check. The no-files-matched rule and its report fields are stated in the quality
operation.

### Read Set And Diagnosed Set

Pyright 1.1.414 can read a file for type information and still produce no diagnostic
for it: an imported module may be analyzed while its own diagnostics are excluded or
suppressed. The read set is therefore at least the configured roots plus imported
files, while the diagnosed set is the read set minus the paths whose diagnostics are
excluded or suppressed. A clean run speaks for the diagnosed set, not for the read set
and not for the repository. The selection and suppression settings that produce the
two sets, and their precedence, are configuration mechanics stated in the quality
operation ([Pyright configuration
1.1.414](https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md), [import
resolution](https://github.com/microsoft/pyright/blob/1.1.414/docs/import-resolution.md)).

Ruff 0.17.3 has the same distinction at the level of this page: a path that the
invocation does not read is not diagnosed, even if it would violate a selected rule.
Ruff's discovery, include, exclude, and direct-file rules are configuration and
invocation mechanics stated in the quality operation; this page does not restate them.

Pyright 1.1.414 can read a file to resolve an import that Ruff 0.17.3 never reads, and
a file outside both read sets is unexamined by both. The sets are per tool and per
invocation. A clean result from one tool or one invocation does not transfer to another
target.

## Strict Analysis And Unannotated Regions

### Mypy's `--strict` Is A Flag Subset

The `--strict` evidence in this section comes from mypy's command-line documentation
as of 2026-11-16. `--strict` enables a defined subset of optional error-checking
flags; the exact subset may change between versions, it does not include every optional
check (`--warn-unreachable` is documented as outside it), and it does not take
precedence over flags passed explicitly. Code checked without that flag does not
receive the subset, so a strict pass is a statement about the code and mode that ran,
not about the project ([mypy command line](https://mypy.readthedocs.io/en/stable/command_line.html)).

### Pyright Strict Coverage Is Path-Scoped

A green Pyright 1.1.414 run does not establish that strict rules applied to every
included path, because strict analysis is path-scoped; the result speaks only for the
paths actually analyzed under the modes in force. Which paths receive strict analysis
is a configuration fact stated in the quality operation ([Pyright configuration
1.1.414](https://github.com/microsoft/pyright/blob/1.1.414/docs/configuration.md), [gradual adoption](https://github.com/microsoft/pyright/blob/1.1.414/docs/getting-started.md)).

### Unannotated Bodies

mypy's documentation as of 2026-11-16 states that its default does not type-check the
bodies of functions without annotations; it treats their parameters and return as
`Any`, so even blatant type errors can pass silently. `--check-untyped-defs` changes
that behavior, and `--disallow-untyped-defs` is a separate flag. The following fragment
is illustrative and was not executed: under the default, the body is unchecked, and a
green run is compatible with the `int`-plus-`str` failure at run time. ([mypy command
line](https://mypy.readthedocs.io/en/stable/command_line.html), [common
issues](https://mypy.readthedocs.io/en/stable/common_issues.html)).

```python
def total(items):
    return sum(items) + "0"
```

### `Any` And Unresolved Imports

In mypy's model as of 2026-11-16, an `Any` value, whether written explicitly or
inferred from an unannotated boundary, propagates through attribute access; a wrong
operation on it can therefore produce no checker diagnostic. A green run that depends
on `Any` at the boundary is evidence about the typed region, not about the values that
cross the boundary ([mypy common issues](https://mypy.readthedocs.io/en/stable/common_issues.html)).
This is documented for mypy; the page does not transfer the claim to Pyright's own
diagnostics for unknown or partially typed values.

In the same documentation, under mypy's `--ignore-missing-imports` mode, a module that
cannot be found is silently replaced with `Any`, and the checker continues with an
untyped boundary. A green run in that mode does not establish that the imported code
was checked, or that the names used from it exist. The page does not generalize this to
a run that reports the missing import as a diagnostic ([mypy common
issues](https://mypy.readthedocs.io/en/stable/common_issues.html)).

## The `py.typed` Obligation

PEP 561 (Final, 2017) and the current typing specification require a package that
advertises typed support to include a `py.typed` marker. The obligation is recursive: a
marker in a top-level package states that all its subpackages support type checking as
well, so one top-level marker is a claim about the whole tree, not a per-module
opt-in. For a namespace package, the markers belong in the submodules ([PEP
561](https://peps.python.org/pep-0561/), [typing
specification](https://typing.python.org/en/latest/spec/distributing.html)).

The obligation is on the distribution, not only on the source tree. The marker must be
shipped inside the package, alongside `__init__.py`, and it must be present in the
built artifact the consumer installs; a marker that exists only in the checkout does
not travel to the consumer. A stub-only distribution instead uses the `-stubs` package
naming and does not need the marker; a partial stub package declares `partial`. The
marker states that typed support is advertised. It does not establish that every
checker honors it identically, that annotations are complete, or that annotated values
hold at run time ([PEP 561](https://peps.python.org/pep-0561/), [typing
specification](https://typing.python.org/en/latest/spec/distributing.html)).

## Suppression Scope

A suppression removes a diagnostic from the surface; it does not change the value or
the behavior that produced the diagnostic. In mypy's documentation as of 2026-11-16, a
`# type: ignore` at the top of a module, before any statements including imports or
docstrings, ignores the entire contents of the module; a `# type: ignore` on a line
covers that line. A top-level `# mypy: ignore-errors` ignores errors for the file, and
a top-level `# mypy: disable-error-code="..."` suppresses only the named error codes.
The per-code form is a separate mechanism from a blanket ignore, and it is not the same
scope ([mypy common issues](https://mypy.readthedocs.io/en/stable/common_issues.html),
[mypy configuration](https://mypy.readthedocs.io/en/stable/config_file.html)).

For mypy, the module-wide form is the coverage bound that matters for a green result:
a green type check can be green while the module contains a type error that the
top-of-module comment removed from the diagnostic surface. A line-level ignore is
narrower, and an ignore on an import creates an implicit `Any` only when no stub
information exists. The documentation provides a `warn_unused_ignores` option to report
unused ignores; whether a stale suppression is visible therefore depends on that mode.
These statements are mypy documentation and do not describe Pyright's comment handling;
do not transfer them to Pyright ([mypy common
issues](https://mypy.readthedocs.io/en/stable/common_issues.html), [mypy
configuration](https://mypy.readthedocs.io/en/stable/config_file.html)).

## Annotation Silence As A Routed Consequence

In the Python 3.11+ scope, an annotation is a static contract, and the runtime does not
enforce it; a green type check therefore says nothing about whether the annotated value
satisfies the annotation when the code runs. Per-construct run-time gaps and typing
constructs are stated in the source-style workspace.

## The Combined Bound Is An Inference

The combined bound is an inference, not a quotation: a clean static check is bounded
jointly by selection, annotation coverage, and run-time silence. The inference supports
a claim only about the diagnostics the selected program was configured to report. It
does not support a claim that the program is type-correct, that every file was
examined, or that annotated values hold at run time. The inference is version-specific
because the strict subset can change between tool versions.

## Worked Case: The Generated File Named Directly

A project's routine Ruff 0.17.3 check covers a directory and returns green. The same
generated client module is then named directly to a second Ruff 0.17.3 check, and the
second run reports a violation in that file. The difference diagnoses the analyzed
sets, not the rule set: the file was outside the first invocation's read set and inside
the second invocation's read set. It does not show that the project's exclusion pattern
is broken, that the file is clean, or that the second invocation read the rest of the
project. It also does not show that the first run was wrong; it shows that the first
result was about a different target. The target-selection and configuration rules that
produce the two read sets are stated in the quality operation ([Ruff configuration
0.17.3](https://github.com/astral-sh/ruff/blob/0.17.3/docs/configuration.md)).

## Failure And Diagnostic Inventory

- A file is edited repeatedly but never appears in a diagnostic, while naming it
  directly produces one. The file is outside the directory-scoped read set; the
  result is a target-selection gap, not a rule verdict.
- A green mypy run accompanies a blatant type error inside an unannotated function.
  The default did not check the body; the mode, not the code, explains the green.
- A green type check accompanies a wrong attribute access on an `Any` value or on a
  module imported under `--ignore-missing-imports`. The boundary is untyped; the green
  result stops at it.
- A green Pyright run accompanies a diagnostic that appears only under strict analysis.
  The path was not in the strict selection; strict coverage is path-scoped.
- A module produces no type diagnostics after a top-of-module `# type: ignore`. The
  whole module left the diagnostic surface; the suppression, not the code, explains
  the silence.
- A package's source is annotated but a consumer's checker treats it as untyped. The
  built distribution did not ship `py.typed`; the source tree alone does not carry the
  obligation.
- A green run follows a new suppression. The diagnostic was removed, not the defect; a
  suppression is compatible with a green result.

## Limits And Evidence

This page reports documented mechanism only: vendor and specification documentation at
the versions named in each section, with no check, probe, build, or project inspection
performed for this page. The Ruff statements hold for 0.17.3, the Pyright statements
for 1.1.414, and the mypy statements for the documentation available on 2026-11-16;
those mypy statements are rolling. PEP 561 is Final (2017), and the typing
specification is maintained text. The family scope is Python 3.11+, and no claim here
depends on a specific CPython documentation branch.

The mypy flag model is not evidence about Pyright's strict mode or comment handling;
the two tools document different mechanisms, and the page keeps them separate. The
`--strict` subset may change between mypy versions, so a flag list from one version is
not a durable rule. The combined-bound conclusion is an inference, not a quotation, and
it measures no project. A result from a different tool version, mode, target set, or
configuration can differ.

## Ownership And Routing

This page interprets only. It does not run a check, select or configure a tool,
authorize a fix, or report completion.

- Ruff and Pyright configuration resolution, target inference, rule selection, and
  invocation are stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#ruff-configuration-discovery`,
  the `Tool Configuration And Target Selection` question.
- Per-construct runtime gaps and typing constructs are stated at
  `python-source-style-guide -> reference/annotations-and-typing-idioms.md#per-construct-gaps`, the
  `Annotations And Typing Idioms` question.
- A diagnostic that requires a source change belongs to the production-change
  operation; this page does not authorize the repair.

These routes are reading pointers. Each grants no operation, tool, edit, permission,
sequence, approval, or completion authority.
