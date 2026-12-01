# Method And Decision Order

Two sources can disagree about a Python source choice without being equally good evidence, and a preference can be stated as firmly as a language rule. This page answers how to separate a hazard from a convention and how to settle a style conflict from evidence a repository can inspect. It refuses the adjacent question of which formatter, linter, or checker to adopt, and how to configure one; that question belongs to the quality workflow.

The order below is a reading order, not a vote count. Apply it after the disputed statement has been classified, because a hazard and a convention fail differently: a hazard is settled by its mechanism and version, while a convention is settled by the scope that states it and the contract that outranks it.

1. Separate a hazard statement from a convention statement.
2. Read the five conflict sources in a fixed order.
3. Apply that order to one public parameter rename.
4. Bound what a green formatter run establishes.
5. Bound what a green lint or type-check run establishes.
6. Keep the public-API decision separate, correct the common misreadings, and pin each claim's limit.

## Separate Hazards From Conventions

A **hazard** statement describes an observable consequence under a named version, mode, or configuration. Indentation defines block structure, so a file with ambiguous indentation is rejected by the parser. A keyword call binds by parameter name, so renaming the parameter changes which calls succeed. A formatter rewrites layout in its configured mode. A checker reports or stays silent on the files it analyzed. A hazard binds because a reader can observe the consequence: the code imports, calls, formats, or checks in a particular way. Its limit is the version, mode, or configuration in which that observation holds.

A **convention** statement describes a preference whose rationale is reader comprehension, consistency, tooling compatibility, or churn avoidance. It binds only the publisher or codebase that states it. PEP 8 gives conventions for the standard library and says consistency within a project outranks the guide ([PEP 8](https://peps.python.org/pep-0008/)); the [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html) and [numpydoc](https://numpydoc.readthedocs.io/en/latest/format.html) describe their own house or ecosystem choices. A project's own guide binds that project. None of them becomes a hazard because it is detailed or widely copied.

The separator is a test: **what would I observe if the statement were false, and under which version, mode, or configuration?** A hazard has an answer that can be checked. A convention has an audience and a scope instead. A sentence with neither — "prefer this because it is cleaner" — is a preference in search of a rationale, and it cannot settle a conflict on its own.

Classification decides what may override the statement. A convention yields to a project's approved guide, to a caller contract, and to any hazard it contradicts. A hazard does not yield to a majority of neighboring files or to a publisher guide: if a rename breaks keyword callers, four modules that use the new name do not make the break smaller. The reverse is also true: a hazard about layout does not decide a naming question, and a formatter's green result does not make a name appropriate.

Documentation sits on the line rather than above it. A comment states an intent and does not enforce it; a docstring is text the toolchain can read, not a runtime guard. A documented promise that diverges from behavior is a defect in the promise or the code, not a style preference. Comment and docstring mechanics are owned by the comments page routed below.

## Read Conflict Evidence In Order

Use this order when the disputed choice is a convention, or when a hazard and a convention are mixed in one suggested change. If the dispute is purely a hazard, the mechanism and its version settle it and no ordering is needed. Otherwise read from the most mechanical and local evidence to the most binding:

1. **Formatter output.** What the installed formatter does to the selected files under the effective configuration and mode. It establishes layout; it does not choose names, comments, module design, or API shape.
2. **Effective lint and checker configuration.** Which rules, modes, target version, suppressions, and files are in force, and what the invocation reports. A documented rule is not an adopted rule; configuration resolution is owned by the quality workflow.
3. **Neighboring maintained code.** What comparable modules and call sites currently do. It establishes local practice and locates affected callers; it is not proof that the pattern is deliberate, current, or promised.
4. **Attributed publisher guide.** What a named publisher recommends inside its stated scope. It supplies candidate conventions; it does not bind another codebase.
5. **Caller or API contract.** What the project promises a consumer: the import path, accepted arguments, return behavior, errors, side effects, and any advertised typed surface. This source governs the outcome, because it is the only one that can turn a style edit into a caller-visible break.

The order widens scope and rises in authority. The first two sources are mechanical and local, the third is observational, the fourth is external and scoped, and the fifth is binding. A contract can veto a change; it cannot tell you what the formatter will emit. A guide can propose a change; it cannot veto one. A neighboring file can show that a pattern exists; it cannot show that the pattern is correct.

Record what each source establishes and what it leaves open. When the contract is unknown or the repository is inconsistent, describe the competing evidence and leave the choice to the owner who decides; do not invent a house rule or let the most emphatic source win by volume.

## Walk One Public-Rename Conflict

A package exports this function:

```python
# catalog.py
def lookup_label(key: str | None) -> str:
    ...
```

Illustrative; not executed. Callers use `lookup_label(key=record.key)`. A reviewer proposes renaming the parameter to `label_key` for readability, citing PEP 8 and two newer modules that use longer parameter names. Work each source in order and record its actual contribution.

- **Formatter output contributes layout only.** A `ruff format` run reprints the signature at the configured line width and leaves the identifier as written. Its green result says the file matches configured layout; it neither proposes nor blocks the rename, and a file the formatter left alone is not evidence against the change.
- **Effective lint and checker configuration contribute what is enforced.** The project's selected Ruff rules check argument-name case; no enabled rule distinguishes `key` from `label_key`. The checker configuration decides whether a caller is checked at all and with what coverage; where a client is checked against the declared signature, a rename changes what that client is checked against. Both are configuration facts about this invocation, not a readability verdict.
- **Neighboring code contributes local practice and call sites.** Four modules call `lookup_label(key=...)`; two newer modules use longer parameter names. That shows current usage and a local drift. It does not establish that `key` was promised to callers, and it does not make the newer style the project rule.
- **The publisher guide contributes a scoped rationale.** PEP 8 recommends lowercase function names with underscores to improve readability, and its consistency section gives a project's own conventions precedence ([PEP 8: Function and Variable Names](https://peps.python.org/pep-0008/#function-and-variable-names), [PEP 8: A Foolish Consistency](https://peps.python.org/pep-0008/#a-foolish-consistency-is-the-hobgoblin-of-little-minds)). The recommendation supports a readable name; it does not establish that `key` is unclear or that a public name may change.
- **The caller contract contributes the decisive constraint.** In Python 3.11+, a keyword argument binds by name. After the rename, a caller that passes `key=` raises `TypeError`, and a checked client sees a different signature. A keyword call relies on the accepted parameter name, so the proposed edit is a caller-visible API change, not a style cleanup.

The order changes the answer. If only the guide and the neighboring files were read, the rename would look like a reasonable consistency improvement. The formatter and lint configuration show that neither tool decides it; the call sites locate the break; the contract then makes the decision: do not rename the public parameter as a style change. If the project wants the new name, the API owner decides whether the promised name may change and which deprecation process applies. The evidence assembled here does not authorize that edit, and a green style run after the rename would not make it compatible.

## Bound What Green Runs Establish

A green result describes an invocation, not a program. Read the tool, version, configuration, mode, and analyzed set before reading the color. The two subsections keep formatter evidence separate from diagnostic evidence.

### A Green Formatter Run

`ruff format --check` exits non-zero when a selected file would change, and a write run rewrites selected files in place ([Ruff formatter](https://docs.astral.sh/ruff/formatter/)). A green check therefore establishes one bounded fact: every selected file already matches the installed formatter's configured layout, under that formatter version and configuration.

It does not establish that the files are lint-clean, type-correct, or tested, and it is not a review of the change's behavior; layout conformance is the only property it reports. It says nothing about files outside the selected set, such as generated, vendored, or excluded paths. It says nothing about names, comments, module design, or API shape. It is also not a universal style verdict, because the documented style surface is limited to choices such as quote style, indentation, line endings, and line width, and the result is relative to those settings. A formatter may leave a line that a linter reports because wrapping is best-effort, so a green format with a lint finding is a coherent result rather than a tool failure. A write run is a layout rewrite; review its diff as layout, not as a design review.

### A Green Lint Or Type-Check Run

A green `ruff check` establishes that the named invocation reported nothing on the files it analyzed, under the rule set and target version its configuration records ([Ruff linter](https://docs.astral.sh/ruff/linter/)). A rule set and a target version are configuration facts a report must record, and selection bounds the result: only the analyzed paths are covered. The result does not establish compliance with rules the project did not enable, correctness in unselected files, runtime behavior, or API compatibility. It is narrower than "the code is clean."

A green type check establishes that the named checker invocation accepted the code it analyzed, at the version, mode, and target that invocation records. Its result is evidence for that invocation, not for the program: selection bounds which files it covers, and annotation coverage is the category that bounds how much of those files it can diagnose. What the coverage rules are, and what an annotation does at run time, is stated by the owner pages routed below, not restated here.

## Keep The Public-API Boundary Separate

A source-style change becomes an API change when it alters an exported name, an accepted parameter name, a return or error, a documented side effect, or a declared annotation that checked clients consume. Keep the readability judgment separate from the promise. A rename or export change is a caller-visible change; the public-API promise, the deprecation policy, and the warning channels are stated by the reference API owner routed below.

An annotation can be a static contract for a checked client even though the runtime does not enforce it, so an annotation edit can fail a client while the same call still succeeds. That distinction belongs to the annotation page; this page records only that the source surface and the typed surface are separate evidence classes. A style guide does not authorize a name, signature, export, or annotation change, and a green style run does not make one compatible.

## Correct Common Misreadings

Each entry names a claim a reader may hold and the observation that corrects it.

- **The formatter chose the style.** It applied configured layout. It did not choose the names, comments, module design, or API shape.
- **A documented rule is an enforced rule.** A rule page describes an available check. Inspect the effective configuration, version, preview state, and analyzed set before treating it as a project requirement.
- **A green check means the code is clean.** A green formatter, linter, or checker covers its selection, rules, or annotation coverage and nothing else. State which invocation produced the color.
- **Neighboring code is the project rule.** A repeated pattern is local practice. It can locate call sites and show drift; it cannot establish intent, correctness, or a promise.
- **A detailed guide is authoritative here.** PEP 8 scopes itself to the standard library, and Google and numpydoc describe their own contexts. Detail does not widen a guide's scope.
- **A style request includes the rename or reformat.** Style context does not expand the requested change or grant edit authority. A caller-visible change is an API decision and needs its owner.
- **A green type check validates run time.** It reports on the checker invocation that produced it. A check-layer result is not run-time evidence; what the run covers and what an annotation establishes are stated by the owner pages routed below.
- **The five-source order manufactures a winner.** It orders the reading. The contract decides, and when the contract is unknown the deciding owner remains unnamed until the project supplies it.

## Limits And Evidence

This page reports documented mechanism from the Python 3.11+ language and library documentation, PEP 8, and the named tool documentation as inspected on 2026-11-16; no Python formatter, linter, checker, test, or interpreter was run for it, so every code fragment is illustrative.

- Hazard statements hold for the version, mode, and configuration named with them. Language examples are scoped to Python 3.11+; CPython documentation was rendered as 3.15.2 at inspection, and a construct introduced later carries its own gate on its topic page.
- Formatter statements hold for the installed formatter version and the invocation mode. A check run and a write run establish different things, and both are relative to the configured quote style, indentation, line endings, and line width.
- Lint statements hold for the effective rule set, target version, preview state, per-file ignores, suppressions, and analyzed paths. No rule list here is a project default, and the documented defaults are version-specific.
- Type-check statements hold for the checker, version, mode, target, include and exclude rules, annotation coverage, and suppressions. The selection and annotation bound is an inference from those documented components, not a project measurement.
- Publisher guidance is convention evidence. PEP 8's current text gives coding conventions for the standard library and gives project consistency precedence over the guide; the Google and numpydoc guides are attributed house or ecosystem examples, not universal standards.
- This page reports no reader-comprehension measurement; the separator, the order, and the worked conflict are documentary reasoning and do not establish that one convention produces better outcomes.
- This page selects no formatter, linter, checker, rule set, line width, or default, and it decides no public API. A style decision that changes a caller-visible surface belongs to the owner of that surface.

## Ownership And Routing

This page owns the method: the hazard-versus-convention separator and the order in which conflict evidence is read. It owns no formatter, linter, checker, language, annotation, or API mechanic, and it authorizes no edit.

- Ruff and Pyright configuration resolution is stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#ruff-configuration-discovery`, the `Tool Configuration And Target Selection` page. This page never selects or configures a tool.
- What a green type check covers and what `py.typed` obliges are stated in `python-project-reference -> reference/quality-scope-and-check-effects.md`.
- The public-API promise and deprecation channels are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md`.
- File and module placement belongs to `python-project-reference -> reference/runtime-and-importability.md`; this page does not decide package layout.
- Per-construct annotation runtime gaps and version gates belong to [Annotations And Typing Idioms](annotations-and-typing-idioms.md).
- Name roles, import forms, and the export consequence belong to [Names And Imports](names-and-imports.md).
- Parser-enforced layout, formatter effects on layout, and behavior-preserving expression rewrites belong to [Readable Layout And Control Flow](readable-layout-and-control-flow.md).
- Comment and docstring mechanics belong to [Comments And Docstrings](comments-and-docstrings.md).

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence, approval, or completion authority.
