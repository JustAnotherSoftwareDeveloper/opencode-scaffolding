# Collection, Isolation, And Coverage

This page answers why a test was not collected, which copy of the code a run imported, what state survives from one case to the next, and why a coverage total moved. Collection is discovery over roots, names, filters, configuration, and plugins. Isolation is fixture lifetime plus the state an importing interpreter shares plus what helpers and external services leave alone. Measurement is an invocation, a configured source universe, and a gate over that universe. The page refuses the adjacent question of which value is the oracle, what a double leaves untested, and whether an assertion would detect a wrong result; those are design questions stated in [Test Design And Measurement](test-design-and-measurement.md). A green count says nothing about which cases were collected, and a coverage percentage says nothing about assertion strength, so the three are reported as separate claims.

## What This Page Uses, In Order

1. The inputs that decide collection, with pytest's documented defaults for roots, recursion, and names.
2. Configuration resolution: which file and root govern the run, and why files are never merged.
3. Plugin loading order and the switch that suppresses installed plugins.
4. One worked omission with the collection-only evidence that finds it.
5. Import mode, and which copy of the code a run imports.
6. Parametrized cases as separate collected items.
7. Fixture scope: destruction points, one cached instance, and instantiation order.
8. The worked pre-`yield` failure, extended with reverse-order finalization.
9. The run's isolation boundary, helper limits, and shared-service resets.
10. The ordered pass-alone/fail-together read with two Python leak forms.
11. Capture layers and assertion-rewrite scope, then the process and command-line interface.
12. Coverage invocation and the configured gate.
13. Denominator drift and the drop diagnosis with its record list and three readings.

## Collection Inputs And The Documented Defaults

pytest 9.2.0 documents discovery as a set of defaults, and a report reads them as inputs rather than assumptions:

- Collection starts from `testpaths` when the configuration sets it, and from the current directory otherwise. A run with no path arguments therefore begins inside the configured roots; a path or node id given on the command line starts collection there instead.
- Directories are recursed into unless one matches `norecursedirs`.
- Files matching `test_*.py` or `*_test.py` are imported by test package name.
- `unittest.TestCase` subclasses are collected as well.

The section presents these as the standard discovery rules and points to the overrides for changing them.

For a pytest 9.2.0 run, six inputs decide whether a particular case is in the run, and all six are recorded before a count is interpreted: the exact invocation and its arguments, the working directory, the runner and its installed version, the configured root and file pattern, any positional or name filter, and the collected, skipped, and deselected counts the run reported. A missing case is usually a mismatch between one of those inputs and the file, not a defect in the test body.

## Configuration Resolution: First Match, Never Merged

pytest 9.2.0 determines `rootdir` and `configfile` from the command line and from the presence of configuration files. `-c` forces a file and its directory. Otherwise pytest takes the common ancestor of the existing path arguments and searches ancestors in this order: `pytest.toml`, `.pytest.toml`, `pytest.ini`, `.pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`, with `setup.py` as a fallback and the common ancestor as the last resort.

The order is not a preference. `pytest.toml` takes the highest precedence even when it is empty, `pytest.ini` comes next, and `pyproject.toml` matches only when it carries a pytest table. Options from several candidates are never merged; the first match wins. The header pytest prints names the `rootdir` and `configfile` that the run actually used, which makes that header the observation that settles a configuration question.

One exception qualifies that rule: under a documented version-dependent condition, a `pyproject.toml` with no pytest table can still become the configfile. The pytest 9.2.0 documentation records the condition against the 9.0 and 8.1 revisions rather than as a rule for every release, so record the installed release and read the header for the file that won.

## Plugin Loading Order And The Autoload Switch

pytest 9.2.0 loads plugins at startup in a fixed order:

1. It blocks `-p no:name` targets before normal argument parsing, including builtin plugins named there.
2. It loads builtin plugins.
3. It loads plugins named with `-p name`.
4. It loads third-party plugins registered through packaging entry points, unless `PYTEST_DISABLE_PLUGIN_AUTOLOAD` is set.
5. It loads plugin modules named in `PYTEST_PLUGINS`.
6. It loads `conftest.py` files per test path up to the `--confcutdir` limit, which defaults to the config file's directory or to `rootdir` when no config file exists.
7. It loads plugins declared in `pytest_plugins`.

The active plugin set is therefore a function of installed distributions and environment variables, not only of the project's own configuration: the same checkout can collect or execute differently on two machines that share a lockfile. pytest 9.2.0 also notes that some hooks cannot be implemented in non-initial `conftest.py` files because plugin discovery happens at startup, so a local plugin's reach is narrower than its file suggests.

## Worked Omission: A File Outside The Collected Set

A repository holds `tests/unit/test_ledger.py` and `tests/integration/test_export.py`. Its `pyproject.toml` sets `testpaths = ["tests/unit"]`. The developer runs `pytest` and reports a green result for the ledger work; `tests/integration/test_export.py` was never collected. The following transcript is illustrative and was not executed for this page.

```sh
pytest -q
# header: rootdir /work/acme, configfile /work/acme/pyproject.toml
# 14 passed
```

The first evidence is the header, not the count: the configuration file is the expected one, so the `testpaths` value is in force. The second is the collected set itself.

```sh
pytest --collect-only -q
# tests/unit/test_ledger.py::test_append
# ...
# 14 tests collected
```

Fourteen item ids, none under `tests/integration`. The omission is now a specific question about a specific input: the configured root excludes the directory, while the file name matches the pattern, no filter is applied, and the plugin set does not change discovery. The confirming evidence is one item id collected from the omitted path.

The retrieval is not a rename or a move. Naming the file explicitly on the command line collects it for that invocation; changing `testpaths` or adding a discovery pattern changes project configuration, which is an authorized configuration decision outside a test-only edit. Report the mismatch, the file, and the input that excluded it, and leave the layout decision with its owner. A collection error during import is a different observable from zero items: it is reported as an error and is never a pass.

## Import Mode: Which Copy The Run Imports

pytest 9.2.0 defaults to `prepend`. For each test module the mode computes a module name from the path, inserts the module's directory at the beginning of `sys.path` when it is not already there, and imports the module with `importlib.import_module`. The side effect is that the repository root also becomes importable, so a same-named installed distribution can lose to the checkout copy. `append` places the directory at the end of `sys.path` instead. `importlib` does not change `sys.path`; it derives unique module names from `rootdir` and adds the module to `sys.modules`.

In pytest 9.2.0, `rootdir` is not part of this mechanism. It is used for node ids and plugin state, and it does not modify `sys.path` or `PYTHONPATH`. A run started with `python -m pytest` also places the current directory at the front of `sys.path`, which is a second way the local checkout wins.

pytest 9.2.0 documents that `prepend` requires unique test module names when the tree is not arranged in packages, because each module is put in `sys.modules` after import. Two `test_helpers.py` files in unrelated directories can collide under `prepend` and not under `importlib`.

A flat-layout checkout holds `payments/` beside `pyproject.toml`, and a regular installation of a distribution named `payments` also exists in the environment. Under `prepend`, a run from the repository root imports the checkout copy, and the same test file run from any other directory imports the installed copy. The observation is the path, not the verdict: the interpreter under test reports `payments.__file__` from the directory the run used. Which layout makes a package importable from a checkout, and what an editable install exposes, are stated in `python-project-reference -> reference/runtime-and-importability.md`; this page only uses the consequence that a green run exercises one copy. The case is illustrative and was not executed for this page.

## Parametrized Cases Are Separate Collected Items

A parametrized test becomes one collected item per parameter set in pytest 9.2.0, so the count of items is the count of instances, and a table that produced fewer items than intended is a collection question rather than a pass.

Fixture parametrization interacts with caching. Because pytest caches one instance of a fixture at a time, a fixture parametrized over several values can be invoked more than once inside a single scope even though the scope is unchanged. A session-scoped fixture is therefore not a promise that construction happened exactly once across the session.

Which mark applies to which instance, and whether an instance's shared object identity is part of the behavior under test, is stated in [Test Design And Measurement](test-design-and-measurement.md). This page owns the collected-item count and the fixture-construction consequence.

## Fixture Scope: Destruction Points, Caching, And Order

pytest 9.2.0 defines five scopes by their destruction points:

- `function`: the instance is destroyed at the end of the requesting test function.
- `class`: destroyed after the last test in the class.
- `module`: destroyed after the last test in the module.
- `package`: destroyed after the last test in the package.
- `session`: destroyed at the end of the session.

pytest 9.2.0 creates a fixture when a test first requests it, not when the module is imported. It caches one instance of a fixture at a time, which is why a parametrized fixture may be created more than once within its scope. Scope therefore fixes when an instance is destroyed and how long it is reused; it does not fix how many times a parametrized fixture is constructed.

pytest 9.2.0 determines availability from the perspective of the test that requests the fixture. A class-scoped fixture is available only to tests in that class, a module-scoped fixture to every test in the module, and an `autouse` fixture only within its own scope. Instantiation order is decided by three factors: scope, dependencies, and `autouse`. Higher-scoped fixtures execute first. Names of fixtures and tests, where they are defined, the order they are defined in, and the order they are requested in have no bearing on execution order beyond coincidence. pytest tries to keep those coincidences consistent across runs, but the documentation states that this is not something to depend on.

The resource lifetime should explain the scope choice. An immutable catalog is reasonable to share for a session; a mutable transaction or a per-case working directory usually needs a shorter lifetime. Shared external services need an explicit reset or transaction boundary even when the fixture itself is function-scoped. Scope alone is not isolation.

## Worked Failure: Setup Raises Before `yield`

Suppose a fixture opens a file, performs additional initialization, and then yields it:

```python
@pytest.fixture
def prepared_log(tmp_path):
    stream = (tmp_path / "events.log").open("w", encoding="utf-8")
    initialize_log(stream)
    yield stream
    stream.close()
```

Assumptions: `pytest` is imported, and `initialize_log` is the project's setup helper. If initialization raises, this fixture never reaches `yield`, so its after-`yield` `close()` does not run. pytest unwinds fixtures that were already established; it does not run the unfinished teardown of the fixture that failed. A successful test of ordinary writes does not expose that failure.

Separate acquisition from the later failure-prone step:

```python
import pytest


@pytest.fixture
def log_stream(tmp_path):
    with (tmp_path / "events.log").open("w", encoding="utf-8") as stream:
        yield stream


@pytest.fixture
def prepared_log(log_stream):
    initialize_log(log_stream)
    return log_stream
```

Now `log_stream` is established before `prepared_log` initializes it. If initialization fails, teardown of the established fixture exits the context manager and closes the file.

pytest 9.2.0 finalizes fixtures in reverse order. It goes back down the list of fixtures in reverse order of setup: the last fixture to run during setup is the first to run during teardown. A `yield` fixture is implemented with `addfinalizer` behind the scenes, and finalizers run first-in-last-out. A finalizer added directly before a later raise still runs, so the resource it protects is released even when the next setup step fails. With three resources acquired in the order A, B, C, teardown runs C, B, A, and a failure after C's setup still tears down B and A.

Reason through that reverse order for every resource, and give each successful acquisition a cleanup path. Do not assume the pattern can undo an external operation whose outcome is itself uncertain. Validate the actual cleanup contract where it matters: induce initialization failure through the suite's supported seam, observe closure or release, and check that a subsequent case starts clean. Unreliable timing or test order does not make the failure appear.

## The Run's Isolation Boundary

pytest 9.2.0 documents an in-process run entry point, a subprocess entry point for programmatic runs, and parallel distribution as a plugin mode. The inspected documentation does not state in one sentence that a command-line invocation executes every test in a single interpreter, and this page does not assert that. What it does state is where shared state lives.

A module's top-level names, the module object, and its `sys.modules` entry belong to the interpreter that imported the module. A run that imports several test modules into one interpreter therefore shares those objects across items; a run that does not, does not. This page labels the isolation claim an inference: treating module-level state as run-scoped follows from the import mechanism, and it is not a documented promise about the runner. Record the entry point and whether a distribution plugin was active instead of assuming a process count. The mechanism behind `sys.modules` identity and reloading is stated in `python-project-reference -> reference/runtime-and-importability.md`.

Fixtures do not reset that state. A function-scoped fixture gives each test a fresh instance of what the fixture builds; it does not give the test a fresh interpreter, a fresh import cache, or fresh module globals.

pytest 9.2.0 documents these limits for the isolation helpers:

- `tmp_path` provides a path unique to each test function. It does not isolate a global database, a process, a remote service, or a clock.
- `monkeypatch` undoes its supported changes after the requesting test or fixture. It restores the binding it changed, and a module that already imported the name keeps its own reference to the original object.
- Restoring a working directory, an environment variable, or a module attribute is the responsibility of the code that changed it; a helper call is not automatic cleanup for a change made without it.

A shared external service is a boundary of its own. Even with a function-scoped fixture, a service keeps state across tests unless the test opens a transaction that is rolled back, uses a unique schema or namespace per test, or resets the service before asserting. Record which of those boundaries the suite uses; a passing test alone does not show that the boundary exists.

## Passes Alone, Fails With Neighbors

Two cases that pass alone and fail together are the standard leak signal. The evidence contrast is three results read against one another: each file's result under the same command shape, filters, plugins, and working directory; the combined result when both files run in one invocation; and the report from running the pair again with the order reversed. If the pair is red in one order and green in the other, the shared mutable value is the first suspect. Two Python forms cover most reports.

The first form is a path resolved relative to the working directory while another case changes that directory. A fixture or test that opens `"data/rates.csv"` depends on where the run started; a later case that calls `os.chdir()` without restoring it changes what the relative path names. A fixture that restores the directory, or a path built from a module location rather than the process directory, removes the coupling.

The second form is an environment value set without restoration. `os.environ["RATES_MODE"] = "fixture"` in one case changes what a later case sees. A helper such as `monkeypatch.setenv()` restores the previous value after the requesting test, and `monkeypatch.delenv()` removes one. A test that asserts a default while the leaked value is still set fails for the leak rather than for the default.

Module-level state and `sys.modules` entries are a third suspect in the same read: a mutation of a module attribute persists across cases. If the failures still correlate when each file runs in a separate interpreter, look outside the interpreter: a fixed port, a shared temporary path, a service-level singleton, or a stale artifact is the boundary that leaked.

## Capture Layers And Assertion Rewriting

pytest 9.2.0 captures `stdout` and `stderr` during test execution. The default capture method is at the file-descriptor level, which is why output from a subprocess started by a test is also captured; `--capture=sys` captures Python-level writes instead, `tee-sys` reports and passes output through, and `-s` disables global capture. `stdin` is replaced by a null object during capture, and output from a failed test is reported with its traceback.

The fixtures observe different layers. `capsys` captures writes to Python's `sys.stdout` and `sys.stderr`; `readouterr()` snapshots what has been captured so far and keeps capturing, and the streams are restored after the test. `capfd` also captures writes to the operating system's output descriptors, including writes from a subprocess. `capsysbinary` and `capfdbinary` return bytes, and `disabled()` turns a fixture's capture off for a block. A capture fixture takes precedence over the global capturing configuration, so a test using `capsys` still receives captured output when `-s` disables global capture. "Capture disabled" and "no output available" are therefore different states.

The pytest-xdist plugin documents that `-s`/`--capture=no` does not work in its mode. An assertion that depends on disabled capture is not portable to a distributed run, and the plugin limitation is not evidence about the default mode.

Assertion rewriting is a collection product in pytest 9.2.0: only the test modules its collection process discovered are rewritten, and an assertion in a supporting module is not. `register_assert_rewrite("package.helpers")` enables rewriting for an imported module before it is imported, `PYTEST_DONT_REWRITE` in a module docstring disables it for that module, and `--assert=plain` disables it globally. Rewriting is an import hook that writes `.pyc` files, so it can interfere with code that manipulates the import machinery; the rewrite changes failure detail, not pass or fail semantics, and the executed-versus-checked question is stated in [Test Design And Measurement](test-design-and-measurement.md).

## Process And Command-Line Cases

For a process or command-line case, assert the observable interface: arguments, exit status, output streams, and the environment and working directory that matter. CPython 3.11 and later document `subprocess.run()` as returning a `CompletedProcess` with `returncode`, `stdout`, `stderr`, and `check_returncode()`; `capture_output=True` sets both streams to pipes, `check=True` raises `CalledProcessError` on a non-zero status with the arguments, return code, and captured output attached, and `env` replaces the inherited environment rather than extending it. Streams are bytes unless `text`, `encoding`, or `errors` is given. Assert the executable the run resolved rather than a name looked up on `PATH`, and build the environment from the current one plus explicit overrides so the case does not depend on the developer's shell.

A subprocess that writes to descriptors is invisible to `capsys`; use `capfd` or assert on the completed process's captured streams. A case that asserts only an exit code can pass while the wrong stream carried the message.

## Coverage Invocation And The Configured Gate

A coverage run has five separate settings, and a report that omits one is not reproducible: the invocation, the source set, the metric, the gate, and the data file.

The invocation selects the measured source — a `--cov` target in the pytest coverage plugin, or a `source` setting in coverage.py 7.17.2 configuration. `source` and `include` do not compose: coverage.py 7.17.2 documents that `include` is ignored when `source` is set, and `source_pkgs` and `source_dirs` refine `source` rather than replacing the precedence rule. The metric is line or branch, selected by the project's configuration or invocation; the two are different denominators. The gate is the project's configured failure threshold (the `fail_under` setting in the coverage.py 7.17.2 report configuration), compared against the total for that measurement. The data file records what ran; a report regenerated from old data cannot show what a new test executed.

A threshold is a configured gate for one measurement, not an externally established quality target. Passing it says the configured ratio met the configured floor over the configured universe. It does not say the assertions detect wrong results, it is not a defect rate, and it does not transfer to another mode, source set, provider, or execution core. This operation preserves the project's gate and does not introduce, raise, or lower one. Changing the gate or the measured source is a configuration decision with its own authorization and owner; it is the configuration question routed under [Ownership And Routing](#ownership-and-routing).

## Denominator Drift

Coverage.py 7.17.2 measures execution over a universe it derives from configuration and code. A total moves when that universe moves, even if no test changed.

- Adding a source root makes modules eligible that were previously unmeasured. Unexecuted modules enter the denominator, so the total falls without any covered item changing.
- Setting `source` names importable packages or directories to measure whether or not a test imports them. Coverage.py 7.17.2 recommends including tests; a production-only report serves a different purpose and is a different universe.
- An exclusion removes statements from the denominator, and excluding a conditional destination removes a branch opportunity. A higher total after an exclusion is not evidence of better testing.
- Report-time filters cannot add data that was not collected, and a data file carried over from an earlier run describes the earlier execution.
- A change from line mode to branch mode is a change of measurement, so the two totals are not a trend.

The recording model behind those rules — executed line events, arcs, the code-object and AST origins of possible items, and the arithmetic that makes printed counts disagree with a printed percentage — is stated in `python-project-reference -> reference/test-evidence-and-coverage.md`. This page uses the consequence that a percentage is relative to its configured universe.

## Diagnosing A Drop After A Test Move

Record the measurement before comparing anything:

- the exact invocation and its arguments;
- the working directory;
- the pytest and coverage.py versions, and the execution core when the coverage release reports one;
- the collected, skipped, and deselected counts;
- the source set and source roots;
- the include patterns, filters, and exclusions;
- the metric: line or branch;
- the configured threshold;
- whether old data was removed before the run; and
- the report artifact that carries the number.

Then read three explanations in order, because the first that fits removes the need for the next.

1. **The collected set differs.** The item ids or the count changed, so a different set of tests ran. A move, a rename, a filter, or a changed discovery root explains the difference before coverage arithmetic is involved.
2. **The source universe differs.** The source set, an include pattern, an exclusion, or a configuration file changed, so the denominator changed while the tests stayed the same.
3. **A covered item lost execution.** The same items ran, but the code they reached is a different copy or a different module set. Under pytest 9.2.0's `prepend`, a moved test's directory is inserted at the front of `sys.path` and its module name is derived from the new path, so relative imports and module identity can resolve differently. Compare the executed module paths, not only the percentage.

Only after those readings should the change be attributed to the test edits. Collect a fresh run before comparing two reports, and use missing lines or arcs as investigation leads rather than as a verdict. A covered line records execution; it does not record that an assertion compared the computed value with an expected one. Do not add an exclusion or change the denominator to improve a total in a test-only task.

## Failure And Diagnostic Inventory

- A run reports no tests while the file is present: one of the six collection inputs excluded it, or collection raised an import error. Read the header, the collected item ids, and any error.
- The header names a `rootdir` or `configfile` other than the intended one: the candidate order, a `-c` argument, or the version-dependent `pyproject.toml` exception decided it.
- A plugin's fixture is missing on one machine but present on another: the entry-point plugins or `PYTEST_DISABLE_PLUGIN_AUTOLOAD` differ, not the test.
- Two test modules with the same basename behave differently under `prepend` than under `importlib`: the derived module names can collide, or the path insertion changed which copy was imported.
- A test passes in the checkout and fails against the installed distribution: the run imported the checkout copy. Record the module path.
- A fixture raises before `yield` and its resource leaks: the after-`yield` teardown never ran. Split acquisition from the failure-prone step, or register a finalizer before the risky call.
- Two cases are green alone and red together: the ordered read applies. Suspect the working directory, an environment value, or module-level state.
- `capsys` shows nothing while a subprocess wrote output: the writes went to file descriptors, which only `capfd` or the completed process's captured streams observe.
- `-s` produces no output in a distributed run: the plugin documents that the option does not work in its mode.
- An assertion in a helper module shows no expression detail: the module was not rewritten. Register it for rewriting or accept the plain assertion message.
- A total falls after a source root is added: unexecuted modules entered the denominator. No test regressed.
- A total rises after an exclusion: a statement or a branch opportunity left the denominator. The suite did not improve.
- Printed counts do not reproduce the printed percentage: the text and HTML displays are not an arithmetic reconciliation. Read the JSON component totals.
- A percentage moves with no test or source edit: check the mode, the source set, the excluded set, and whether the data was fresh before reading it as a regression.

## Limits And Evidence

This page reports documented mechanism from the pytest 9.2.0, coverage.py 7.17.2, and CPython 3.11+ documentation; no test run, collection, or coverage measurement was performed for it, and every example is illustrative.

The pytest 9.2.0 pin follows this page's existing citations; the pytest pages examined state no release marker, so the pin must be checked against the project's resolved pytest version before a claim is applied to a different release. The `pyproject.toml` exception is explicitly version-dependent. The coverage rules are coverage.py 7.17.2's own and do not extend to another coverage provider. The xdist limitation is stated by that plugin and says nothing about the default mode.

Custom collectors, other test frameworks, and non-pytest runners are outside this page. Fixture and session descriptions are bounded by the documentation: they do not describe thread or process semantics for distributed runs. Coverage invocation is bounded to what the configured invocation records; this page neither prescribes a threshold nor claims that a passing gate establishes test quality.

The pytest 9.2.0 documentation describes an in-process entry point, a subprocess entry point, and parallel distribution as a plugin mode, but it does not state a single-interpreter default for a command-line run. This page therefore describes module-level and `sys.modules` state as a property of the importing interpreter and states no process-count promise.

## Ownership And Routing

This page owns collection roots and names, configuration first-match, plugin loading order, import mode, parametrized collected items, fixture scope and finalization, the run's isolation boundary with helper and shared-service limits, capture layers, assertion-rewrite scope, coverage invocation and the configured gate, denominator drift, and the drop diagnosis. It interprets mechanics; it authorizes no edit and claims no completed run.

- Which value is the oracle, what a double proves, whether an assertion detects a wrong result, and which mark or object identity belongs to a parametrized instance are stated in [Test Design And Measurement](test-design-and-measurement.md).
- The coverage recording model, arcs, possible lines and branches, arithmetic, import-time execution, and comparability across modes and providers are stated in `python-project-reference -> reference/test-evidence-and-coverage.md`.
- `sys.path` order, src and flat layout, `sys.modules` identity, namespace packages, editable exposure, and compiled-extension finders are stated in `python-project-reference -> reference/runtime-and-importability.md`.
- Changing the configured coverage gate or the measured source, standalone quality configuration, and check scope are stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#pytest-and-coverage-report-scope`, the `Tool Configuration And Target Selection` question.
- A production defect exposed by a valid expectation, and the coupled regression that repairs it, belong to the production-change operation; this page routes no edit.

Every route is a reading pointer. None grants an operation, tool, edit, permission, sequence, approval, or completion authority.
