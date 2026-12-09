# API Contracts And Deprecation

This page answers what a consumer may rely on when a project calls an import path or a symbol public: which observable behaviours form the promise, how `__all__` declares the wildcard export set, what a deprecation warning does and does not signal, and why an annotation can break a checked client without changing runtime behaviour. It refuses the adjacent source-convention question of how names, imports, comments, and annotations should be written, and the checker-coverage question of what a green type-check run leaves unchecked.

The inventory below fixes the order in which the distinctions matter:

1. The promise dimensions and the boundary between CPython policy and a third-party project.
2. The public-API list and exclusions that PEP 387 states for CPython.
3. `__all__` as the declared export index, including the shadowing case.
4. Deprecation as project policy plus the two warning channels and their filter defaults.
5. Annotations as static contracts, runtime silence, and typed-client evidence as a separate class.
6. A worked case in which a narrowing annotation breaks a checked client while runtime behaviour is unchanged.

## What A Public Promise Covers

A promise is a statement a consumer can act on, not a version number. The dimensions a consumer can observe are the supported import path and symbol, the accepted positional and keyword arguments, the return behaviour, side effects, documented exceptions, and subclass or override behaviour where the project promises it. PEP 387 uses that set as compatibility dimensions for CPython's language and standard library ([PEP 387](https://peps.python.org/pep-0387/)). The PEP is a Final process document, not a runtime API, and it carries no Python version gate; this page applies the dimensions within the Python 3.11+ scope of the reference.

PEP 387 is CPython policy. It does not bind a third-party project. A third-party project's promise is whatever its documentation, changelog, and compatibility tests state; a release version names a release but does not by itself define an API lifecycle. The practical consequence is that "the version changed" and "the promise changed" are different observations.

Three questions remain separate:

- What the runtime accepts when the call executes.
- What a static checker accepts for the annotated client.
- What the project documents and tests as its promise.

A single change can alter one of these without altering the other two. The sections below keep the runtime path, the static path, and the documented path distinct rather than treating a version number or a type annotation as a summary of all three.

## The PEP 387 Public-API List And Exclusions

PEP 387 treats the following as public API for CPython ([PEP 387](https://peps.python.org/pep-0387/)):

- The syntax and behaviour of the language and standard library.
- The C-API.
- Names and types.
- Return values, side effects, and exceptions.
- Argument positions and types.
- Subclass interaction.
- Documented exceptions.
- Exceptions that the EAFP (easier to ask forgiveness than permission) idiom relies on.

The same policy excludes:

- Names prefixed with an underscore.
- Names documented as private.
- Imported modules, unless the project documents them as part of the API.
- Internal inheritance relationships.
- Test suites.
- Provisional APIs.

Provisional APIs are the sharp edge of the list: a documented provisional API is excluded from the compatibility promise, so "documented" is not identical to "public" in that case. The CPython policy also states that no incompatible change is made without the deprecation process, that yearly releases mean a deprecation period must last at least two years, that a soft deprecation is documentation-only with no warning and no scheduled removal, and that an incompatible change warns in the current branch, usually with `DeprecationWarning`, with a message naming the release and an issue ([PEP 387](https://peps.python.org/pep-0387/)).

Those rules are CPython's choices. They are not a third-party project's versioning policy, removal schedule, or definition of public. Pallets explicitly disclaims SemVer guarantees, and pandas retains deprecated features for at least two minor releases under its own policy; neither policy governs another project ([Pallets version policy](https://www.palletsprojects.com/versions), [pandas deprecation policy](https://pandas.pydata.org/pdeps/0017-backwards-compatibility-and-deprecation-policy.html)). This page states the mechanics a project's policy acts through, not a policy for any project. Neither the list nor the exclusions carries a Python-version gate in the inspected policy text; the bound is the CPython policy text, which applies to CPython's language and standard library and not to a third-party package.

## The Declared Export Index

`__all__` is the module attribute that declares the names a wildcard import should take. In a package's `__init__.py`, when `__all__` is defined, it is taken as the list of module names imported by `from package import *`. The author is responsible for keeping the list current. Without `__all__`, a wildcard import takes only names defined in the package plus submodules explicitly loaded before the wildcard; it does not scan the package directory ([Python 3.15.2 tutorial, Packages](https://docs.python.org/3.15/tutorial/modules.html#packages)).

The shadowing case makes the export index concrete. If a package defines a local name that matches a submodule, the local name wins:

```python
# pkg/__init__.py
__all__ = ["reverse"]


def reverse(value):
    return value[::-1]
```

Illustrative; not executed. With a `pkg/reverse.py` submodule present, `from pkg import *` binds the function, not the submodule, because the local definition shadows the same-named submodule. A direct `from pkg import reverse` reaches the same shadowed name. The tutorial recommends importing a specific submodule when the name is not shadowed, and it calls wildcard import bad practice in production code; that last statement is guidance, not a semantic limit of the mechanism ([Python 3.15.2 tutorial, Packages](https://docs.python.org/3.15/tutorial/modules.html#packages)).

The mechanism holds for Python 3.11+; no version gate is documented for `__all__` in the inspected 3.15.2 tutorial. The observable consequence is that the wildcard set is exactly what the module declares or defines, not what the directory contains.

## Deprecation As Policy And Two Channels

Deprecation is a project decision, not a Python keyword. A deprecation has four separable choices: a replacement or migration path, a warning or documentation strategy, a period in which the old behaviour is retained, and an eventual removal decision. PEP 387 states CPython's choices; a third-party project's choices are its own.

Two standard warning categories carry the signal to different audiences:

- `DeprecationWarning` is intended for other Python developers and is ignored by default unless triggered by code in `__main__`.
- `FutureWarning` is intended for end users of applications written in Python. It is not in the default ignore list, so it is displayed under the default filters.

On CPython 3.15.2 regular release builds, the default warning filter has these entries in order: `default::DeprecationWarning:__main__`, `ignore::DeprecationWarning`, `ignore::PendingDeprecationWarning`, `ignore::ImportWarning`, and `ignore::ResourceWarning`. A debug build starts with an empty list. The list is initialized from `-W` and `PYTHONWARNINGS` and can be changed by `warnings.filterwarnings()` or `warnings.simplefilter()`; `-Wd` enables default handling for categories that are otherwise ignored. Filters are ordered, and each entry carries an action plus message, category, module, and line-number fields: `default` prints the first occurrence per `(message, category, module, lineno)`, while `error` turns a match into an exception ([Python 3.15.2 warnings](https://docs.python.org/3.15/library/warnings.html)). Since Python 3.7 the categories are distinguished by audience and default handling rather than by whether a feature is removed or changes behaviour, so `FutureWarning` is not a more severe `DeprecationWarning`; it addresses a different reader ([Python 3.15.2 warnings](https://docs.python.org/3.15/library/warnings.html)).

`stacklevel` controls the source location attributed to a warning; `stacklevel=2` points at the caller of a wrapper. It does not make the warning visible, because filters still decide. Observation of a deprecation inside a test uses `warnings.catch_warnings(record=True)` with `simplefilter("always")`, followed by assertions on the category and message and on the retained result; a test that only calls the function sees nothing under the default filters. A warning that no one saw is not evidence that the deprecation reached a consumer.

```python
import warnings


def old_label(key):
    warnings.warn(
        "old_label is deprecated; use lookup_label",
        DeprecationWarning,
        stacklevel=2,
    )
    return lookup_label(key)
```

Illustrative; not executed. On a regular build this warning is ignored unless the call is triggered from `__main__`, so a passing runtime test that merely calls `old_label` does not establish that the deprecation is observable. The adapter preserves the old result only if `lookup_label` preserves the promised old behaviour.

Python 3.13+ adds `warnings.deprecated` under PEP 702. It can emit a runtime warning and ask a static checker to diagnose use of the decorated object. The positional message must be a string literal; `category` defaults to `DeprecationWarning`; `category=None` suppresses the runtime warning without suppressing the static diagnostic; `stacklevel` affects only the runtime location. Checker coverage is partial by design: PEP 702 does not mandate detection in complex cases such as deprecated protocol members ([PEP 702](https://peps.python.org/pep-0702/), [Python 3.15.2 warnings](https://docs.python.org/3.15/library/warnings.html)). On Python 3.11–3.12 the decorator is not in the standard library, so only the warning call is available without a backport.

## Annotations As Static Contracts

An annotation is metadata that a type checker can read as a contract; it is not a runtime guard. The standard runtime does not enforce a parameter's annotation when the function is called, and it does not validate a return value against its annotation. A project that advertises annotations as part of its public interface creates a second client surface: checked code can fail on an annotation change while the same call still succeeds at runtime.

`typing.assert_type` is a checker directive, not runtime validation. Its standard-library form requires Python 3.11+, and `typing_extensions` 4.2.0 provides it for older supported interpreters ([Python 3.15.2 typing](https://docs.python.org/3.15/library/typing.html#typing.assert_type), [typing_extensions compatibility](https://typing-extensions.readthedocs.io/en/latest/)). Checker representations of equivalent types can differ, so the checker and version belong with every client example.

Runtime silence is not total across every typing construct, but the exceptions are per-construct rather than a general runtime enforcement rule; this page carries only the API consequence.

Typed-client compatibility is a separate evidence class from runtime compatibility:

- A runtime suite that exercises old imports, positional and keyword calls, returns, errors, side effects, and subclass behaviour does not establish that the advertised checker still accepts a client.
- A green checker run does not establish that the runtime still behaves.
- An interpreter that was unavailable and skipped is an untested target, not a successful compatibility case.
- No finite suite proves every unobserved consumer use.

The evidence for the typed surface is the checker, its version, its configuration, and representative client code. The evidence for the runtime surface is an executed call against the library surface under test; when packaging matters, that surface is the installed distribution. The two records answer different questions even when they concern the same function.

## Worked Case Of A Narrowing Annotation

A library documents and checks a public function as accepting `str | None` and returning `str`. A checked client passes a `str | None` and uses the result as a string. The following fragments are illustrative and were not executed.

```python
# catalog.py
def lookup_label(key: str | None) -> str:
    ...
```

```python
from typing import assert_type

from catalog import lookup_label


def display_label(key: str | None) -> str:
    label = lookup_label(key)
    assert_type(label, str)
    return label.upper()
```

The library later narrows the parameter to `str` without changing the implementation, which still maps `None` to a default label. The runtime call with `None` still returns a string, so a runtime test that calls `lookup_label(None)` and checks the result still passes. The checked client now fails at the call: `str | None` is not assignable to `str`. The checker has rejected a call that the runtime accepts.

The opposite direction produces a related failure. Widening the return from `str` to `str | None` leaves runtime behaviour unchanged for a non-`None` input, but `label.upper()` is no longer safe for a checked client, so the checker rejects an operation that would still succeed for that input.

Two evidence classes settle the case: the runtime record is the result of executing the old client against the installed library, and the static record is the result of running the advertised checker and version against the same client. Both records are required, because neither substitutes for the other. `assert_type` is a directive in the client, not a runtime assertion. The `assert_type` gate requires Python 3.11+ or a compatible `typing_extensions` 4.2.0 release, and checker diagnostics remain checker- and version-specific.

## Diagnostic Inventory

Each entry is a consequence of a mechanism bounded above: Python 3.11+ for the export and annotation mechanics, CPython 3.15.2 for the warning-filter defaults, and Python 3.13+ for the typed deprecation decorator.

- A wildcard import binds a same-named local function where a submodule was expected. The package namespace in `__init__.py` is where the shadowing is visible; the local definition wins over the submodule.
- A name defined in the package's `__init__.py` is absent from `from package import *`. It is not in `__all__`, or `__all__` is stale. Without `__all__`, only names defined in the package and explicitly loaded submodules are imported.
- A deprecation warning is absent from CI output. `DeprecationWarning` is ignored by default outside `__main__`; the filter, not the absence of the call, explains the result. `catch_warnings(record=True)` with `simplefilter("always")` is the observation that exposes it.
- A `FutureWarning` appears in end-user output. The category is addressed to end users and is displayed under the default filters, so its visibility is not evidence of a configuration mistake.
- A checked client fails on a call that the runtime still serves. The annotation narrowed, or a return widened, and the static contract changed while executable behaviour did not.
- A call raises `TypeError` even though its annotation accepted the argument. Annotations do not validate runtime values.
- A runtime compatibility suite is green while a typed client fails. The two evidence classes are separate, and the suite did not exercise the checker.
- A public symbol disappears without an observable warning or a documented removal step. A removal is not a deprecation, and the project's own policy is the only place its schedule is stated.

## Limits And Evidence

This page reports documented mechanism from CPython 3.15.2 documentation and the published PEP texts; no code, checker, build, or consumer install was executed for it, so every example is illustrative.

- PEP 387 is CPython's language and standard-library policy. It does not bind a third-party project, and no third-party project's policy or compatibility suite was inspected here.
- The `__all__` mechanism comes from tutorial text. The same source calls wildcard imports bad practice in production, which is guidance rather than a semantic limit.
- Warning defaults are CPython 3.15.2 regular-build defaults. Debug builds have an empty filter list, and `-W`, `PYTHONWARNINGS`, and `filterwarnings()` can change visibility. Test-runner defaults are separate and are not stated here.
- PEP 702 and `warnings.deprecated` are Python 3.13+; on 3.11–3.12 only the warning call is in the standard library. Checker coverage is partial by specification, not a promise that every use is diagnosed.
- `assert_type` requires Python 3.11+ or `typing_extensions` 4.2.0. Checker representations and diagnostics vary by checker and version.
- Typed-client evidence is not a runtime result and runtime evidence is not a typed-client result. No finite suite proves every unobserved consumer use.
- This page does not adopt a versioning policy, set a removal window, recommend an API design, or configure a checker. It states the mechanisms through which a project's own policy becomes observable.
- No reader-comprehension measurement exists for this page; its structure and examples are documentary, not a usability claim.

## Ownership And Routing

This page owns the public-API promise, the `__all__` export index, and the deprecation channels. It interprets only and does not authorize a source, test, dependency, or distribution change. It does not own source conventions, annotation idioms, checker coverage, or a project's versioning policy.

- Per-construct annotation runtime gaps belong to `python-source-style-guide -> reference/annotations-and-typing-idioms.md#per-construct-gaps`, the
  `Annotations And Typing Idioms` question. This page carries only the API consequence.
- What a green type check covers and what `py.typed` obliges are stated in [Quality Scope And Check Effects](quality-scope-and-check-effects.md).
- Which interpreter ran and which copy of the module an import resolves belong to [Runtime And Importability](runtime-and-importability.md).
- Timing and retry are caller-observable surfaces rather than API-promise dimensions; a
  production change that settles when the effect happens, or its timeout, deadline, or
  retry, belongs to the `python-project-writer` operation, whose `Behavior And Caller
  Contracts` material owns those surfaces.
- A rename or export change is a caller-visible change. A page that observes only that consequence uses the sentence `The public-API promise and deprecation channels are stated in [API Contracts And Deprecation].`

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence, approval, or completion authority.
