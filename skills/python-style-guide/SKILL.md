---
name: python-style-guide
description: "Use as passive guidance for enterprise Python 3.11+ source-code craft: module structure, enums, dataclasses, Pydantic boundaries, static typing, errors, resource safety, async/logging idioms, Google-style docstrings, commenting discipline, code-level pytest craft, and anti-LLM-slop patterns."
selection:
  role: reference
  tags:
    actions: [write Python code, review Python code, refactor Python code]
    inputs: [Python source file, Python unit test, code review target]
    outputs: [enterprise Python source style guidance]
    topics: [Python style, enums, dataclasses, typing, exceptions, docstrings, comments, pytest best practices, anti-slop]
    environments: [Python 3.11+, Python application, Python library, scripts/python]
    constraints: [passive reference, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing Python source files or unit tests at the code level"
  not_for:
    - "configuring uv, Ruff, Pyright, Mypy, or builds (use python-tooling-guide)"
    - "high-level service, CLI, database, or Docker architecture (use python-architecture-guide)"
    - "high-level test pyramid, Testcontainers, xdist, or coverage architecture (use python-testing-guide)"
  supports: [enterprise-python-writer, skill-script-python-writer]
class: documentation
---

# Enterprise Python Style Guide

Passive code-level reference for writing maintainable, strictly typed, production-grade
Python 3.11+ source code and unit tests.

## Conflict Precedence

When conventions disagree inside a target repository, resolve in this order:

- **Public API and typed caller contracts:** Never break an existing import path, keyword
  argument name, attribute, serialized field, or exception contract for cosmetic style.
- **Repository toolchain configuration:** Follow the project's configured Ruff, formatter,
  and type-checker rules before imposing external defaults.
- **Existing local conventions:** Match surrounding module conventions in brownfield repos
  unless refactoring is explicitly in scope.
- **Enterprise defaults below:** Apply these standards to all new code and greenfield
  capabilities.

## Reference Files

- [Module Structure And Exports](reference/module-structure-and-exports.md) — Capability
  package facades (`__init__.py` + `__all__`), small-file cohesion (~50–250 lines), PEP 484
  explicit `as` re-exports for PEP 561 (`py.typed`) packages, circular-import hygiene, and
  caller-visible naming stability.
- [Data Modeling And Enums](reference/data-modeling-and-enums.md) — Frozen slotted
  dataclasses, `Enum`/`StrEnum`/`IntEnum`/`Flag`, discriminated unions, `TypedDict` with
  `ReadOnly`, the Boundary Pattern with Pydantic v2 (`model_validate_json`, `TypeAdapter`,
  `ConfigDict`), `Decimal` money, and timezone-aware `datetime`.
- [Typing And Generics](reference/typing-and-generics.md) — PEP 695 `[T]` generics and
  `type` aliases, variance discipline, `Protocol` attribute invariance, `TypeIs` vs.
  `TypeGuard`, `@override`, `Self`, `assert_never`, `@overload`, `ParamSpec`, `NewType`,
  `TYPE_CHECKING` runtime-eval traps, and PEP 563 vs. PEP 649/749.
- [Functions, Classes, And APIs](reference/functions-classes-and-apis.md) — Keyword-only
  (`*`) and positional-only (`/`) signatures, pragmatic composition vs. subclassing,
  `__eq__`/`__hash__` invariants, `__repr__` vs. `__str__`, and PEP 702 `@deprecated`.
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Domain exception
  hierarchies, causal chaining (`raise ... from`), `ExceptionGroup`/`except*`,
  `add_note()`, exceptions vs. union returns, `ExitStack`/`AsyncExitStack`, `pathlib.Path`,
  explicit UTF-8, atomic writes, and `finally` traps.
- [Async And Logging Idioms](reference/async-and-logging-idioms.md) — Code-level async
  discipline (`TaskGroup`, `asyncio.timeout`, `CancelledError` re-raise, `aclose`),
  structured key-value logging with event naming and level selection, lazy formatting,
  call-site secrets handling, log-once-at-boundary, and pytest `caplog` capture.
- [Docstrings And Comments](reference/docstrings-and-comments.md) — Google-style docstring
  conventions (summary line, `Args:`/`Returns:`/`Raises:`/`Attributes:` sections,
  pydocstyle enforcement), comment vs. docstring boundaries, when-to-comment decision
  rubric with concrete examples, refactoring litmus test, and anti-patterns.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level pytest craft:
  AAA structure, oracle assertions, narrow `pytest.raises`, verified fakes over mocks,
  `monkeypatch` import-binding hygiene, `create_autospec`, fixture cleanup, and safe
  parametrization.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive good-vs-bad
  catalog of recurring LLM Python failure modes to reject in code review and authoring.
