# Quality Scope And Mutation

This page answers which responsibility a standalone Python quality command performs, which files each named tool actually covered, why a changed file can be absent from a green result, whether an invocation reports or writes, and what a pass or a fail concludes. It refuses the adjacent question of what a green exit establishes about code the checker never examined — annotation coverage, `Any`, unresolved imports, `py.typed`, and suppression scope — which is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`; and it refuses rule, mode, and configuration selection, which is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ordered-inventory). Collection, import-mode, fixture, and coverage-recording mechanics are routed to their owners rather than restated. Every statement here reports documented mechanism for the named tool and version; no check, probe, coverage run, or mutation was executed for this page, and each worked case is illustrative.

The tool versions are Ruff 0.17.3, Pyright 1.1.414, pytest 9.2.0, and coverage.py 7.17.2. Each mechanism sentence carries the version and mode it holds for at the point of use; a tool name without a version is a label, not a bound.

## What This Page Uses, In Order

1. Five roles — Ruff linter, Ruff formatter, Pyright, pytest, coverage — and what each establishes.
2. The rule that a combined invocation or wrapper is more than one effect.
3. Target-set establishment for each tool, with the probe that exposes it and the statement that no set is shared.
4. The ordered missing-file diagnosis and its three absence causes.
5. The read set versus the diagnosed set.
6. The no-files-matched rule and the empty-target report fields.
7. Diagnostics versus writes as a per-tool inventory, with fix safety as intent.
8. What a pass or a fail concludes, with the evidence bound routed.
9. The report field list, including the effective argument list and the read/diagnosed split.
10. One worked case per branch, a diagnostic inventory, then limits and ownership.

## Five Roles And What Each Establishes

Ruff 0.17.3 linter (`ruff check`) evaluates the selected lint rules over the files it reads. A green linter run establishes that the enabled rules reported nothing on that read set. It establishes nothing about a rule outside the selection, a file outside the read set, or runtime behavior. Which rules are selected, and which target version they assume, are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#rule-selection-and-the-two-default-accounts).

Ruff 0.17.3 formatter (`ruff format`) parses and rewrites layout. A pass establishes conformity to the selected formatter, not conformity to lint rules and not runtime correctness. `ruff format --check` reports whether selected files differ without rewriting them. What the formatter does and does not guarantee, and how its scope is configured, are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#formatter-scope).

Pyright 1.1.414 analyzes a program in the configured mode. A green run establishes that the mode's configured diagnostics reported nothing on the analyzed files. The analysis is static: it does not execute the program, so it establishes nothing about runtime enforcement or behavior. What the mode covers and what remains unchecked are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.

pytest 9.2.0 collects test items and executes the selected ones. A pass establishes that the assertions in the executed items held for that invocation. It does not establish that the intended suite was collected, that an unselected case would pass, or that the assertions are adequate oracles. How collection selects items belongs to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults.

coverage.py 7.17.2 records execution over a measured universe and reports a ratio. A percentage establishes that measured items executed inside that universe; it is not an assertion result. What the percentage counts and how it compares are stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`; invocation and gate configuration belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate.

A command label does not establish one indivisible check. `ruff check --fix` both reports diagnostics and writes fixes; `pytest --cov` collects, executes, measures, and writes coverage data; a wrapper or CI job that runs `ruff check`, then `ruff format`, then `pyright` performs three analyses and one possible source write. Name the work each program performs and record each program separately.

## Establish Each Tool's Target Set

Each tool has its own discovery, configuration, and selection rules. Determine the effective set from the invocation, working directory, resolved configuration, and file arguments. No set is shared across tools: a file read by one is not examined by another, and two invocations of the same tool can cover different sets.

### Ruff 0.17.3

Ruff 0.17.3 produces its target set from the invocation's arguments and the resolved configuration. How discovery selects files from a directory, and how an exclusion or a direct path changes the set, are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes).

The read-only probe for Ruff 0.17.3 is `ruff check --show-files <paths>`. It prints the files the invocation would analyze without running the check. It answers the scope question for that invocation and configuration only; it does not show which command CI or a wrapper actually ran.

Record the effective argument list rather than the typed text; the shell-expansion context is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes).

### Pyright 1.1.414

Pyright 1.1.414 analyzes a program that need not equal its configured roots, so a file can sit in the repository and still be outside the analyzed program. Which files the configuration selects, and how mode and import resolution affect the program, are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#pyright-modes-and-configuration).

No documented Pyright 1.1.414 file-list probe exists in the inspected configuration and command-line documentation. The page can name that absence but cannot supply a Pyright command that lists the read set. Pyright's JSON output reports diagnostics and summary counts; it is not a read-set file list. The missing-file diagnosis below uses the configuration and the resolution evidence the owner page states, and records an unverified read set as a report gap rather than inferring one.

These Pyright statements are bounded to the 1.1.414 repository documentation for configuration and command line. The page makes no claim about a rendered documentation site.

### pytest 9.2.0

The collected set for pytest 9.2.0 is established by the invocation's path arguments, filters, and resolved configuration. The collection probe is `pytest --collect-only -q`. It lists collected items and does not execute test bodies, but collection imports test modules and runs their module-level code, so the probe is not effect-free and is not a read-only check. It is collection evidence, not a passing run. It reports the collected set, not the imported modules and not the production files a run would touch. Collection roots, resolution, import mode, and fixture mechanics belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults.

### coverage.py 7.17.2

For coverage.py 7.17.2, the measured universe is fixed by the run that produced the data, and a recorded report read with `coverage report -m` shows the files in that universe without collecting again. How source selection, report filters, branch mode, and the gate configure that universe belongs to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate. The recorded universe is not the set of files a lint or type check read.

### No Shared Set

A file can be in Ruff's discovered target set, outside Pyright's analyzed program, outside pytest's collected items, and outside coverage's measured universe in the same repository. A result from one tool is evidence about its own set only. Comparing counts across tools without naming each set compares different objects.

## Diagnose A Changed File Missing From A Green Check

Use the command the project declares, but first separate the wrapper from the invocation that ran. A package script, task runner, or CI job can change the working directory, add flags, call a different binary, or select a different configuration, so the declared text alone does not establish what ran.

The diagnosis is an ordered reading of three successive pieces of evidence. The first is the command the wrapper or CI actually ran, recorded as its effective argument list, working directory, and resolved configuration; the declared text alone does not establish what ran. The second is the analyzed or collected set, taken from the tool's probe where one exists: `ruff check --show-files <paths>` for Ruff 0.17.3; `pytest --collect-only -q` for pytest 9.2.0, with collection importing modules and so able to have effects; the configured roots and the resolution evidence for Pyright 1.1.414, because no file-list probe is documented; and a coverage.py 7.17.2 recorded report, whose measured universe appears only after a run. The third is the reading of absence against the three causes below, in order, ending at the first cause that explains the observation.

The three ways a file can be absent are distinct:

- **Excluded by the applying configuration.** The applying configuration can remove the path from the set one invocation discovers, so a directory-scoped run need not see a file another invocation includes. The exclusion and direct-path rules are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes) for Ruff and in its Pyright section. Observable: the path is absent from one invocation's probe or configured set and present under a different invocation or configuration.
- **Not discovered from the argument the tool received.** The invocation may pass a different path, a narrower directory, a configuration that changes the roots, or an argument the shell altered. Configuration and discovery rules are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-configuration-discovery) for Ruff and in its Pyright section. Observable: reproducing the recorded effective argument list and working directory changes the probe's set.
- **Not reached by the tool at all.** The file lies outside the analyzed or collected program, so the invocation never examined it. For Pyright 1.1.414 the analyzed program and its resolution are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#pyright-modes-and-configuration); for pytest 9.2.0 collection membership belongs to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults. Observable: the file is absent from the analyzed or collected set under the direct arguments the tool accepts, and no configuration root or resolution path reaches it.

Presence has its own reading. A file present in the set was analyzed by that invocation; confirm the command completed with the expected options and record any suppression, but do not treat presence as evidence that a different command, tool, or mode checked it.

Two limits bound this diagnosis. It explains scope, not quality: a missing file was not checked, and its absence is not a verdict on its content. Pyright 1.1.414 documents no file-list probe in the inspected configuration and command-line sources, so its read set can be established only from configuration and resolution evidence; do not invent a Pyright command or infer that an absent diagnostic proves the file was read.

## Read Set Versus Diagnosed Set

The read set is every file an invocation opened or analyzed for its purpose. The diagnosed set is the subset on which the tool reported, or could report, a diagnostic after exclusions, suppressions, and import resolution. A clean result speaks for the diagnosed set, not for the read set and not for the repository.

For Pyright 1.1.414, a file can be read for type information while receiving no diagnostic, so a green run does not show that every read file was checked under the rules a reader assumes. The selection and suppression settings that separate the two sets are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#pyright-modes-and-configuration), and the checker-coverage bound is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#suppression-scope`.

For Ruff 0.17.3, the read set is the invocation's target set; a file that a different tool read to resolve an import is not thereby linted. Which files discovery selects is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes).

For pytest 9.2.0, the reported set is the collected item list, not the production modules imported while running them; how collection determines that set belongs to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults. For coverage.py 7.17.2, the reported set is the measured universe recorded by the run, not every module the interpreter loaded; what that universe counts is stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`.

The practical rule follows: a file that was read without receiving a diagnostic was not thereby checked for a rule, mode, or filter it was not subject to. Record the two sets separately whenever they differ.

## When A Pattern Matches No Files

An empty target set is not a passing check of the intended source. A green exit over zero selected files establishes nothing about any file the project meant to check, and a report that omits the empty set misrepresents the run.

No inspected source states a universal outcome for a positional path argument that matches no files, and this page does not assert one. Record the effective argument list, the selected file or item count, and the observed empty analyzed set. If the installed version's behavior was not observed, state that it was not verified rather than inferring a success or an error. Record the argument actually received; the shell-expansion context is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes).

## Distinguish Diagnostics From Writes

A command's label does not establish its effect. Inspect the tool, flags, configuration, plugins, and wrapper before calling an invocation non-writing.

- Ruff 0.17.3: `ruff check` reports diagnostics and may create or update its cache. `ruff check --fix` applies fixes and writes source. `ruff format` rewrites source, while `ruff format --check` reports differences. `--add-noqa` writes suppression comments into source and is outside a diagnostic-only request. How a fix is classified is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#fix-safety-as-an-intent-label).
- Pyright 1.1.414: reports diagnostics and summary counts; it does not rewrite analyzed source. A requested report file is a separate destination to authorize.
- pytest 9.2.0: a run executes project code, fixtures, plugins, and any external integrations they reach, and writes caches and plugin artifacts. `--collect-only` does not execute test bodies, but it imports modules and can have effects; it is not proof that nothing ran.
- coverage.py 7.17.2: `coverage run` writes the `.coverage` data file; `coverage report`, `coverage json`, and `coverage html` read data and print or write a report artifact; combining and pytest-cov runs write data as well.

Fix safety is an intent label, not proof. A Ruff safe classification states an intention to preserve behavior; it does not cover whether the fixed code matches project intent, whether a reviewer would accept the change, or whether the formatter would rewrite the result. The classification rules are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#fix-safety-as-an-intent-label). Treat every write, including caches, coverage data, and report artifacts, as an effect that needs its destination authorized separately from a diagnostic run.

## What A Pass Or A Fail Concludes

A green result establishes that one selected program completed and reported no diagnostic its configuration asked it to report on the set it analyzed. The conclusion is bounded by the tool and version, the resolved configuration and mode, the analyzed set, and any suppression in force. It does not establish that a changed file was in the set or that the code behaves correctly at run time. What a green type check covers and what `py.typed` obliges are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.

A failing result is not one thing. Separate a tool or configuration error, a reported diagnostic, and a test failure from skips, unavailable tools, deferred checks, and inconclusive work. A non-pass is not automatically a defect count, and an invalid configuration means the run did not evaluate the intended program.

A pytest 9.2.0 pass establishes only that the executed items' assertions held; it does not establish that every intended case was collected. A coverage.py 7.17.2 percentage establishes execution over the measured universe. What the percentage counts, how its printed numbers relate, and how it compares across modes or providers are stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`. Coverage invocation and any configured gate belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate.

An empty target set concludes nothing. Report it as an empty set rather than as a pass.

## Report Fields

Record these fields for every relevant check:

- tool and version when known, or an explicit unknown;
- exact command and effective argument list, including flags, quoted or expanded globs, and working directory;
- resolved configuration files and the scope each governs;
- analyzed or collected set and how it was established;
- mode: diagnostic-only, fix preview, or mutating;
- files read and files diagnosed when the two sets differ;
- result: diagnostics, failures, skips, unavailable commands, deferred checks, and inconclusive work kept distinct;
- write status and destinations, including caches, coverage data, and report artifacts;
- selected count and no-match behavior when the set is empty;
- configuration or evidence gaps that limit the conclusion;
- for pytest and coverage, the collected count, measured source universe, test-file inclusion, exclusions, line or branch mode, configured threshold, and report artifact.

State when a scope-relevant value could not be verified rather than inferring it. The field list is a report contract, not evidence that any field was correct.

## Worked Cases

**Scope: two tools, two sets.** A repository contains `src/pkg/generated/client.py`. A directory-scoped Ruff 0.17.3 check reads it and reports a finding under a selected rule, while a Pyright 1.1.414 run leaves the generated directory outside its analyzed program and never examines the file. The two results are consistent because they describe different sets. The Pyright green run says nothing about the file, and the Ruff finding does not show that the program fails to type-check.

**Missing file, excluded by configuration.** A project's applying configuration leaves `generated/` out of the discovered set. A developer names `generated/client.py` directly in a second invocation and sees findings, while the CI command over a directory does not. The two invocations legitimately select different sets; which form of argument overrides an exclusion is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes). Diagnose the exact invocation and resolved configuration before changing the exclusion, and report the analyzed set rather than the count alone.

**Missing file, not reached by the tool.** A module sits outside Pyright 1.1.414's analyzed program. A green Pyright run therefore says nothing about it. Confirm the configuration and the resolution evidence the owner page states, then add the path or the import if the project intended coverage; do not read the green result as a verdict on the module. The equivalent pytest case is a test item outside the collected roots, which `pytest --collect-only -q` omits; collection causes belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults.

**Missing file, changed argument or context.** The same module is absent from a root-level `ruff check .` and present in a command run from `packages/app` with its own configuration. Repeating the recorded command and working directory changes the probe's set; the discovery and configuration rules that produce the difference are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-configuration-discovery). The difference diagnoses the invocation, not the file.

**Read but not diagnosed.** A Pyright 1.1.414 run reads a module for type information but reports no diagnostic for it because its diagnostics are suppressed, so the read set includes a file the diagnosed set does not. The selection and suppression settings are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#pyright-modes-and-configuration), and the checker-coverage bound is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#suppression-scope`. A green run speaks for the diagnosed set; it does not show that every read file was checked under the rules a reader assumes.

**No pattern matches.** The recorded invocation selects an empty analyzed set; the observed count is zero. The inspected 0.17.3 documentation does not state what a positional path that matches no files does, so the page does not assert an error, a success, or an allowed empty result. The report records the effective argument list, the zero count, and whatever behavior was observed, or states that it was not verified; a green exit over the empty set is not a pass over the intended source.

**Report versus write.** A wrapper runs `ruff check --fix` after a plain `ruff check`. The first command reports; the second both reports and writes fixes. Separately, replacing `pytest --collect-only` with `pytest --cov` changes the effect from a collection probe that imports modules to a test execution that also writes coverage data. Treat each write as a separately authorized effect.

**Pass and fail conclusions.** A green Pyright 1.1.414 run accompanies a type error inside an unannotated function body. The pass is a statement about the analyzed typed region, not about the body; the checker bound is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program` rather than restated here. A red Ruff 0.17.3 run that contains one reported diagnostic and one invalid-setting message supports a diagnostic conclusion and a configuration-error conclusion separately, not a single defect count.

## Failure And Diagnostic Inventory

- A changed file never appears in a diagnostic, but naming it directly produces one. It was outside the invoked set; treat the result as a scope gap, not a file verdict.
- A file reports when named directly but not under directory discovery. The two invocations selected different sets; compare the recorded invocation and resolved configuration against the owner page's discovery rules rather than changing the file.
- A check prints zero selected files and exits green. The target set was empty; report the empty set and the observed no-match behavior instead of a pass.
- A wrapper's result differs from the documented project command. Compare the actual binary, working directory, arguments, and resolved configuration before changing a rule or path.
- A diagnostic-only request leaves modified source or new files. A fix, format, suppression-generation, or report destination was in effect; stop and treat the write as unauthorized.
- A pytest pass omits a test module the project expected. The item was not collected; collection causes belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults.
- A coverage percentage moves with no source edit. First establish the measured universe and line or branch mode; the recording model is stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`, and invocation and gate configuration belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate.
- A green type check accompanies a wrong operation inside an unannotated body. The typed region did not include the body; the checker bound is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.

## Limits And Evidence

The Ruff statements hold for 0.17.3. Which files its discovery selects and how a fix is classified are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes) and its [fix-safety section](tool-configuration-and-target-selection.md#fix-safety-as-an-intent-label). The outcome of a positional path that matches no files is not stated in the inspected 0.17.3 documentation, so it is reported as an empty-set field and not asserted as an exit behavior.

The Pyright statements hold for 1.1.414. Its analyzed program, mode, and import resolution are stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#pyright-modes-and-configuration). No documented file-list probe exists in the inspected configuration and command-line documentation, so this page names that absence and claims no Pyright read-set command; a JSON summary is not a read-set list. The statements are cited from the 1.1.414 repository documentation and make no claim about a rendered documentation site.

The pytest statements hold for 9.2.0 and cover the collected set and the collection probe only. Collection resolution, import mode, fixture lifecycle, and drop diagnosis belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns those collection mechanics. No single-interpreter default is asserted here, and the collection probe is not presented as effect-free.

The coverage statements hold for 7.17.2 and cover the measured universe as a scope fact. What a coverage number counts is stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`; invocation, source selection, branch mode, and threshold configuration belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate.

The checker-coverage mechanism behind a green type check is documented for mypy and is not transferred to Pyright. Mypy's documentation available on 2026-11-16 describes `--strict` as a flag subset, unannotated bodies as unchecked by default, and `Any` and suppression as boundary mechanisms; those statements describe mypy. Pyright's strict mode and diagnostics are its own, and a claim about which diagnostics a Pyright mode adds needs Pyright evidence, not the mypy model. What a green type check covers and what `py.typed` obliges are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.

The effective argument list must be recorded; the shell-expansion context is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ruff-file-discovery-and-exit-codes). Version behavior can also change between releases, so the installed tool and project configuration govern over these examples; no universal exit code, threshold, target set, or cross-tool matrix follows from them.

## Ownership And Routing

This page owns the cross-tool role inventory, target-set establishment, the ordered missing-file diagnosis, the read-versus-diagnosed distinction, the no-files-matched report rule, the per-tool effect inventory, the report field list, and the bound on what a pass or fail concludes. It states no numbered procedure, configures no tool, and authorizes no write.

- Ruff and Pyright configuration resolution is stated in [Tool Configuration And Target Selection](tool-configuration-and-target-selection.md#ordered-inventory).
- What a green type check covers and what `py.typed` obliges are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.
- What a coverage number counts is stated in `python-project-reference -> reference/test-evidence-and-coverage.md#the-three-claims-a-test-run-supports`.
- Collection, import-mode, and fixture mechanics belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns collection inputs and the documented defaults.
- Coverage invocation and gate configuration belong to the `python-project-test-writer` operation, whose `Collection, Isolation, And Coverage` material owns coverage invocation and the configured gate.

A finding leaves this page for its operation owner:

- A production source defect exposed by a lint, type, or format result is a report for the `python-project-writer` operation.
- A test-file, collection, or coverage finding is a report for the `python-project-test-writer` operation.
- A dependency, lock, environment, or manager change belongs to the `python-project-dependencies` operation.
- An artifact, metadata, or consumer-facing declaration problem belongs to the `python-package-distribution` operation.

A quality configuration change stays with this workspace, but it is a separate outcome from a diagnostic run: identify the setting and file, explain its scope, obtain authorization, review the diff, and validate it with the installed tool. No route here repairs source, edits tests, changes a lock, or builds an artifact.

These routes name owners and grant no operation, tool, edit, permission, sequence, approval, or completion authority.