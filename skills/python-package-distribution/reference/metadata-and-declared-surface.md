# Metadata And Declared Surface

This page answers which declarations reach a consumer and where each one is recorded. It
covers the four specified `pyproject.toml` tables, the static-or-dynamic metadata opt-in,
the build-system keys, the project tables that map to entry-point groups, the entry-point
record and its installed wrapper, the published-extra interface, `Requires-Python`, and
the delivered `py.typed` marker. It refuses the sibling questions of what a build emits
and what an installed distribution records: wheel and sdist members, build roles,
package-data selection, and the installed record belong to the distribution's artifact and
installed-state questions. This page states the declaration and member-level contract; it
does not turn a declaration into a build result or a consumer observation.

## Ordered Inventory

1. The four specified tables and the meaning of an absent `[project]` table.
2. Static and dynamic metadata, the four backend errors, and append-only extension.
3. `[build-system].requires` and `build-backend`.
4. The three project tables that map to entry-point groups, and the ambiguity error.
5. The entry-point record, the installed wrapper, and the return-code rule.
6. Extras as published metadata and dependency groups as local declarations.
7. `Requires-Python` as installer-facing metadata.
8. `py.typed` as a delivered file, with its marker obligation routed.
9. The release-policy boundary.
10. A worked CLI fragment, the failure inventory, and the limits.

## The Four Specified Tables And The Absent Project Table

The PyPA `pyproject.toml` specification (rolling `/en/latest/` text, read 2026-11-16)
says four tables are currently specified: `[build-system]`, `[project]`,
`[dependency-groups]`, and `[tool]`. It also calls other tables reserved for future use,
so the set is open-ended rather than a closed vocabulary. Only `[project]` holds the
standardized distribution metadata.

- `[build-system]` declares the build requirements and the backend interface.
- `[project]` carries standardized distribution metadata: identity, version, supported
  Python, runtime requirements, optional features, and entry points.
- `[dependency-groups]` carries local dependency groups, which are not part of the
  published metadata interface described below.
- `[tool]` holds tool-specific configuration, including backend settings under
  `[tool.<backend-name>]`; it is not standardized project metadata.

The same specification states that the lack of a `[project]` table implicitly means the
build backend will dynamically provide all keys. That absence is not an empty declaration. It
puts every key under backend control, so the static-`name` rule in the next section is a
rule for a project that uses `[project]`, not a claim that every distribution declares
one. A project without the table still needs a backend that can supply the metadata the
consumer receives.

## Static And Dynamic Metadata

The same PyPA `pyproject.toml` specification (rolling `/en/latest/` text, read
2026-11-16) makes `name` required and static when `[project]` is present, and makes
`version` required but either static or listed in `dynamic` for the backend to supply. A
project that already derives its version through the backend declares the intent, for
example `dynamic = ["version"]`, instead of adding a second static value.

The specification states four MUST rules for a backend that reads `[project]`, three of
which are error conditions:

- A statically declared value must be honoured; the backend must not replace it.
- `name` must not appear in `dynamic`; a backend must error on that entry.
- A single-valued key must not be both statically declared and listed in `dynamic`; a
  backend must error on the overlap.
- A key listed in `dynamic` that the backend cannot determine must produce an error.

For a list or table, the specification permits the backend to append entries to the
statically declared value. That append-only extension is the one permitted overlap. It
does not license redefining a single-valued key that is already static. A dynamic
declaration is also an instruction rather than a value: the backend still has to compute
the key, and declaring it dynamic neither creates the value nor guarantees that the source
the computation needs is present in the build input. The artifact question owns what the
build includes; this page owns the declaration that asks the backend for the value.

## Build-System Keys

The PyPA `pyproject.toml` specification (rolling `/en/latest/` text, read 2026-11-16)
says `requires` is initially the only valid and mandatory key of `[build-system]`; its
values are dependency specifier strings. The build documentation (rolling `/en/latest/`
text, read 2026-11-16) describes `build-backend` as a PEP 517 import path that need not
provide a command-line interface. Backend-specific settings use
`[tool.<backend-name>]`, not a new standard table.

The specification page defines `requires`; `build-backend` is defined by PEP 517 rather
than by that page. That division matters when a project is read against only one source:
`requires` alone is a valid initial table, and a backend import path is a separate key
with its own interface. What a frontend does with `requires`, how it invokes a hook, and
what each artifact contains are the artifact question in this workspace. This page states
the keys and their declaration roles only.

## Three Project Tables Map To Entry-Point Groups

The PyPA `pyproject.toml` specification (rolling `/en/latest/` text, read 2026-11-16)
maps three project tables to entry-point groups:

- `[project.scripts]` maps to the `console_scripts` group.
- `[project.gui-scripts]` maps to the `gui_scripts` group.
- `[project.entry-points]` holds one table per group, keyed by the group name.

The mapping has three bounds. A group name must match `^\w+(\.\w+)*$`. A name must be
unique within one distribution. A nested sub-table is not allowed inside
`[project.entry-points]`. Defining `console_scripts` or `gui_scripts` inside
`[project.entry-points]` is a MUST error: those two groups already have dedicated tables,
and a second definition is ambiguous. The specification also marks extras on an entry
point as no longer recommended.

The mapping is declaration syntax. It says which group a table populates; it does not
create the record the consumer receives. The next section states that record.

## Entry-Point Record, Wrapper, And Exit Status

The PyPA entry-points specification (rolling `/en/latest/` text, read 2026-11-16)
defines an entry point by three required properties: a group, a name, and an object
reference. The record is stored in `entry_points.txt` under the distribution's
`.dist-info` directory, encoded as UTF-8 in INI format. Names are case-sensitive, `=` is
the only delimiter, and readers tolerate spaces around it.

For the two special groups, the specification adds the behaviour a consumer observes:

- The object reference is called with no arguments.
- An integer return becomes the process exit code; `None` is equivalent to `0`.
- `gui_scripts` differs from `console_scripts` only on Windows. Elsewhere the two groups
  have the same contract at this level.
- The installer writes the wrapper but does not manage `PATH`.

The specification does not fix the wrapper's filename, location, or contents; it fixes the
metadata and the call-and-return rule. The installed command is therefore a
consumer-visible surface: a shell observes its exit status, while `entry_points.txt` is
the metadata record that names the group, name, and object reference. Those are different
facts, and the worked fragment below keeps them separate.

## Extras As Published Metadata, Groups As Local

The PyPA `pyproject.toml` specification (rolling `/en/latest/` text, read 2026-11-16)
maps each key in `[project.optional-dependencies]` to a `Provides-Extra` value, and maps
each requirement under that key to a `Requires-Dist` field whose marker clause checks the
extra; the dependency is considered only when that extra is requested. An extra therefore
has a field a consumer can see and request.

A dependency group has no corresponding published field. PEP 735 (Final, 2023) says
groups are not included in any built distribution, and build backends must not carry
group data as package metadata: neither an sdist's `PKG-INFO` nor a wheel's `METADATA`
has a referenceable group field. The consequence for this page's declared surface is
direct: an installed distribution can be asked for an extra, and it cannot be asked for a
group.

## Requires-Python

The PyPA Core Metadata specification (rolling `/en/latest/` text, read 2026-11-16)
defines `Requires-Python` as the Python version or versions a distribution is compatible
with, written in version-specifier format. In `pyproject.toml` the declaration is
`[project].requires-python`; the field the consumer reads is `Requires-Python`.
Installation tools may consult it when choosing which version of a project to install,
and the specification does not promise that every installer enforces it. The field
cannot be followed by an environment marker.

`Requires-Python` is an installer-facing declaration, not a record that any interpreter
or platform combination was exercised. A declared floor and a tested target answer
different questions, and neither one alone states a consumer result. A project can
declare `>=3.11` and still run its checks on one interpreter.

## The Typed Marker As A Delivered Surface

A `py.typed` marker that exists only in the checkout is not delivered: the installed
distribution does not carry it.

## Release Policy Boundary

The PyPA version-specifiers specification (rolling `/en/latest/` text, read 2026-11-16)
states that version identifiers and comparison rules do not decide SemVer, deprecation
policy, or release cadence. A metadata `version` records identity; it is not a
compatibility promise, a deprecation schedule, or a release plan. Choosing a release
policy is outside this page.

## Worked CLI Fragment: Declaration, Member, Wrapper, Command

The fragment is illustrative and was not built, installed, or run for this page. Suppose
the project uses the declaration below, the existing `[build-system]` is unchanged, and
the frontend has produced `dist/report_convert-1.0.0-py3-none-any.whl`.

```toml
[project]
name = "report-convert"
version = "1.0.0"
requires-python = ">=3.11"
dependencies = []
readme = "README.md"

[project.optional-dependencies]
summary = ["acme-text>=2"]

[project.scripts]
report-convert = "report_convert.cli:main"

[dependency-groups]
test = ["pytest>=8"]
```

The declaration is one fact. The metadata members are a second: `METADATA` carries
identity and requirements, and `entry_points.txt` carries the entry-point record. The
wrapper is a third fact, written by the installer, and the observed command exit is a
fourth. Check each one at its own layer.

```sh
# Illustrative; not executed for this page.
unzip -p dist/report_convert-1.0.0-py3-none-any.whl \
  report_convert-1.0.0.dist-info/METADATA
unzip -p dist/report_convert-1.0.0-py3-none-any.whl \
  report_convert-1.0.0.dist-info/entry_points.txt
```

The `METADATA` member is expected to carry the identity and requirement fields the
declaration supplies; the fields are defined by the Core Metadata specification (rolling
`/en/latest/` text, read 2026-11-16):

```text
Name: report-convert
Version: 1.0.0
Requires-Python: >=3.11
Provides-Extra: summary
Requires-Dist: acme-text>=2; extra == "summary"
```

The `entry_points.txt` member is expected to carry the group, the case-sensitive name,
and the object reference under the entry-points specification (rolling `/en/latest/`
text, read 2026-11-16):

```text
[console_scripts]
report-convert = report_convert.cli:main
```

After a separate install, the wrapper would be a file the installer wrote. Under the
entry-points rule cited above, the installer does not add its directory to `PATH`:

```sh
# Illustrative; not executed for this page.
command -v report-convert
```

For an environment at `/tmp/opencode/report-convert-consumer`, that check would report
`/tmp/opencode/report-convert-consumer/bin/report-convert` if the wrapper directory is on
`PATH`; otherwise the file can exist without being found by name. The wrapper's presence
is an install effect, not a metadata field.

The observed command is the fourth fact:

```sh
# Illustrative; not executed for this page.
report-convert --input report.txt
printf '%s\n' "$?"
```

The exit status is whatever integer `report_convert.cli:main` returned; a `None` return
would produce `0` under the entry-points rule cited above. The shell observes the status,
not the `entry_points.txt` line. A matching record, an existing wrapper, and a zero exit
are three checks with three different subjects, and a pass in one does not clear another.
The member-level checks are therefore: `METADATA` for `Name`, `Version`,
`Requires-Python`, `Provides-Extra`, each conditional `Requires-Dist`, and the absence of
any group field; `entry_points.txt` for the group, name, and object reference; the install
location for the wrapper; and one invocation for the exit status.

## Failure And Diagnostic Inventory

Each entry follows from the specification text cited above: the PyPA `pyproject.toml`,
Core Metadata, entry-points, and version-specifiers pages (rolling `/en/latest/` text,
read 2026-11-16) and PEP 735 (Final, 2023).

- A `[project]` table lists `name` in `dynamic`. The backend must error; `name` is
  required to be static when the table is used.
- `version` appears both statically and in `dynamic`. The backend must error on the
  overlap; the append-only permission covers list and table entries, not a single-valued
  key.
- A key listed in `dynamic` cannot be determined by the backend. The build must error
  rather than emit an incomplete metadata record.
- A `[project]` table has neither a static `version` nor `version` in `dynamic`. The
  declaration omits a required key.
- `[project.entry-points.console_scripts]` is declared. The definition is ambiguous with
  the dedicated `[project.scripts]` table, and the specification makes it a MUST error.
- A nested sub-table appears inside `[project.entry-points]`. The table holds one group
  per key, not a tree of groups.
- Two entry points in one distribution share a name. Names are case-sensitive but unique
  within the distribution.
- The installed command exits with status `N`. The shell reports `N` because the object
  reference returned the integer `N`; a `None` return reports `0`.
- The command is not found after installation. The installer wrote a wrapper but does not
  manage `PATH`; the wrapper directory is an environment fact, not a metadata field.
- A `gui_scripts` entry is expected to behave differently from `console_scripts` on a
  non-Windows platform. The documented difference exists only on Windows.
- `Requires-Python` is followed by a marker such as
  `>=3.11; python_version < "3.13"`. The field cannot carry an environment marker.
- An extra is requested from an installed distribution. A `Provides-Extra` and its
  conditional `Requires-Dist` entries can answer that request.
- A dependency group is requested from an installed distribution. No built-distribution
  metadata field carries a group, so the request has nothing to select.
- `py.typed` exists in the checkout but not in the artifact. The marker was not delivered;
  the checkout file does not travel to the consumer.

## Limits And Evidence

This page reports documented mechanism only: the PyPA specifications and PEPs named in
each section, with no build or install run and no artifact or environment inspected for
this page, and every fragment is illustrative.

The table roles, static and dynamic rules, build-system keys, entry-point mappings and
record, extra interface, `Requires-Python`, and marker delivery requirement are
specification-level statements. No statement on this page is setuptools-version-scoped:
the page names no setuptools release, and backend inclusion defaults and version floors
belong to the artifact question. The PyPA `/en/latest/` pages are rolling text; a later
revision can change a clause. PEP 735 and PEP 561 are Final, and the typing specification
is maintained text rather than a dated release.

Two mode bounds stay at their point of use. `Requires-Python` is a field installers
*may* consult, so this page claims no per-installer enforcement. The wrapper's filename,
location, and contents are not fixed by the specification and are not asserted here; the
page states only the metadata and the call-and-return rule.

The page stops at the declared and member-level contract. It states no wheel or sdist
member rule, no build role or build-isolation effect, no package-data selection, no
installed-record content, no editable-install evidence, no publication result, and no
release policy. A matching `METADATA` field is not a build result, and an observed exit
status is not a verification of the metadata that named the command.

## Ownership And Routing

This page owns the declaration model and the declared surface: the four specified tables
and the absent-`[project]` semantics, static and dynamic metadata with the backend errors,
the build-system keys, the table-to-group mappings, the entry-point record and wrapper
rules, the extra-versus-group published interface, `Requires-Python`, the delivered
`py.typed` consequence, and the release-policy boundary. It states no procedure and
grants no authority.

Two adjacent questions are owned outside this workspace:

- The extras-versus-groups rule, including its include and cycle semantics, is stated in
  `python-project-reference -> reference/dependency-declarations-and-resolution.md#extras-published-dependency-groups-local`.
- What the `py.typed` marker obliges, including its recursive claim and its stub-only
  alternatives, is stated in
  `python-project-reference -> reference/quality-scope-and-check-effects.md#the-pytyped-obligation`.

Two sibling questions stay in this workspace and are named here as boundaries, not
routes: wheel and sdist member rules, build roles, and package-data selection belong to
the artifact question, and installed-record and editable-install evidence belong to the
installed-state question. This page does not restate those mechanics and does not add a
route that would pass through a second answer page.

Every route is a reading pointer. None grants an operation, tool, edit, permission,
sequence, approval, or completion authority.