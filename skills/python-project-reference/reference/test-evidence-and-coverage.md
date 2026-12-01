# Test Evidence And Coverage

This page answers what a collected set, a passing run, and a coverage percentage each establish, and what coverage.py records and counts, so that a report is read as a measurement over a stated universe. It refuses the adjacent question of why a particular case was not collected, which copy of the code a run imported, what state a fixture shared, or why a percentage dropped; those are collection, import-mode, fixture-lifecycle, and drop-diagnosis mechanics, and this page routes to their owner instead of restating them.

## What This Page Uses, In Order

1. The three claims a test run can support, and the interpretation label that keeps them separate.
2. The recording unit: executed line events, branch arcs, and the data file.
3. Where possible lines and possible branches come from before anything executes.
4. Statement and branch arithmetic, including report numbers that do not reconcile.
5. Import-time `def` and `class` execution and the arc shape of a missing branch.
6. The arc-not-condition bound.
7. Comparability across modes, execution cores, and providers.
8. An observable diagnostic inventory and one worked case.

## The Three Claims A Test Run Supports

A collected set is the set of test items one invocation selected; it establishes which items that invocation put forward, and whether the set matches the intended suite is a collection question. A pass reports what the assertions in the executed items established. For a pytest 9.2.0 run, a green result therefore says that the executed cases' assertions held, and says nothing about a case the invocation did not select or about a requirement that no assertion expressed. A coverage.py 7.17.2 percentage is a different observation: executed measured items divided by possible measured items inside the measured universe, which establishes execution of those items and nothing about assertion quality. An interpretation drawn from those mechanics, not a quoted tool statement: a passing run and a coverage percentage are different claims, because one reports assertion outcomes over collected items and the other reports execution events over a measured universe. Neither is a defect rate, a contract, or a quality score, and neither converts into the other.

## The Recording Unit, Arcs, And Possible Items

Coverage.py 7.17.2 documents three execution cores: a C tracer and a Python tracer, both driven through `sys.settrace`, and a monitoring core that uses `sys.monitoring` on Python 3.12 and later ([coverage.py 7.17.2 execution](https://coverage.readthedocs.io/en/7.17.2/howitworks.html)). On the `sys.settrace` cores a trace function is invoked for each executed line, so the recorded unit is a line event. In branch mode the recorder additionally writes pairs of line numbers; coverage.py calls these arcs. The raw result is written to a `.coverage` SQLite database, which is recorded data rather than a verdict about behavior.

The denominator does not come from the same place. Coverage.py 7.17.2 derives possible lines from the compiled module's line-number table — the line positions recorded on the code object — then applies source analysis to remove items such as docstrings; it derives possible branches from the abstract syntax tree ([coverage.py 7.17.2 execution](https://coverage.readthedocs.io/en/7.17.2/howitworks.html)). A `def` or `class` header, an `if` line, and each destination of that `if` therefore enter the measured universe as static structure, whether or not a test reaches them. The measurement is the meeting of those two sources: runtime events in the numerator, statically possible items in the denominator.

The monitoring core is a separate mode with a documented capability gap. Coverage.py 7.17.2 states that this core disables an event once it has been seen, which limits branch and line measurement parity and is not confined to dynamic-context support. Two runs of the same tests on Python 3.12 or later can therefore record different event sets when one uses `sys.monitoring` and the other uses `sys.settrace`; the number carries the core that produced it.

## Statement And Branch Arithmetic

In line mode, coverage.py 7.17.2 counts possible executions as the executable statements minus the excluded statements, and reports the covered statements as a ratio of that total ([coverage.py 7.17.2 percentage calculation](https://coverage.readthedocs.io/en/7.17.2/faq.html)). Line coverage is therefore a ratio over statement opportunities only: a line either produced an execution event or did not.

Branch mode extends the calculation to the total number of possible branch exits. The same execution can consequently produce two different ratios, because the denominator now adds destinations that line mode never counted. Coverage.py 7.17.2 also documents an asymmetry in the report: a branch line that was never executed at all is counted once as a missing statement instead of as two missing branches. A missing-branch count is therefore not recoverable from a missing-line count, and the two report columns answer different questions.

The displayed numbers are not a reconciliation of the arithmetic. Coverage.py 7.17.2 states that the specific numbers shown in the text and HTML reports do not calculate out to the percentage shown; the JSON report exposes the component totals and summary keys from which the arithmetic can be recovered. A mismatch between the printed counts and the printed percentage is a reporting-format property, not evidence that the measurement is wrong, and the format used to quote a number should be recorded with it.

## Import-Time Execution And Arc-Shaped Gaps

Coverage.py 7.17.2 documents that `def` and `class` lines execute when the module is imported ([coverage.py 7.17.2 def and class lines](https://coverage.readthedocs.io/en/7.17.2/faq.html)). A measurement that starts after the import can therefore show a function body as executed while its `def` line is missing: the body ran, but the statement that created the function object ran before recording began. That pattern identifies the measurement start, not a defective test, and it is the clearest demonstration that a coverage total describes recording coverage rather than test-suite quality.

A missing branch is reported in arc shape, as a transition between two lines that did not occur ([coverage.py 7.17.2 branch measurement](https://coverage.readthedocs.io/en/7.17.2/branch.html)). Coverage.py 7.17.2 documents that `else` is not itself an executable line, so it is never listed as missing, and that a line never executed yields missing lines rather than missing branch destinations because no arc was possible from it. A conditional marked partial therefore has a different meaning from a line reported missing: the line ran and one of its documented destinations did not.

## The Arc-Not-Condition Bound

An interpretation drawn from the arc definition, not a quoted tool limit: branch coverage is arc coverage, not condition coverage. Coverage.py 7.17.2 records which line-to-line transitions occurred; it does not record which operand, comparison result, or combination of condition parts produced a transition. A compound condition can present both of its recorded destinations while only one combination of its parts was exercised, and the branch percentage will still read as complete for that line. This bound concerns input classes: the ratio counts paths between lines, not the values that selected a path.

## Comparability Across Modes, Cores, And Providers

A line percentage and a branch percentage from the same coverage.py 7.17.2 run are ratios over different counted item sets, so a change of mode is a change of measurement rather than a trend in behavior. A line total of 100% and a branch total below 100% can describe the same execution, because the second denominator includes destinations the first never counted.

The execution core is a second bound. Coverage.py 7.17.2 documents the `sys.settrace` and `sys.monitoring` paths without claiming identical results between them, and the monitoring core's once-seen event suppression is a documented difference rather than an implementation detail a reader can assume away. A percentage quoted without its core is a number from an unstated instrument.

The provider is a third bound. The arithmetic described above is coverage.py 7.17.2's own, and no inspected source extends it to another coverage implementation; another tool's percentage is computed under that tool's own rules, which this page does not document. A percentage does not travel between providers as though it named a property of the code, and a comparison across providers or modes is not established by the numbers themselves. This is a limit on what the ratio can be compared with, not a ranking of providers or modes.

## Worked Case: Every Statement Executed, One Branch Missing

The following function is illustrative and was not executed for this page:

```python
def choose_label(enabled):
    label = "off"
    if enabled:
        label = "on"
    return label
```

Take a coverage.py 7.17.2 measurement that starts before the module is imported, with the function called only as `choose_label(True)`. Every executable statement runs: the `def` line at import, `label = "off"`, the `if` line, `label = "on"`, and `return label`. Read in line mode, that measurement has five covered statements out of five and reports no missing line.

Branch mode reads that same measurement differently. It records the conditional's two destinations as arcs: one from the `if` line to `label = "on"`, and one from the `if` line to `return label`. Only the first occurs. The coverage.py 7.17.2 report marks the conditional partial and names the second arc as missing even though the line-mode report is complete. The illustrative arithmetic is six covered items out of seven possible ones — five statements plus two branch exits — or about 85.7%, against 100% in line mode. A text or HTML display need not show counts that reproduce that percentage, while the JSON totals expose the components.

Calling the function as `choose_label(False)` traverses the other destination and raises the illustrative coverage.py 7.17.2 branch ratio to seven of seven without changing the statement total. That records both destinations; it still does not establish that both outcomes were asserted, and under the arc-not-condition bound above it does not establish that other condition combinations or input classes were exercised.

## Failure And Diagnostic Inventory

- **A coverage.py 7.17.2 line-mode reading is 100% while branch mode marks the same conditional partial.** The line ran and one destination did not; read the missing arc, not a missing line.
- **A coverage.py 7.17.2 measurement shows a function body covered while its `def` or `class` line is missing.** The measurement began after the module import; the definition executed before recording.
- **An `else` never appears among missing branches.** Coverage.py 7.17.2 does not treat `else` as an executable line, so it is not mentioned in the report.
- **One missing statement appears where two missing branches were expected.** The branch line never executed, so coverage.py 7.17.2 counts it once as a missing statement.
- **The printed counts in a coverage.py 7.17.2 text or HTML report do not reproduce the printed percentage.** Those displays are not an arithmetic reconciliation; read the JSON component totals when the calculation matters.
- **A percentage moves with no source edit.** First establish whether the coverage.py 7.17.2 mode changed; if it did not, the question leaves this page for coverage invocation and its configured source set.
- **An unexecutable line is reported as executed.** Coverage.py 7.17.2 documents stale recorded data as able to produce that artefact; it is a property of the data file, not of the code.

## Limits And Evidence

This page reports documented mechanism from the coverage.py 7.17.2 and pytest 9.2.0 documentation; no test run or coverage measurement was performed for it, and every example is illustrative.

The page is bounded to CPython 3.11 and later with coverage.py 7.17.2, and the `sys.monitoring` core it describes exists only on Python 3.12 and later; the `sys.settrace` description covers the 3.11 branch. Nothing here states a threshold, a target percentage, or a defect rate, and no percentage is a contract or a prediction of escaped defects. The page does not describe invocation, configuration, collection, import mode, fixture lifetime, gate configuration, or drop diagnosis; those are configuration and collection mechanics with a different owner. Assertion strength is outside the measurement: a covered line records that the line executed, not that any assertion compared a computed value with an expected one.

## Ownership And Routing

This page owns the coverage recording model, branch arcs, the code-object and AST origins of possible lines and branches, statement and branch arithmetic, import-time execution, the arc-not-condition bound, and comparability. It states no procedure.

Collection, import-mode, and fixture mechanics — including why a run may omit a case and the drop diagnosis with its record list and readings — are stated in `python-project-test-writer -> reference/collection-isolation-and-coverage.md#diagnosing-a-drop-after-a-test-move`, the `Collection, Isolation, And Coverage` question.

Coverage invocation and gate configuration — the invocation surface, branch mode, the gate, and the source set — are stated in `python-project-test-writer -> reference/collection-isolation-and-coverage.md#coverage-invocation-and-the-configured-gate`.

Both routes are reading pointers; they grant no operation, tool, edit, permission, sequence, approval, or completion authority.
