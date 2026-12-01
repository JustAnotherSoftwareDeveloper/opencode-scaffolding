# Names, Imports, And Exports

Names, imports, and exports answer one source-convention question: which spelling a reader sees, which name an import binds, and which names a wildcard import takes — and where the parser, the binding rules, or a project convention decides each. This page states those mechanics and the observable failures that a misordered module, a shadowed submodule, or a renamed callable produces. It refuses the adjacent API question of what a project promises a consumer and how a deprecation is scheduled and signalled; that promise, its channels, and its policy belong to the reference API owner, and this page states only the source-side consequence.

The order below follows the decision. A name is chosen, an import binds it, the compiler orders the module, the export index fixes the wildcard set, and a caller observes one of several name kinds.

1. Name roles and the enforcement boundary between parser, convention, and the language rules for underscore-prefixed names.
2. Import forms and what each binds, with the absolute-versus-relative package-context condition.
3. Dunder and `from __future__` ordering and the compiler failure a misordering produces.
4. `__all__` as the wildcard set and the local-name shadowing case.
5. Caller-visible name kinds and the failure a rename produces for each.
6. Deprecation signalling as a consequence routed to its owner.

A worked rename, the failure inventory, and the page's limits follow the six distinctions.

## Name Roles And What Enforces Them

PEP 8 gives role-based casing as a convention for its stated scope, the standard library: `snake_case` for functions, methods, variables, and ordinary modules; `CapWords` for classes and exceptions; `UPPER_SNAKE_CASE` for module-level constants ([PEP 8: Naming Conventions](https://peps.python.org/pep-0008/#naming-conventions)). The parser enforces none of that casing. It accepts every identifier that matches the lexical grammar, including non-ASCII identifiers, and normalizes identifier text with NFKC; an ASCII-only preference is therefore a coordination choice, not a syntax rule ([Python 3.15.2 lexical analysis](https://docs.python.org/3.15/reference/lexical_analysis.html#identifiers); [PEP 3131](https://peps.python.org/pep-3131/)).

```python
DEFAULT_TIMEOUT_SECONDS = 5.0


class InvoiceNotFound(Exception):
    pass


def load_invoice(invoice_id: str) -> Invoice:
    ...
```

`load_invoice` names an action and `invoice_id` distinguishes the identifier from a bare `id`; the casing follows the role, not the type checker. The same grammar accepts `class invoice_not_found` and `def get(x)`. Those names are legal and less informative, which is a comprehension cost rather than a compile error. A short local such as `i` in a small index loop can still be clear; the convention does not make it invalid.

A single leading underscore is a convention for a non-public part of an interface; the language enforces no access control. Two language mechanisms touch underscore-prefixed names. When a module has no `__all__`, `from module import *` takes the names that do not begin with an underscore (Python 3.11+). In a class body, an identifier of the form `__spam` — at least two leading underscores and at most one trailing underscore — is textually replaced with `_ClassName__spam`, where `ClassName` is the current class name with leading underscores stripped ([Python 3.15.2 tutorial: Private Variables](https://docs.python.org/3.15/tutorial/classes.html#private-variables)). The mangling is per defining class, not per object, so a subclass that writes `self.__x` reaches `_Subclass__x`, not `_Base__x`; if only the base defined `_Base__x`, the subclass read raises `AttributeError`. The attribute is still reachable by its mangled name, so mangling prevents accidental collision rather than access.

## Import Forms And What Each Binds

`import pkg.mod` binds the top-level name `pkg` in the importing namespace; the module is reached through the dotted path. `from pkg.mod import name` binds `name`, or the name after `as`, and does not bind `pkg` ([Python 3.15.2 reference: The import statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement)). The from-form first checks the module for an attribute of that name and then attempts a submodule of that name; if neither exists, it raises `ImportError`. That lookup order is why a local definition in a package's `__init__.py` can be reached through the same spelling as a submodule.

```python
from acme.billing import Invoice
from acme.billing import store

invoice = Invoice(...)
record = store.load_invoice(invoice_id)
```

The first form binds the class; the second binds the module and keeps the owner visible at the call site. Both are absolute forms; the choice changes what the reader sees, not what the module exports. The direct form removes a repeated qualifier when the imported name already explains its role:

```python
from acme.billing.store import load_invoice

invoice = load_invoice(invoice_id)
```

An alias changes only the local binding: `import numpy as np` leaves the module's public name `numpy` unchanged. A familiar alias is a local readability choice, not a re-export.

A plain `import name` is absolute in Python 3: it names the package from its root. Explicit relative imports use leading dots, one dot for the current package and two for its parent ([PEP 328](https://peps.python.org/pep-0328/); [Python 3.15.2 tutorial: Intra-package References](https://docs.python.org/3.15/tutorial/modules.html#intra-package-references)). The relative form requires package context because it is resolved against the current module's package name. A module run as the main script has no package, so `from .models import Invoice` there raises `ImportError` reporting that the relative import has no known parent package. The absolute form does not depend on package context. PEP 8 recommends absolute imports and permits explicit relative imports, especially where an absolute form would be unnecessarily verbose; that is a convention, while the package-context rule is a language condition ([PEP 8: Imports](https://peps.python.org/pep-0008/#imports)). Which copy the search path actually resolves — a checkout, an editable install, or an installed wheel — is an import-resolution question owned by the reference runtime page named in the ownership footer.

## Dunder And `from __future__` Ordering

PEP 8 gives a module-level ordering for dunder metadata: after the module docstring and before ordinary imports, place `__all__`, `__author__`, `__version__`, and similar names; `from __future__` imports are the exception and come first among statements ([PEP 8: Module Level Dunder Names](https://peps.python.org/pep-0008/#module-level-dunder-names)). The language rule behind the exception is stricter than the convention: a future statement must appear near the top of the module, and the only lines that may precede it are the module docstring, comments, blank lines, and other future statements ([Python 3.15.2 reference: Future statements](https://docs.python.org/3.15/reference/simple_stmts.html#future-statements)). A future statement placed after a dunder assignment, an ordinary import, or any other statement is a compile-time `SyntaxError`; the module body never runs.

```python
"""Billing models exposed by this package."""

from __future__ import annotations

__all__ = ["Invoice"]
__version__ = "1.0"

import json
from pathlib import Path

from acme.billing.models import Invoice

DEFAULT_TIMEOUT_SECONDS = 5.0
```

The example shows placement only; it does not require `__all__` or `__version__`. The ordering holds for Python 3.11+. A future import after `__all__` produces `SyntaxError` at the future import, and one after `import json` produces the same failure, because the compiler recognizes the statement only in the permitted position. The failure is at compile or import time rather than at the first use of a feature.

## `__all__` Changes What A Wildcard Import Binds

In a package's `__init__.py`, `__all__` — a sequence of strings — is taken as the names `from package import *` should take; the author is responsible for keeping it current ([Python 3.15.2 tutorial: Importing * From a Package](https://docs.python.org/3.15/tutorial/modules.html#importing-from-a-package)). Without `__all__`, a wildcard import takes the names defined in the package plus submodules explicitly loaded before the wildcard; it does not scan the package directory for submodules. In a module, a wildcard import with no `__all__` takes the public names — those not beginning with an underscore. When `__all__` is defined, the reference requires every name it lists to exist ([Python 3.15.2 reference: The import statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement)).

The shadowing case makes the set concrete. Suppose the package defines a function whose name matches a submodule:

```python
# acme/billing/__init__.py
from .models import Invoice

__all__ = ["Invoice", "reverse"]


def reverse(value):
    return value[::-1]
```

Illustrative; not executed. If `acme/billing/reverse.py` also exists, `from acme.billing import *` binds the function, not the submodule: the local definition shadows the same-named submodule. A direct `from acme.billing import reverse` reaches the same shadowed function because the from-form checks the package's attribute first. The wildcard set is what the package defines or lists, not what its directory contains.

Omitting a defined name from `__all__` removes it from the wildcard set; code that relied on the wildcard then raises `NameError` at first use. Listing a name that does not exist is a defect, because the reference requires every listed name to exist. The mechanism holds for Python 3.11+; the inspected tutorial documents no version gate for `__all__`. This is the source-convention side of the export question; whether the name belongs to the promised surface is stated by the API owner named in the ownership footer.

## A Name A Caller Can See

A local binding name is read only inside its file; renaming it changes the reader's work and nothing a caller observes. Five kinds cross that line in Python, and each has a different observer. The binding and lookup rules below hold for Python 3.11+.

- **Imported or re-exported name.** The import path and the symbol are what a consumer writes: `from acme.billing import Invoice`. Removing or renaming the name makes that import raise `ImportError`; a wildcard consumer loses the name when it leaves `__all__`.
- **Keyword parameter name.** Python binds a keyword argument by the parameter name, so `load_invoice(invoice_id=...)` is a caller-visible use of `invoice_id`. Renaming the parameter makes the old call raise `TypeError` ([Python 3.15.2 reference: Calls](https://docs.python.org/3.15/reference/expressions.html#calls)).
- **Public attribute.** `invoice.total` is an attribute lookup, so renaming the attribute makes the old read raise `AttributeError` unless the class supplies another lookup path.
- **Serialized field.** A JSON key, column name, or record field is part of stored or transmitted data; old payloads keep the old key after a rename, and a reader that expects the new key does not find it.
- **Environment variable or command option.** `ACME_MODE` or `--mode` is an external interface used by scripts and deployment configuration; renaming it changes what those callers must pass.

A rename in any of these kinds is a caller-visible change, not a style cleanup. Whether the project promises the old or new name, and how a transition is signalled, is the API owner's question, named in the ownership footer.

## Deprecation Signalling Is A Consequence

A caller-visible name that is being replaced can remain as a transition path and be signalled through a deprecation channel; the alternative — deleting the name from one release to the next — is a break that a caller discovers as `ImportError`, `AttributeError`, or `TypeError`. This page does not define the warning channel, its visibility, the removal schedule, or the typed signal; those are the API owner's mechanisms and policy. The source-side consequence is that a compatibility alias keeps the old spelling resolvable while the transition is in force, and that the signal's visibility in one run is not a property this page can settle. The promise and channels behind that signal belong to the API owner named in the ownership footer.

## Worked Case: A Rename Seen By Three Callers

A package declares its wildcard set and a keyword-callable function:

```python
# acme/billing/__init__.py
from .models import Invoice
from .store import load_invoice

__all__ = ["Invoice", "load_invoice"]
```

A consumer uses both names:

```python
from acme.billing import Invoice, load_invoice

invoice = load_invoice(invoice_id="INV-1")
```

The project renames `Invoice` to `SalesInvoice` and `invoice_id` to `invoice_key`, updating `__all__`. The direct import `from acme.billing import Invoice` now raises `ImportError` because the package has no such attribute and no submodule of that name. A consumer that used `from acme.billing import *` no longer binds `Invoice`; its first use raises `NameError`. The keyword call `load_invoice(invoice_id=...)` raises `TypeError` before the function runs. A local rename of a loop variable in the same file would produce none of those observations. The three failures locate the three caller-visible kinds: import path, wildcard set, and parameter name.

Keeping `Invoice` as an alias listed in `__all__` would preserve the import and wildcard paths while the new name is introduced. The alias is a transition, and its signal and schedule belong to the API owner named in the ownership footer.

## What Fails

Each outcome follows from a mechanism bounded above; the language and export rules hold for Python 3.11+.

- `TypeError` naming an unexpected keyword argument. A public parameter was renamed; keyword binding uses the parameter name.
- `ImportError` whose message names the missing symbol and package. The symbol was renamed or removed and no alias supplies the old attribute or a same-named submodule.
- `AttributeError` on an ordinary attribute read. A public attribute was renamed; attribute lookup uses the stored name.
- `NameError` at first use after a wildcard import. The name was omitted from `__all__`, or the wildcard set changed; the wildcard binds only names the package defines or lists.
- A wildcard import binds a function where a submodule was expected. A local definition in `__init__.py` shadows the same-named submodule.
- `SyntaxError` at import of a module with dunder metadata. A `from __future__` statement follows a dunder assignment or an ordinary import; the compiler requires the future statement before those statements.
- `SyntaxError` for `from module import *` inside a function or class body. The wildcard form is allowed only at module level.
- `ImportError` reporting no known parent package. A relative import runs in a module executed as the main script, which has no package context.
- A deprecated name disappears with no visible signal. The channel and its visibility are the API owner's; silent removal is a break, not a deprecation.

Not every departure is a failure: non-ASCII identifiers, a one-letter index, and a familiar alias all compile and run. Only the caller-visible kinds above produce a caller-observable outcome.

## Limits And Evidence

This page reports documented mechanism from the Python 3.11+ language reference, the Python 3.15.2 tutorial and reference pages as rendered at a 2026-11-16 inspection, and the current PEP 8 text; no interpreter, formatter, linter, or checker was run for it, so every example is illustrative.

- PEP 8 is a convention source scoped to the standard library. Its naming and ordering recommendations do not bind another project, and a project's own guide can override them.
- CPython documentation was rendered as 3.15.2 at inspection, while the family scope is Python 3.11+. A construct introduced after 3.11 carries its own gate on its topic page.
- The `__all__` mechanism comes from tutorial text. The same source calls wildcard imports bad practice in production, which is guidance rather than a semantic limit.
- Name mangling, future-statement ordering, relative-import context, and the module-versus-name binding rules are language rules for the named 3.11+ scope. The convention source cited here is PEP 8; this page cites no house style guide.
- The caller-visible kinds are described as binding and lookup consequences, not as a project's compatibility policy.
- No reader-comprehension measurement exists for this page; its structure and examples are documentary reasoning, not a usability claim.

## Ownership And Routing

This page owns the source-convention side: name roles and their enforcement, import forms and the package-context condition, dunder and future-import ordering, the `__all__` wildcard consequence and shadowing case, and the caller-visible name kinds. It interprets only and does not authorize a rename, an export change, a removal, or a tool configuration.

- The public-API promise and deprecation channels are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md#api-contracts-and-deprecation`.
- Layout and import-resolution mechanics are stated in `python-project-reference -> reference/runtime-and-importability.md#runtime-and-importability`.
- Which formatter, linter, or import-sorter rules are in force is a configuration question stated in `python-quality-workflow -> reference/tool-configuration-and-target-selection.md#tool-configuration-and-target-selection`; this page selects no tool.

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence, approval, or completion authority.
