# Annotations And Typing Idioms

This page answers what an annotation establishes at parse time, at check time, and at run time, and which typing constructs keep only a static promise. It refuses the adjacent questions of which checker to select, how to configure it, and what a green checker result covers; those belong to the quality workflow and the reference quality page, not here.

The distinction matters because an annotation can be rejected by the parser, accepted by the parser but rejected by a checker, accepted by both but never enforced by the interpreter, and inspected at run time by a framework. Those are four different observations of the same source line, and none of them implies the next.

## Ordered Inventory

1. Separate the parse, check, and runtime meanings of an annotation.
2. Read the per-construct runtime gaps that names such as `NewType`, `Protocol`, `Final`, and `TypedDict` invite.
3. Compare the three annotation-evaluation models: stock, stringified, and deferred.
4. Check the syntax gates for built-in generics, union syntax, and the `type` statement.
5. Treat `py.typed` as a packaging consequence whose mechanism is owned elsewhere.
6. Treat a green type check as a bounded static result whose coverage rules are owned elsewhere.
7. Distinguish an annotation from a runtime guard that validates a value.
8. Recognise the failures each distinction predicts.

## Three Meanings

An annotation is an expression attached to a parameter, a return, a name, or a class body. The three questions below are asked of that expression in order, and each has a different authority.

### Parse

The parser accepts any expression in annotation position; it does not decide which expressions are types. `def f(value: 1 + 2) -> str:` parses on every version in the 3.11+ scope. What happens next depends on the evaluation model, not on the grammar: on Python 3.11 through 3.13 the annotation evaluates to `3` when the function is defined, and the annotation is not a type. A parser acceptance therefore establishes only that the source is syntactically valid.

### Check

A type checker interprets a subset of annotation expressions as types under the Typing specification, which is maintained text as inspected on 2026-12-01 rather than a numbered release, and under the checker's own target and mode. That is a separate contract from the parser's. A checker can reject a parsed annotation (`1 + 2` is not a valid type expression) and can accept a type expression the interpreter cannot evaluate at definition time, such as a forward reference to a class defined later in the module. A checker's acceptance is a statement about the analyzed program under the checker's configuration; it is not made by the interpreter.

### Runtime

The Python runtime does not enforce function and variable type annotations. In the Python 3.15.2 documentation this is stated directly for the `typing` module, and it holds throughout the 3.11+ scope of this reference: calling a function does not compare an argument to its parameter annotation, returning does not compare the result to the return annotation, and assigning does not compare the value to a variable annotation. The annotation participates at run time only as syntax that is evaluated or stored, or as metadata that a framework chooses to inspect.

Non-enforcement is a statement about type conformance, not about the absence of runtime objects. A `NewType` call returns its argument, a `Protocol` class is a class, and a `TypedDict` class builds dictionaries, each with its version noted below. Those objects exist; what does not exist is a standard mechanism that checks a value against the declared type.

This distinction also separates evaluating an annotation from validating a value. Before Python 3.14, the expression `1 + 2` in an annotation is executed when the function is defined, but that evaluates the annotation, not the caller's argument. A framework that reads annotations may execute code; it still does not turn the annotation into a parameter check.

## Per-Construct Gaps

Each construct below is a static contract with a named runtime behaviour. The list covers the constructs whose names most often suggest enforcement; it is not a complete inventory of the `typing` module.

- **`NewType`** (`typing.NewType`, available since 3.5.2 and a class since 3.10). `UserId = NewType("UserId", int)` tells a checker to treat `UserId` as a subtype of `int`. At run time the callable immediately returns the argument it was given, so `UserId(524313) is 524313` is true and `isinstance(UserId(1), int)` is true. A plain `int` passed where `UserId` is expected is a checker error and a successful call.
- **`Final`** (`typing.Final`, 3.8+). `Final` tells a checker that a name or attribute is not to be reassigned. The documentation states that there is no runtime checking of that property: the assignment executes and the value changes.
- **`ReadOnly`** (`typing.ReadOnly`, 3.13+). A `ReadOnly` item in a `TypedDict` is protected from assignment only for the checker. At run time the dictionary accepts the assignment, and the documentation states that the property is not checked.
- **`Protocol`** (`typing.Protocol`, 3.8+). Structural conformance is a checker judgement. A protocol class that is not runtime-checkable cannot be used with `isinstance` or `issubclass`; without the decorator the check raises `TypeError`. With `@runtime_checkable`, the runtime check tests only the presence of the named methods or attributes; it does not compare signatures or member types, so an object with a wrongly typed method passes. Python 3.12 changed the attribute lookup to `inspect.getattr_static` and froze protocol members at class creation, and Python 3.15 deprecates `isinstance` and `issubclass` on an undecorated protocol subclass that inherits a runtime-checkable one, with removal scheduled for 3.20. The runtime check is therefore both weaker than the static one and version-sensitive.
- **`TypedDict`** (`typing.TypedDict`, 3.8+; `NotRequired`, 3.11+; `ReadOnly`, 3.13+). At run time a `TypedDict` instance is a plain `dict`. Required keys, optional keys, and value types are not checked when the dictionary is constructed or mutated; a literal that misses a required key fails the type check but is still a valid dictionary. The documentation says the expectation is enforced only by type checkers.
- **`Annotated`** (`typing.Annotated`, 3.9+). `Annotated[T, metadata]` keeps `T` as the static type and stores `metadata` in `__metadata__`. A checker ignores the metadata, and the runtime does not validate it. `typing.get_type_hints(..., include_extras=True)` preserves the metadata; without that option it returns only `T`. Metadata is data for a tool, not a constraint on a value.

One further gap is not a construct. A local variable annotation inside a function body is never evaluated or stored in the function scope; `def f(): count: int = 0` creates no annotation entry that can be inspected. Module-level and class-level simple-name annotations do create entries, subject to the evaluation model below. From Python 3.14, an annotation on a non-simple assignment target such as an attribute or subscript is also never evaluated.

## Evaluation Models

The documentation names three execution models for annotations. The model decides when an annotation expression runs, and therefore which failures appear at import or definition time.

- **Stock semantics** were the default from Python 3.0 through 3.13. Annotations are evaluated eagerly, as they are encountered in the source. A function annotation is evaluated when the function is defined; a module-level or class-level variable annotation is evaluated at its statement. A forward reference to a class defined later raises `NameError` at that point, and any side effect in the expression happens then.
- **Stringified annotations** are selected by `from __future__ import annotations`, introduced by PEP 563 in Python 3.7. The annotations are stored as strings only; they are not evaluated at definition time. Checkers and documentation tools can read the strings, while a runtime consumer receives a string where it may expect a value. In Python 3.14 the behavior of code using the future import is unchanged, but the statement is deprecated and is expected to be removed after Python 3.13 reaches end of life in 2029.
- **Deferred evaluation** is the default from Python 3.14, implemented by PEP 649 and PEP 749. Annotations are stored in annotate functions and evaluated lazily, only when accessed. A forward reference can be written without quotes, and the `NameError` for an undefined name moves from definition time to inspection time.

The difference is observable with a self-referencing class:

```python
class Node:
    def next_node(self) -> Node | None:
        return None
```

This fragment is illustrative and was not executed. Under the 3.14 default it defines the class and evaluates the annotation when it is inspected. Under stock semantics on 3.11-3.13 it raises `NameError` while defining `Node`, because `Node` does not exist yet. Adding the future import stores the annotation as the string `'Node | None'` instead and defers the resolution.

From Python 3.14, `annotationlib.get_annotations()` exposes three formats with different consequences: `Format.VALUE` evaluates the annotation, `Format.FORWARDREF` returns proxies for names that are not defined, and `Format.STRING` returns the source-like text. Accessing `__annotations__` or calling `typing.get_type_hints()` under the 3.14 default also evaluates annotations. None of these formats is a sandbox. The module documentation warns that most of its functionality can execute arbitrary code, that the `STRING` format is unsafe on untrusted code, and that the same caution applies to reading `__annotations__`; importing code that contains annotations already permits arbitrary operations, but passing externally supplied strings to an annotation-introspection API adds a separate exposure. Treat annotation inspection as running the code that supplied the annotation, not as parsing inert data.

The evaluation model is also a brownfield hazard. A decorator, serializer, validation framework, or dependency-injection container can depend on whether it receives annotation values, strings, or deferred expressions. Adding `from __future__ import annotations` to an existing module changes that input for every runtime consumer in the module, so change it only with a reason and a test on each supported interpreter. Deferred evaluation changes the timing of the same exposure on 3.14.

## Version Gates

Within the 3.11+ scope of this reference, the three syntax gates below are already satisfied. They still matter for a library whose declared support extends below 3.11, for a copied example, and for the difference between an expression the parser accepts and one the runtime can evaluate.

- **Built-in generics** (`list[int]`, `dict[str, int]`, and the `collections.abc` classes) became subscriptable at run time in Python 3.9 under PEP 585. In an evaluated annotation on 3.8 and earlier, `list[int]` raises `TypeError` when the annotation is evaluated; the subscription syntax itself parses. A stringified annotation, or the future import, defers that evaluation but does not make the built-in type subscriptable.
- **Union syntax** (`X | Y`) was added in Python 3.10 under PEP 604. On 3.9 and earlier the same expression raises `TypeError` when evaluated. The syntax also has a runtime use from 3.10 onward: `isinstance(value, int | str)` accepts a union object, so the feature is not annotation-only.
- **The `type` statement** (`type InvoiceId = str`) was added in Python 3.12 under PEP 695. Before 3.12 it is a `SyntaxError`, not an evaluation failure, so neither a string nor the future import can rescue it. From 3.12 it creates a `typing.TypeAliasType`; the alias value is evaluated lazily and is available through `__value__`. It is a soft keyword, so existing code that uses `type` as a name continues to parse.

An alias is not a new runtime type. `InvoiceId = str` is an ordinary name binding that a checker reads as an alias; from 3.12, `type InvoiceId = str` creates a `typing.TypeAliasType`. Neither form creates a class that a value belongs to at run time, and a checker treats both as their target type. `NewType` produces a checker-level distinction as well, and its call still returns the original object. If a project needs a distinct runtime type with its own validation, that is a class or a guard, not an annotation spelling.

A syntax gate is only the interpreter's condition. The checker's target version and the frameworks that read annotations have their own support ranges, and a construct that parses on the declared interpreter can still be unsupported by the configured checker or by a runtime consumer. This page selects no checker, target, mode, or rule set; verify those separately against the project.

## The `py.typed` Consequence

An annotation spelling does not make a library's interface typed to a consumer. Under PEP 561 (Final, 2017) a package that advertises typed support carries a `py.typed` shipping obligation, and the marker mechanism, its recursive scope, its placement, and its stub-only and partial cases are stated in the reference quality page; this page records only the consequence that the source spelling and the shipped promise are separate facts.

The same separation applies to a project's own annotations. Annotating a function does not create a typed surface for a consumer whose checker never reads the installed package.

## What A Green Type Check Establishes Here

A green type check is a statement about the program the checker analyzed under the configuration that ran. It is not a statement that an annotated value conforms when the code executes, and it does not establish that an unannotated body was analyzed, that an `Any` boundary was typed, or that an unresolved import was diagnosed. The selection and coverage rules behind those bounds, and the `py.typed` obligation, are stated in the reference quality page.

For this page the consequence is narrow. A green check does not make an annotation true of any runtime value, and an annotation change can fail a checked client while the same call still succeeds. A check that passes with an annotation in place is not evidence that the annotation was enforced; it is evidence that the checker accepted the analyzed program.

## Annotation Versus Guard

An annotation is a declaration for tools. A guard is executable code that inspects an actual value at a particular point and changes control flow or raises. The two answer different questions and neither substitutes for the other.

Consider a function that takes an amount to subtract:

```python
def withdraw(balance: int, amount: int) -> int:
    return balance - amount
```

This fragment is illustrative and was not executed. Calling `withdraw("100", 50)` reaches the subtraction and raises `TypeError` there; the message concerns the operand types of `-`, not the annotation. The annotation did not reject the call, and no annotation code ran at the call boundary. If the caller is analyzed, a checker may report the mismatch at the call site; if the caller is unannotated or reaches the function through an `Any` boundary, the checker may not see it.

A guard moves the check into the function:

```python
def withdraw(balance: int, amount: int) -> int:
    if not isinstance(balance, int) or not isinstance(amount, int):
        raise TypeError("balance and amount must be integers")
    if amount < 0:
        raise ValueError("amount must be non-negative")
    return balance - amount
```

Calling `withdraw("100", 50)` now raises at the guard with the function's own message. Calling `withdraw(100, -50)` raises `ValueError` even though both arguments satisfy the annotations, because the annotation describes a type and the guard enforces a domain rule the type cannot express. The guard validates the value that is present on this path and nothing else: a later mutation, an aliased object, or a second call path is outside it. The annotation documents an intent across every call site but enforces none of them.

Guard design has its own traps. `isinstance(True, int)` is true because `bool` subclasses `int`, so a guard that accepts `int` also accepts booleans unless it excludes them. `type(value) is int` excludes booleans but also excludes integer subclasses. The choice is a contract decision, not an annotation rule, and it belongs with the function that owns the boundary.

## What Fails

Each entry names an observable outcome and the mechanism that explains it. All examples are illustrative; none was executed for this page.

- A call passes a string to an `int` parameter and fails inside the body with `TypeError: unsupported operand type(s)` rather than at the call boundary. The annotation was not checked at call time.
- A plain `int` is passed where a `NewType` value is expected. The call succeeds; only the checker distinguishes the `NewType` from `int`.
- A name annotated `Final` is reassigned. The assignment succeeds; the checker is the only consumer that objects.
- A `TypedDict` literal omits a required key. Constructing the dictionary succeeds; a checker reports the missing key, and a later subscript raises `KeyError` if the key is needed.
- An object passes `isinstance(obj, RuntimeProtocol)` but lacks a usable method signature. The presence check passed; the call fails later with `TypeError` or `AttributeError`.
- A forward reference is undefined at import time. Under stock semantics on 3.11-3.13 the module fails with `NameError` at definition; under the 3.14 default the definition succeeds and inspection raises the error; under the future import the strings are stored and resolution fails when they are evaluated.
- `type InvoiceId = str` is imported on Python 3.11. The module fails with `SyntaxError` at parse time, and the future import cannot defer it.
- `list[int]` appears in an evaluated annotation on Python 3.8. Definition raises `TypeError` because the built-in type is not subscriptable; a stringized annotation defers the failure but does not make the subscription valid.
- A serializer receives annotation strings after `from __future__ import annotations` and cannot resolve them as values. The evaluation model changed, not the types.
- A green type check accompanies a runtime `TypeError` on a value that crossed an unannotated or `Any` boundary. The checker's coverage stopped at that boundary; the check never spoke for the runtime value.

## Limits And Evidence

This page reports documented mechanism only: CPython and `typing` documentation rendered as Python 3.15.2, the `annotationlib` documentation, and the named PEP texts, inspected on 2026-12-01, with no interpreter, checker, framework, or project executed for this page, so every code fragment is illustrative.

- The runtime non-enforcement statement and the per-construct gaps are documented for the 3.11+ scope; each construct carries its own introduction version, and the Protocol notes carry the 3.12 and 3.15 changes they name.
- The evaluation models are the three models named in the `annotationlib` documentation: stock semantics through 3.13, stringified annotations with the 3.7 future import, and deferred evaluation from 3.14. The future import's deprecation and expected removal are statements about 3.14 and later, not about 3.11-3.13.
- The syntax gates are PEP feature boundaries: 3.9 for PEP 585, 3.10 for PEP 604, and 3.12 for PEP 695. The family scope begins at 3.11, so the 3.9 and 3.10 gates apply only to a project that supports older interpreters or to an example copied from such a project.
- The Typing specification is maintained text rather than a numbered release, and checker behavior varies by checker, version, target, mode, and configuration. This page states no checker's result and selects no checker.
- The `py.typed` obligation and the checker-coverage bounds are stated by their owner page; this page carries the consequence only. No package, wheel, or checker run was inspected here.
- Annotation introspection can execute arbitrary code, including in the string format; the warning is a documented behavior of `annotationlib` and of `__annotations__` access, not a property of this page's examples.
- No reader-comprehension measurement exists for this page; the sections and examples are documentary reasoning, not a usability claim.

## Ownership And Routing

This page owns the three annotation meanings, the per-construct runtime gaps, the evaluation models, the version gates, and the annotation-versus-guard distinction. It interprets only; it selects no checker or configuration, inspects no project, and authorizes no source change.

- What a green type check covers is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#a-green-exit-and-the-selected-program`.
- What `py.typed` obliges, including its recursive scope, placement, and stub-only and partial cases, is stated in `python-project-reference -> reference/quality-scope-and-check-effects.md#quality-scope-and-check-effects`.
- Ruff and Pyright configuration resolution is stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#tool-configuration-and-target-selection`.
- The public typed-interface promise, its client surface, and the deprecation policy for an annotation change are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md#annotations-as-static-contracts`.
- A comment or docstring that states a type without enforcing it belongs to [Comments And Docstrings](comments-and-docstrings.md#what-documentation-cannot-establish).

These routes are reading pointers. Each grants no operation, tool, edit, permission, sequence, approval, or completion authority.
