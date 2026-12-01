# Artifact Contents And Selection

This page answers what a build emits and what each archive must contain: which role
builds which artifact, what must be inside a wheel and an sdist, and how a backend
decides which project files travel. It refuses the sibling questions of which
declarations reach a consumer, why an import resolves to one copy rather than another,
and what an installed distribution records; those belong to the metadata, runtime, and
installed-state questions. It states archive membership and selection rules, not a build
result or a consumer observation.

## Ordered Inventory

1. Three roles joined at a PEP 517 hook boundary.
2. Build isolation as a build environment, not a runtime or a reproducibility proof.
3. The pinned frontend default and the failure it exposes.
4. Wheel members, install-scheme content, and the `RECORD` check.
5. Sdist structure and safe extraction.
6. Package-data selection and its configuration-format asymmetry.
7. A worked omitted-file trace over checkout, wheel, and sdist.
8. A failure and diagnostic inventory.
9. Limits on version and backend scope.
10. Ownership and routing.

## Three Roles And The PEP 517 Boundary

A frontend prepares a build context and invokes hooks. A backend discovers project
files, produces metadata, and creates artifacts, returning the artifact filenames from
`build_wheel()` and `build_sdist()`. An installer selects compatible artifacts and
installs them, and it may invoke a source build when only an sdist is available. One
tool can perform more than one role, but the responsibilities are not interchangeable:
the frontend decides which hook to call and where output goes, not which files an
archive contains.

PEP 517 (Final) defines that hook interface and chooses neither a frontend nor a
backend. `build-backend` is an import path that need not provide a command-line
interface, and `requires` names the build-time requirements the frontend installs before
the hooks run. The frontend documentation (rolling `/en/latest/` text, read 2026-11-16)
states those hook and return-value rules; it does not claim that two backends select the
same files. The declaration model lives in [Metadata And Declared
Surface](metadata-and-declared-surface.md#the-four-specified-tables-and-the-absent-project-table);
this page uses it as evidence and does not restate it.

## Build Isolation Is A Build Environment, Not A Runtime

Under build 1.6.1, an isolated build installs the declared backend requirements into a
separate environment used only to run the hooks. That environment is neither the
application's runtime environment nor the project's locked development environment. A
successful isolated build therefore does not establish that a consumer has the runtime
requirements installed, and it does not prove reproducible output.

Disabling isolation transfers preparation of the build environment to the caller. The
documented trade is responsibility, not a guarantee that the unisolated build is safer
or more reproducible. Either mode answers how the build ran; membership answers what the
archive contains, and the two are separate claims.

## The Pinned Frontend Default And What It Exposes

For build 1.6.1, `python -m build` with no format flag builds an sdist, extracts it, and
then builds a wheel from that extracted source tree. `python -m build --sdist` and
`python -m build --wheel` each request a single format, and the 1.6.1 documentation also
accepts an sdist archive as the input for a wheel build.

That default changes which files the wheel can see. A wheel built only from the checkout
can include a file that the sdist omitted; building the wheel from the sdist removes
that second chance, so an sdist-only omission can reproduce a consumer failure that a
checkout build hides.

The statement is version-pinned rather than observed. It rests on the retired reference
page's historical inspection of the build 1.6.1 documentation, not on a build performed
for this page. Another frontend or release can choose a different order, and a request
for one format is not satisfied by producing the other.

## Wheel Members, Install Scheme, And RECORD

The binary distribution format specification (rolling `/en/latest/` text, read
2026-11-16) defines a wheel as a ZIP-format archive with these requirements. They are
specification requirements, not observations of a wheel built here.

- The root carries the importable package or modules, and a `.dist-info` directory whose
  members must include at least `METADATA`, `WHEEL`, and `RECORD`.
- `RECORD` lists the installed files, each with a hash; the hash algorithm is sha256 or
  better. An installer verifies the hashes and must fail on files that are unlisted or
  whose recorded hash does not match.
- A `.data` directory holds files that are not installed directly inside `site-packages`.
  Its subdirectories are named for install-scheme keys: `purelib`, `platlib`, `headers`,
  `scripts`, and `data`. A file under `.data/purelib` is legal and is equivalent to a
  root-level file when `Root-Is-Purelib: true`.
- A script under `.data/scripts` whose first line is `#!python` is rewritten to the
  installing interpreter's path. Only that exact first line receives the rewriting.
- Wheels generally do not include `.pyc` files, `setup.py`, or `setup.cfg`.

The install procedure unpacks the archive and moves each member to the location named by
the install scheme. That move step is why `.data` content and root content are not the
same fact: a file can be present in the archive and still not land where an import or a
command looks. The archive listing establishes only that the member was present.

## Sdist Structure And Extraction Rules

The source distribution format specification (rolling `/en/latest/` text, read
2026-11-16) defines the current standard sdist as follows. These are specification
requirements, not observations of an sdist built here.

- The filename is `{name}-{version}.tar.gz`, using the normalised project name and the
  canonicalised version. The filename must match the metadata the archive carries.
- The archive has one top-level directory named `{name}-{version}`. That directory
  contains `pyproject.toml` and a `PKG-INFO` file whose metadata version is at least 2.2.
- The archive is in pax format with no pax vendor extensions, and it is readable with
  `tarfile.open(..., "r:gz")`.
- A consumer extracting the archive must use `tarfile.data_filter()` or follow the
  specified unpacking restrictions. An entry that the filter rejects, such as an absolute
  path, a path traversal, a device file, or an unsafe link, must not be unpacked.

The format fixes the required structure, not every project-specific file. A backend
chooses the additional sources and build inputs, so two sdists of the same project can
differ outside the required members. A legacy format derived from distutils behaviour is
not this standard and is outside what these rules describe.

## Package-Data Selection And Its Asymmetry

Selection is computed by the backend, not read off the source tree. For setuptools
v84.2.1, the following rules decide whether an otherwise present file travels.

- `include_package_data` is `true` by default under `pyproject.toml`, while `setup.cfg`
  and `setup.py` keep `false` for backward compatibility. The difference holds since
  setuptools v61.0.0, so the same files can produce different artifacts when only the
  configuration format changes.
- `package_data` maps a package name to glob patterns, matched relative to that package
  directory. It does not require a `MANIFEST.in` entry.
- The `""` or `*` catch-all applies to all packages, but it does not support glob
  patterns on package names.
- `exclude_package_data` removes files that other patterns selected.
- Discovery is a separate step. Automatic package discovery applies only when
  `packages` and `py_modules` are not set explicitly; explicit selection takes over the
  choice of packages.
- When setuptools builds an sdist, it uses `package_name.egg-info/SOURCES.txt` as a
  cache for the file list. A stale cache omits a newly added file even when the current
  configuration would include it; removing or regenerating the metadata directory clears
  that state.

These are setuptools-specific rules. Another backend has its own discovery and inclusion
defaults, and no rule here generalises to it.

## Worked Omitted-File Trace: Checkout, Wheel, Sdist

The case is illustrative and was not built, extracted, installed, or run for this page.
Suppose the project root is `/work/report-convert`, the package is under `src`, and code
reads a resource at `report_convert/templates/summary.txt` through `importlib.resources`.
Compare the three locations on the same terms: the checkout path
`src/report_convert/templates/summary.txt`, the wheel member
`report_convert/templates/summary.txt`, and the sdist member
`report_convert-1.0.0/src/report_convert/templates/summary.txt`.

In the trace, the file exists in the checkout. A wheel built from the checkout contains
it and the installed import finds it. The sdist does not contain it, because the
setuptools configuration did not select it or the `SOURCES.txt` cache was stale. Building
the wheel through build 1.6.1's sdist-then-wheel default then produces a wheel without
the file, and the installed import raises a missing-resource error. The checkout build
succeeded and the artifact still failed, so the checkout was not evidence about the
archive.

The same three locations separate the remaining outcomes.

- Present in the checkout but absent from both the wheel and the sdist: the backend's
  selection excluded it. The source tree cannot answer the archive question.
- Present in a checkout-built wheel but absent from the sdist: the sdist omitted it. A
  wheel built from that sdist reproduces the omission, so the checkout-built wheel does
  not clear the source archive.
- Present in the sdist but absent from a wheel built from that sdist: the backend
  excluded it during the wheel build. The selection rules above and the build output are
  the evidence, not the sdist listing alone.
- Present in both artifacts but the import still fails: archive membership passed and the
  lookup in the installed code failed. That is a different defect and a different
  evidence class.

A successful build, a filename, or an archive listing establishes neither membership nor
installability on its own.

## Failure And Diagnostic Inventory

Each entry follows from the specification text or the setuptools version named above.

- A wheel has no `.dist-info/METADATA`, `.dist-info/WHEEL`, or `.dist-info/RECORD`
  member. The `.dist-info` minimum is not met and the archive is not a conforming wheel.
- An installer refuses a wheel because it lists a file that `RECORD` omits or gives a
  hash that does not match. `RECORD` must carry a sha256-or-better hash for every file.
- A `.data/scripts` file carries a different shebang and is expected to be rewritten.
  Only a first line of exactly `#!python` receives the interpreter-path rewrite.
- A wheel contains `.pyc` files, `setup.py`, or `setup.cfg`. Those are generally excluded;
  their presence is build detritus or configuration leakage.
- A producer treats `.data/purelib` content as invalid. It is legal and equivalent to
  root-level content under `Root-Is-Purelib: true`.
- An sdist filename's name or version does not match its metadata. The filename-to-
  metadata match is required.
- An sdist has more than one top-level directory, or its `PKG-INFO` declares metadata
  below version 2.2. The standard structure is not met.
- An extraction routine reads the tar archive without `tarfile.data_filter()` or the
  specified restrictions. Unsafe entries then reach the filesystem.
- A file appears in the wheel under `pyproject.toml` configuration but disappears under
  `setup.cfg`. The `include_package_data` default differs by configuration format.
- A newly added file is absent from the sdist while the configuration looks correct.
  `package_name.egg-info/SOURCES.txt` may be a stale cache.
- A `package_data` catch-all is expected to match several package names. The catch-all
  does not support glob patterns on package names.
- A checkout-only `--wheel` build passes while a consumer built from the sdist fails.
  The single-format build skipped the intermediate sdist where the omission appears.
- A build is expected to prove runtime dependency availability or reproducible bytes.
  Isolation is a build environment; it establishes neither.

## Limits And Evidence

This page reports documented specification requirements, setuptools v84.2.1 behavior,
and one version-pinned historical inspection, with no artifact built, extracted, listed,
or installed for it.

The wheel and sdist member rules are specification-level statements; they are not
verified against a built artifact here. The build default and isolation statements are
pinned to build 1.6.1 and rest on a historical inspection of that release's
documentation. Inclusion rules are scoped to setuptools, with the default asymmetry
dated to v61.0.0 and the current descriptions at v84.2.1; no other backend is implied.
The Python Package Index packaging specifications are rolling `/en/latest/` text, so a
later revision can change a clause.

This page answers membership and selection only. It states no installability result, no
consumer import, no installed record, no editable-install evidence, no publication, and
no support matrix. A checkout import and an archive listing are different observations,
and neither one combines with the other into a single pass.

## Ownership And Routing

This page owns the three build roles and the PEP 517 hook boundary, the build-isolation
bound, the pinned build 1.6.1 sdist-then-wheel default, wheel members with install-scheme
content and `RECORD` verification, sdist structure and extraction safety, package-data
selection for the named setuptools version, and the omitted-file trace. It states no
procedure and grants no authority.

Entry-point groups, the record file, and the return-code rule are stated in
[Metadata And Declared
Surface](metadata-and-declared-surface.md#entry-point-record-wrapper-and-exit-status).
Layout and import-resolution mechanics are stated in
`python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`.
The difference between a resolved dependency graph and an available artifact is stated
in `python-project-reference -> reference/dependency-declarations-and-resolution.md#declaration-resolved-graph-lock-installed-state`.

Two sibling questions stay in this workspace and are named as boundaries, not routes.
The installed record, the editable wheel that points at a source tree, the ordered
consumer diagnosis, and the clean-install chain belong to the installed-state page, and
this page states none of that evidence. The metadata page owns the declarations that a
member may carry, and this page uses those declarations only as inputs to membership.

Every route is a reading pointer. None grants an operation, tool, edit, permission,
sequence, approval, or completion authority.
