# Runtime And Importability

This page answers which interpreter ran and which copy of the code it imported: how
CPython orders `sys.path`, what a src or flat layout makes importable from a checkout,
how package form changes resolution, when `__init__.py` code executes, what an editable
install exposes, and how a compiled extension is found. It refuses the adjacent questions
of what an artifact contains, what an installed record proves, why a test was not
collected, and what a coverage percentage counts; those belong to the distribution
workspace, the test-writer operation, and the coverage page. It interprets mechanics. It
selects no interpreter, installs nothing, and reports no completion.

## Ordered Inventory

1. Declared support is an installer-facing floor; the selected interpreter and the
   tested target are observations from a run.
2. CPython orders `sys.path` by invocation form, then `PYTHONPATH`, then installation
   defaults, and the working directory's position decides which copy wins.
3. Src and flat layouts differ in what the checkout makes importable.
4. Namespace packages are `__init__.py`-less directories whose `__path__` is
   recomputed before each portion loads.
5. A regular package's `__init__.py` executes on first import, and `sys.modules` is
   populated before that execution.
6. A failed import removes only the failing module from the cache.
7. An editable install is an exposure limit on checkout evidence, not a consumer
   result.
8. Path-entry finders handle source, bytecode, and shared libraries.
9. The precedence between a same-named `.py` file and an extension module is an
   unstated gap, and no ordering is asserted here.
10. A worked `module.__file__` case, an observable failure inventory, and the limits.

## Declared Support Is A Floor, Not A Tested Target

The PyPA `pyproject.toml` specification (rolling `/en/latest/` page, read 2026-12-01)
defines `[project].requires-python` as the distribution's declared Python version range.
Declared support is an installer-facing floor: it is the declaration half of the support
question, offered to an installer that chooses a distribution to install. The other two
facts are observations from a run, not sourced claims. The selected interpreter is
whichever executable the invocation resolved, visible as `sys.executable` and
`sys.version`. The tested target is the interpreter, platform, and dependency set that a
particular test or build actually exercised.

A declared floor is not a tested target. A project can declare `>=3.11` and run its suite
on one 3.12 interpreter, so the declaration and the observed target answer different
questions. A wheel tag, a passing run, and a declaration do not combine into a support
matrix, and none of them states an operating system, implementation, runtime image, or
system-library promise.

## Interpreter And `sys.path` Order

CPython 3.15.2 initializes the module search path in a documented order ([sys.path
initialization](https://docs.python.org/3.15/library/sys_path_init.html), read
2026-12-01). The first entry is the directory containing the input script. When there is
no script file — the interactive shell, a `-c` command, or a `-m` module — the first
entry is the current working directory. `PYTHONPATH` entries are added next. The
interpreter then appends the directories holding the standard library and the extension
modules those standard modules depend on, and the `site` module finally adds the
`site-packages` directories.

That order is the resolution rule. The import system examines `sys.path` entries in
sequence, and the first entry that supplies a matching module wins. Because the first
entry is derived from the invocation, the same environment can import different copies of
a same-named package from different working directories. This is the working-directory
effect: a checkout import run from the repository root can shadow an installed
distribution that the same interpreter would import from any other directory. The `-P`
option and the `PYTHONSAFEPATH` environment variable, added in CPython 3.11, suppress the
first-entry prepend; `-I` isolates a run from both that entry and the user site directory;
`-S` and `-s` change whether `site` processing and the user site directory contribute.
Those options are configuration facts of the invocation, so a path observation carries
the invocation that produced it ([Python 3.11 command
line](https://docs.python.org/3.11/using/cmdline.html#cmdoption-P), read on the 3.11.18
branch).

`sys.path` is a mutable list, and code can change it before a later import: `site` hooks,
a `.pth` file, a `sitecustomize` module, or an application entry point that prepends its
own directory. The order after such an insertion, not the default order alone, is what the
import system sees. Which interpreter ran remains an observation of the run through
`sys.executable` and `sys.version`; no default executable is assumed here.

## Src And Flat Layout: What Each Makes Importable

The PyPA discussion of src versus flat layout (rolling `/en/latest/` page, read
2026-12-01; guidance about trade-offs rather than a specification) defines the two forms
by what the source tree contains. In a flat layout the importable package sits at the top
level beside configuration and other project files. In a src layout the importable code
sits under a subdirectory, conventionally `src/`, and the top level holds project files.

For CPython 3.11 and later, the importability consequence follows from the path order
above. A flat layout's package is importable from the checkout whenever the repository
root is the first path entry, which is the case for `python -c`, `python -m`, and a script
run from the root. A src layout's package is not importable by that route, because the
top-level `src` directory is not the package and the package directory below it is not on
`sys.path`; the code becomes importable through installation, or through an explicit path
insertion such as the `__main__.py` prepend the PyPA page describes. That is the
documented behaviour difference: the src layout requires installation of the project to
run its code, and the flat layout does not.

What each layout makes importable differs in kind, not only in path. A flat checkout
exposes every top-level module and directory on the first path entry, so a stale copy of
the package, test modules, and configuration modules are importable alongside the
intended one. A src checkout exposes only what the build maps from the source directory,
plus whatever an editable install adds; the PyPA page records the two related effects —
it prevents accidental in-development import, and it keeps an editable installation from
exposing non-importable project files. Neither layout establishes which copy a consumer
imports, which is an installed-state question.

A test run's own import mode is a separate layer: a green run may omit a case, and
`prepend` changes what is importable in that run.

## Package Form: Regular And Namespace Packages

For CPython 3.15.2 (language reference, import system; implicit namespace packages are
defined by PEP 420, Final, and are present on the 3.11 branch), the path-based finder
scans a directory for a package in a fixed way. A directory containing `__init__.py`
yields a regular package and stops the scan. A directory without one is recorded and the
scan continues. If the scan completes without returning a module or package and at least
one directory was recorded, a namespace package is created from the recorded directories.

A namespace package has no `__init__.py` and no `__file__` attribute. Its `__path__` is
the recorded iterable of directories, and it is recomputed before each portion is loaded,
so portions can live in different directories on the same path. Because the portions are
separate, a shared namespace works only while every distribution that contributes to it
omits `__init__.py`; the PyPA packaging namespace packages guide (rolling `/en/latest/`
page, read 2026-12-01) states that one distribution supplying the file breaks the
namespace logic and the other subpackages become unimportable. A directory without
`__init__.py` inside a regular package is also imported as a namespace subpackage, so
namespace form occurs implicitly as well as by intent. Which files a build ships is an
artifact question with a different owner.

## `__init__.py` Execution And The Module Cache

For CPython 3.15.2 (language reference, regular packages and the module cache), importing
`parent.one` implicitly executes `parent/__init__.py` and then `parent/one/__init__.py`,
and the objects those files bind become attributes of the package module. Code in an
initializer therefore runs once per importing interpreter at first import, not on every
import statement.

The cache explains that "first". The import system checks `sys.modules` before loading,
and the module object is placed in `sys.modules` before its code runs, which prevents
unbounded recursion and duplicate loading. If loading fails, only the failing module is
removed; modules that were imported successfully as side effects remain in the cache. That
is the partial-failure rule: a failed import can leave earlier imports of the same
statement chain in place. A `None` value in the cache raises `ModuleNotFoundError`.
Module identity is therefore a cache property rather than a promise that one process holds
one object: holding a reference and re-importing after deleting the cache entry yields two
distinct module objects, while `importlib.reload()` reuses the same object. A package's
`__init__.py` may also set or alter `__path__`, the mechanism that preceded implicit
namespaces.

## Editable Install As An Exposure Limit

An editable install is an exposure limit on checkout evidence, not a consumer result. When
the environment's import path points at the development tree, an import that succeeds
there has exercised the source copy, and `module.__file__` can name a location in the
repository or a backend-generated path rather than an installed package directory. A test
or smoke check run that way establishes the behaviour of the checkout, not of a regular
installation. The exposure is a property of the environment that was observed, not of the
project's distribution metadata.

## Compiled-Extension Finder Mechanism And Its Precedence Gap

For CPython 3.15.2, the default path-based finders implement the file-system search. The
language reference states that they handle special file types such as Python source code
(`.py` files), Python byte code (`.pyc` files), and shared libraries (`.so` files on Linux,
`.pyd` on Windows), and that where `zipimport` supports it they also load all of those
types other than shared libraries from zip files; CPython cannot import an extension
module from a zip archive. The finder iterates the `sys.path` entries in order, consults
`sys.path_hooks` to obtain a path-entry finder for each entry, and caches the result in
`sys.path_importer_cache`. `importlib.machinery.EXTENSION_SUFFIXES` names the suffixes the
extension loader recognizes, and `importlib.machinery.ExtensionFileLoader` loads a shared
library ([import system](https://docs.python.org/3.15/reference/import.html), [importlib
machinery](https://docs.python.org/3.15/library/importlib.machinery.html), read
2026-12-01).

The inspected pages document the mechanism, the suffix set, and the zip limitation, but
not the precedence between a same-named `.py` file and an extension module in one
directory. No ordering is asserted here. An observation that one copy loaded where both
exist does not, from this documentation, establish a general rule, and this page states
none.

## Worked Case: `module.__file__` Names The Checkout While The Consumer Imports Another Copy

The following layout and commands are illustrative and were not executed for this page.
The distribution `acme_metrics` is installed regularly into `/srv/venv`, so
`/srv/venv/lib/python3.12/site-packages/acme_metrics/` exists. The repository at
`/work/acme` uses a flat layout and contains `/work/acme/acme_metrics/`.

```sh
# Illustrative; not executed for this page.
cd /work/acme && /srv/venv/bin/python -c 'import acme_metrics; print(acme_metrics.__file__)'
# reports /work/acme/acme_metrics/__init__.py
cd /srv && /srv/venv/bin/python -c 'import acme_metrics; print(acme_metrics.__file__)'
# reports /srv/venv/lib/python3.12/site-packages/acme_metrics/__init__.py
```

The first run reports the checkout copy because `/work/acme` is the first `sys.path`
entry; the second run reports the installed copy because the checkout root is no longer on
the path. The same interpreter and the same installed distribution produce two `__file__`
values, and the invocation, not the package metadata, explains the difference.

If the repository were restructured to `/work/acme/src/acme_metrics/`, the run from
`/work/acme` would report the site-packages path when the distribution is installed, and
would raise `ModuleNotFoundError` when it is not: the top-level directory then contains
`src`, not `acme_metrics`. The observable is whichever values the run reports when
`acme_metrics.__file__`, `list(acme_metrics.__path__)`, and `sys.path[:4]` are inspected in
each environment. A module with no `__file__` and a multi-directory `__path__` is a
namespace package portion.

The case shows the resolution mechanism; it does not show that the installed copy is
correct, that the checkout copy is stale, or that a layout change fixes a failure. A
coverage percentage recorded over either run measures execution, not a defect rate, and it
does not record which distribution supplied the module.

## Failure And Diagnostic Inventory

- A test passes in the checkout while the installed package fails, and `__file__` names
  the repository. The checkout copy won path resolution; that is an import-layout
  observation, not an install verdict.
- `python -m acme_metrics` from an uninstalled src checkout raises `ModuleNotFoundError`.
  The package is not on the path until it is installed; the src layout requires
  installation to run its code.
- A module imported from the repository behaves like an older revision while the installed
  copy is newer. The working directory or an inserted path entry explains the observation;
  it is not a build result.
- Accessing `module.__file__` raises `AttributeError`. The module is a namespace package
  portion and has no `__file__`; inspect `__path__` for the recorded directories.
- One subpackage of a shared namespace becomes unimportable after another distribution
  ships `__init__.py`. The namespace logic failed; the file belongs to the package form,
  not to a missing install.
- An import fails partway, and a module imported earlier in the same chain remains
  loaded. The partial-failure rule removed only the failing module from `sys.modules`.
- A `sys.modules` entry is present but the import raises `ModuleNotFoundError`. The cached
  value is `None`, which the import system treats as a failed lookup.
- Two imports of the same name yield different module objects. The cache entry was
  removed, or the imports ran in different interpreters; identity is cache-scoped.
- A shared library sits beside a same-named `.py` file and a report calls the observed
  winner a rule. The documentation states no precedence; record the interpreter and treat
  the observation as local to that run.
- A module imports from a directory but fails inside a zip archive. The extension finder
  does not load shared libraries from zip files.
- An editable-install run reports a source-tree `__file__`. The run exercised the
  development tree; it is not consumer evidence.

## Limits And Evidence

This page reports documented mechanism only: the CPython 3.15.2 language and library
reference pages, the CPython 3.11 command-line branch where `-P` and `PYTHONSAFEPATH` are
stated, the PyPA src-versus-flat discussion and `pyproject.toml` specification read on
2026-12-01, and the PyPA packaging namespace packages guide for the namespace warning. No
interpreter, build, install, or import was run for this page, and every example is
illustrative.

The family scope is Python 3.11 and later, rendered from 3.15.2 documentation with the
3.11.18 branch checked for the options named above. The PyPA pages consulted are rolling
`/en/latest/` snapshots, and the layout discussion is guidance about trade-offs, not a
specification; a different backend, installer, or interpreter version can change an
observed path. The precedence between a same-named `.py` file and an extension module is
not stated by the inspected documentation, so it remains an unasserted gap. Declared,
selected, and tested support stay separate: this page states the declaration half of
support and treats the interpreter and tested target as observations. Installed-record,
artifact, and editable-exposure mechanics belong to the distribution workspace; collection
and import-mode mechanics belong to the test writer; coverage recording belongs to the
coverage page.

## Ownership And Routing

This page owns declared support as an installer-facing floor (the declaration half only),
interpreter and `sys.path` order, layout importability, namespace packages and `__path__`
recomputation, `__init__.py` execution and `sys.modules`, the partial-failure rule,
editable install as an exposure limit, and the compiled-extension finder mechanism with
its named precedence gap. It states no procedure and grants no authority.

- What `Requires-Python` does and does not carry is stated in
  `python-package-distribution -> reference/metadata-and-declared-surface.md#requires-python`.
- Installed-state and editable-install evidence — the installed record, the wheel that
  points at the source tree, and the backend non-guarantees — is stated in
  `python-package-distribution -> reference/installed-state-and-consumer-evidence.md#the-editable-install-as-a-wheel-pointing-at-the-source-tree`.
- Collection, import-mode, and fixture mechanics are stated in
  `python-project-test-writer -> reference/collection-isolation-and-coverage.md#collection-inputs-and-the-documented-defaults`.
- What a coverage number counts is stated in [Test Evidence And
  Coverage](test-evidence-and-coverage.md).

Every route is a reading pointer. None grants an operation, tool, edit, permission,
sequence, approval, or completion authority.
