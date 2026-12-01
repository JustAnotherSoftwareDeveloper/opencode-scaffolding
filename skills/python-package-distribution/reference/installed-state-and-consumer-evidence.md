# Installed State And Consumer Evidence

This page answers what an installation leaves in an environment and which observations
can be taken as consumer evidence. It covers the installed `.dist-info` record and its
files, the editable install as a wheel that points at the source tree, the gap between an
editable run and a regular installation, the ordered diagnosis of a working checkout with
a failing installation, and the evidence a clean install can and cannot supply. It refuses
the adjacent questions of which declarations reach a consumer, what an artifact archive
contains, and why an import resolves to one copy rather than another; those belong to the
metadata, artifact, and runtime questions. It interprets installed-state mechanics. It
installs nothing and reports no completion.

## Ordered Inventory

1. The `.dist-info` directory of an installed distribution and the four record files.
2. The `RECORD` uninstall gate and the historical unnormalised-field caveat.
3. An editable install as a wheel that points at the source tree.
4. Backend non-guarantees and the installer-side regular-install expectation, kept apart.
5. Checkout importability as a limit on checkout evidence, routed to its owner.
6. The ordered consumer diagnosis and the ban on transferring evidence between layers.
7. The observable-to-layer inventory.
8. The clean-install evidence chain and the archive-identity statement.
9. The publication, private-index, and attestation boundary.
10. A worked consumer mismatch, a failure inventory, and the limits.

## The Installed `.dist-info` Record

The PyPA "Recording installed projects" specification (rolling `/en/latest/` text, read
2026-11-16) states that an installed distribution is recorded in a `.dist-info`
directory that sits beside the importable modules, usually inside `site-packages`. The
directory name is the normalised `{name}-{version}` form. The files the specification
describes are a mix of required and optional members:

- `RECORD` is required. It is a CSV record with one line per installed file, carrying
  that file's hash and size, and it covers the installed files except the optional
  `.pyc` files. An uninstall removes the files the record lists.
- `INSTALLER` is optional and names the tool that performed the installation, so an
  environment can answer which installer wrote the distribution.
- `entry_points.txt` is optional and appears when the distribution declares entry
  points; it is the installed entry-point record.
- `direct_url.json` is optional and appears for a direct-origin installation, where it
  records the source location and, for an editable install, the `dir_info` marker.

The installed record is what a later tool reads. It is not a copy of the declaration,
and it is not the archive: it describes what the installation wrote into this
environment.

The same specification (rolling `/en/latest/` text, read 2026-11-16) states the uninstall
gate: if the `RECORD` file is missing, tools that rely on `.dist-info` must not attempt
to uninstall or upgrade the package. That is a specification-level restriction on those
tools, not a claim about every installer's policy, and it follows from the record being
the only list of installed files an uninstaller can trust.

The same page (rolling `/en/latest/` text, read 2026-11-16) also carries a historical
caveat: earlier tools did not normalise the fields in the directory name, so a reader
must expect an unnormalised `.dist-info` directory from an older installation. The
directory name is therefore not a reliable way to parse identity across environments;
the record contents and the installed metadata are the evidence.

The installed record's presence is not a membership result. Whether a file belongs in
the archive is an artifact question, routed under Ownership And Routing; this page reads
only what the installation wrote.

`entry_points.txt` is listed here as one file of the installed record. The groups, the
record format, and the command's call-and-return behaviour are a separate question from
what the installation recorded.

## The Editable Install As A Wheel Pointing At The Source Tree

PEP 660 (Final, 2021) defines an editable installation as one in which the source stays
in place, so a change takes effect without reinstalling, and a consumer expects it to
behave like a regular installation. The `build_editable` hook must build a compliant
wheel whose metadata is identical to the regular wheel's except `Requires-Dist`. The
wheel contents are backend-defined: the PEP's examples of a `.pth` file, proxy modules,
and symlinks are explicitly not normative. The frontend writes `direct_url.json` with
`dir_info: {"editable": true}`, which is how an environment can be recognised as an
editable one after the fact.

Two rules follow from the PEP's hook section. The editable wheel is ephemeral
communication from the backend to the installer; it must not be exposed, cached, or
distributed as a release artifact. And the PEP's limitation section states that the
editable wheel covers only the `purelib` and `platlib` install categories; the `headers`,
`data`, and `scripts` categories are not addressed. An editable install therefore makes
no promise about a file that a regular installation would place outside those two
categories.

An editable install is not a consumer result. When the environment's import path points
at the development tree, a passing import or smoke check has exercised the source copy,
and `module.__file__` can name a repository path or a backend-generated link tree rather
than an installed package directory. The run establishes the behaviour of the checkout
under that path, not the behaviour of the distribution a consumer receives.

## Two Accounts Of Editable Behaviour, Kept Visible

The inspected sources describe editable behaviour from two sides, and this page keeps
both visible rather than resolving them into one rule.

The setuptools development-mode documentation (rolling `/en/latest/` text, read
2026-11-16) describes the technique as a `.pth` file that extends the import path or a
custom import hook. It states that, by default, an editable install exposes at least all
the files a regular installation would expose, and possibly more. It also documents a
strict mode that builds a link tree under `build/__editable__.*` and sets
`editable_mode=strict`, and a `compat` mode that is transitional and may be removed.

The same backend documentation (rolling `/en/latest/` text, read 2026-11-16) states its
non-guarantees explicitly: there is no guarantee that the editable installation uses a
specific technique; there is no guarantee for files outside the top-level package
directory; and there is no guarantee that `__path__` or `__file__` correspond to the
original project files. Its own summary is that editable installs are "not a perfect
replacement for regular installs in a test environment."

pip's local-project-install documentation (stable docs page, read 2026-11-16) states the
installer side. An editable install adds the development directory to Python's import
path; reinstallation is needed only when project metadata changes; and build commands
are still needed for compiled non-Python code. It also says that behaviour differences
between regular and editable installs depend on the build backend, and that when a
project is distributed as a distribution package, users see the behaviour of regular
installs.

The expectation and the non-guarantees are not reconciled here. The PEP records what a
user expects; the backend documentation declines to guarantee the technique or the file
attributes; the installer documentation locates any difference in the backend and names
the regular install as what a distributed package's users receive. For evidence, the
three accounts agree on the consequence: an editable run is not regular-install
evidence, and the regular installation remains the consumer promise.

## Checkout Importability Limits Checkout Evidence

A checkout import can succeed without an installation delivering the module. That is a
limit on checkout evidence, not an installation result. The layout and import-resolution
mechanism behind it is routed under Ownership And Routing.

## Ordered Consumer Diagnosis

The evidence for a working checkout with a failing installation is read in this order;
the first failing layer is the diagnosis, and later observations remain uninterpretable
while an earlier layer fails.

- **Metadata and tag selection.** Was the distribution accepted for this interpreter
  and platform, and did the installer choose a compatible artifact? The installer's
  acceptance of the artifact is the observation at this layer, and a refusal here is a
  selection failure.
- **Install layout and record.** Is the distribution present in this environment, with
  a `.dist-info` directory and a `RECORD` that lists the installed files? A missing
  record stops uninstall and upgrade tooling before any package-level question is
  meaningful.
- **Imported copy.** Does the interpreter import the installed copy rather than a
  checkout or an editable exposure? The observed `module.__file__` answers which copy
  won.
- **Runtime resource lookup.** The package imports, but does the installed code find a
  promised resource at the path it reads? A missing resource here is a membership or
  code-path defect, not an import failure.
- **Entry-point execution.** Does the installed command resolve to the declared
  callable and return the promised status? This is the narrowest consumer surface, and
  it depends on every earlier layer.

The order is not arbitrary. Each later observation presupposes the earlier fact: a
command cannot report a return status before a wrapper exists, a resource cannot be read
before the installed copy imports, and neither can be assessed before the installer
accepted the distribution. The earlier layers are also the cheaper and more
deterministic checks, and a later success recorded while an earlier layer failed is
uninterpretable.

Evidence does not transfer between these layers. A checkout import does not clear the
installed-import layer; an archive listing does not clear the installation layer; an
import success does not clear a resource lookup; and a command that starts does not
clear the call path that failed. Each layer's observation stands only for its own
question.

## Observable To Layer Inventory

- The installer refuses the file or resolves a different version: metadata and tag
  selection. Check the declared floor and the artifact's tags against the actual
  interpreter and platform.
- The distribution is absent from the environment, or `.dist-info` or `RECORD` is
  missing: install layout and record. Uninstall and upgrade tooling must not proceed on
  a missing record.
- `module.__file__` names the checkout or a `build/__editable__.*` link tree: the
  imported copy. The run exercised a development tree, not an installed distribution.
- The import succeeds and a resource lookup raises `FileNotFoundError`: runtime resource
  lookup. The record and the import were both satisfied; the artifact or the lookup path
  is the question.
- The installed command is absent or exits with an unexpected status: entry-point
  execution. The distribution's installed record and the command's returned status are
  the two observations at this layer.

## The Clean-Install Evidence Chain And Archive Identity

The chain below states what would establish each result. It is an evidence description,
not an operation sequence this page performs.

1. The artifact under test is the file whose bytes are installed. Its archive membership
   and metadata are inspected at the artifact layer.
2. That exact file is installed into a separate target-appropriate environment with the
   approved installer. The evidence is the resolved distribution version and its
   `.dist-info` and `RECORD` entry in that environment.
3. The named imports, extras, and commands are exercised outside the checkout. The
   evidence is the imported copy, the resource lookup, and the observed exit status.
4. The result records the exact filename and tag, the installer and backend versions,
   the interpreter and platform, the dependency and index constraints, and the tested
   subset of the declared targets.

The archive is identified by its bytes, not by its extracted tree. An installed tree
that matches a checkout directory identifies no archive; two files with the same name
and different bytes are different artifacts, and rebuilding a file does not preserve the
identity of the one that was installed.

One pass is one target's result. A single pure-Python wheel installed on one interpreter
does not validate every declared target, and a native-code wheel needs additional
ABI and platform combinations. A support declaration, a tag, and one install do not
combine into a support matrix.

## Publication, Private Index, And Attestation Boundary

Publication is a separate lifecycle stage. Uploading an artifact, authenticating to a
registry, administering an index, and deploying an application are not install evidence
and are not established by a successful local installation. A private index (PyPA
index-hosting guidance, rolling `/en/latest/` text, read 2026-11-16) is distribution
infrastructure, not a build backend and not an environment sync mechanism, and its
client-configuration guidance is not a complete security model.

An attestation is not artifact correctness. A PyPI attestation (PyPI attestation
documentation, rolling text, read 2026-11-16) can bind a file digest to identity and
provenance claims without proving that the source or the build environment was safe. A
verified attestation does not make an artifact correct, and a local build or install
establishes neither publication nor attestation verification.

## Worked Consumer Mismatch

The case is illustrative and was not installed, imported, or run for this page. Suppose
the checkout is `/work/acme` with a flat layout, the distribution `acme_metrics` 1.0.0 is
installed from `acme_metrics-1.0.0-py3-none-any.whl` into `/srv/venv` on CPython 3.12,
and the code reads `acme_metrics/resources/lookup.txt`. In the checkout, the import and
the conversion command both work.

From a shell started in `/srv`, the import reports
`/srv/venv/lib/python3.12/site-packages/acme_metrics/__init__.py`, the metadata lookup
reports version 1.0.0, and `.dist-info/RECORD` lists the package modules but not
`acme_metrics/resources/lookup.txt`. The command then raises `FileNotFoundError` on the
lookup path.

Read in order: selection passed, because the wheel installed; the record layer reports
the distribution and its listed files, with no resource entry; the import layer resolves
the installed copy rather than the checkout; the resource layer fails. The passing
import did not clear the resource layer, and the checkout success cleared neither
installed layer. The missing resource is an artifact-selection question with a
different owner, not a reason to edit the installed tree.

The same trace separates the nearby outcomes. A record that lists the resource while the
lookup still fails is a runtime path question. A `__file__` that names `/work/acme` is an
import-copy question, not a record question. Each outcome belongs to one layer and is
diagnosed there.

## Failure And Diagnostic Inventory

Each entry is an observable outcome and what it establishes.

- A `.dist-info` directory carries an unnormalised name in an older environment. The
  historical tool did not normalise the fields; read the record and metadata rather than
  parsing the directory name.
- The `RECORD` file is missing. Tools that rely on `.dist-info` must not attempt to
  uninstall or upgrade the package.
- `INSTALLER` names a tool other than the one a report assumes. Install provenance is a
  property of that environment, not of the artifact.
- `direct_url.json` carries `dir_info: {"editable": true}` in an environment reported as
  a regular installation. The environment exposes the source tree; the reported install
  method and the observed exposure disagree.
- An editable install exposes project files beyond the importable package. The backend
  documents that the editable install exposes at least the regular files and possibly
  more.
- `module.__file__` names a `build/__editable__.*` link tree. Strict mode was used, and
  the documentation promises no correspondence between that path and the original file.
- An import passes in the checkout and raises `ModuleNotFoundError` from another
  directory. The checkout import was not installation evidence.
- An editable install exposes fewer files than a regular install for a project with
  `headers`, `data`, or `scripts` content. The editable wheel covers only the `purelib`
  and `platlib` categories.
- The installed metadata reports one version while the artifact under test reports
  another. The installed distribution is not the file being tested, and the bytes
  identity was not preserved.
- An attestation verifies and the installation still fails. Provenance was verified;
  artifact correctness and installability were not.

## Limits And Evidence

This page reports documented mechanism only: the PyPA "Recording installed projects"
specification, PEP 660, the setuptools development-mode documentation, and pip's
local-project-install documentation named in each section, all rolling or stable text
read on 2026-11-16; no build, install, uninstall, or import was run for it, and every
example is illustrative.

The installed-layout and record statements are specification-level: they describe what
the recording specification requires a record to contain, not an installation observed
for this page, and no artifact or environment was inspected. The `RECORD` restriction is
the specification's rule for tools that rely on `.dist-info`; this page states no
installer's uninstall policy beyond it. The editable-wheel contract is bounded to PEP
660, whose wheel-content section is not normative, so no technique is attributed to a
particular backend. The setuptools statements are scoped to its development-mode
documentation and its modes, and the pip statements to its local-project-install page;
neither is a general rule for another backend or installer. The two accounts of editable
behaviour remain in tension and this page does not resolve them.

The declaration model is owned by the metadata question and is used here as evidence
without being restated; this page states no delivery consequence of its own. It states
no wheel or sdist member rule, no build role, no package-data selection, and no
import-resolution order. It states no publication result, no
deployment effect, no release policy, and no support matrix, and it grants no authority
to install, publish, or administer an index.

## Ownership And Routing

This page owns the installed `.dist-info` layout and its four record files, the `RECORD`
uninstall gate, the historical unnormalised-field caveat, the editable wheel contract
with its ephemeral and purity limits, the backend non-guarantees and the installer-side
regular-install expectation, the ordered consumer diagnosis, the no-transfer rule, the
observable-to-layer inventory, the clean-install evidence chain with the archive-identity
statement, and the publication, private-index, and attestation boundary. It states no
procedure and grants no authority.

Adjacent questions are owned outside this page:

- The declaration model lives in [Metadata And Declared
  Surface](metadata-and-declared-surface.md#the-four-specified-tables-and-the-absent-project-table);
  this page uses it as evidence and does not restate it.
- Artifact members and selection rules are stated in [Artifact Contents And
  Selection](artifact-contents-and-selection.md#wheel-members-install-scheme-and-record).
- Entry-point groups, the record file, and the return-code rule are stated in [Metadata
  And Declared Surface](metadata-and-declared-surface.md#entry-point-record-wrapper-and-exit-status).
- What `Requires-Python` does and does not carry is stated in [Metadata And Declared
  Surface](metadata-and-declared-surface.md#requires-python).
- Layout and import-resolution mechanics are stated in `python-project-reference -> reference/runtime-and-importability.md#src-and-flat-layout-what-each-makes-importable`.

Every route is a reading pointer. None grants an operation, tool, edit, permission,
sequence, approval, or completion authority.
