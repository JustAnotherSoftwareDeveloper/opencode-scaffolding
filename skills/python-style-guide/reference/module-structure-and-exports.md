# Module Structure And Exports

Clean module boundaries prevent circular imports, keep diffs small, and make public
contracts unmistakable to both humans and static type checkers.

## Shared-By-Default Capability Packages And File Cohesion

Organize code by domain capability (`src/lib/<capability>/`, or `src/<pkg>/<capability>/`
for published libraries) rather than dumping everything into a single 1,000-line script or
a grab-bag `utils.py`:

- **Target ~50–250 lines per module** with one cohesive responsibility (`models.py`,
  `service.py`, `repository.py`, `parser.py`, `validate.py`, `render.py`). Treat ~300 lines
  as a soft split trigger before a module becomes a monolith.
- **Public facade in `__init__.py`:** Re-export the capability's stable symbols in
  `__init__.py` and declare `__all__`. External callers and sibling capabilities import
  from the package facade (`from lib.billing import Invoice, create_invoice`) instead of
  reaching into private submodules (`from lib.billing._internal import ...`).
- **Promote shared primitives deliberately:** Place domain-neutral helpers reused across
  multiple capabilities (atomic file writes, path containment, clock/ID helpers, canonical
  JSON formatting) in a minimal `src/lib/shared/` package for greenfield user
  applications, or in the Layer 0 `lib.errors` module and named Layer 0 foundational
  packages (`lib.fs`, `lib.markdown`, `lib.json_schema`) when strict acyclic separation is
  enforced. Centralized `scripts/python/` enforces the named Layer 0 rule with zero
  `shared/` grab-bag.

## Explicit Re-Exports Under PEP 561 (`py.typed`)

Under **PEP 561**, `py.typed` is the typed-package marker. Per the official Python typing
specification, imported symbols inside a `py.typed` package are treated as **private by
default** by Pyright and mypy (`--no-implicit-reexport`). Downstream typed callers fail with
*"is not exported from module"* unless you re-export explicitly using **PEP 484**
redundant-alias re-exports (`from .mod import Sym as Sym`) or `__all__`:

```python
# src/lib/billing/__init__.py
"""Billing domain models and invoice operations."""

from .errors import BillingError as BillingError
from .errors import InsufficientFundsError as InsufficientFundsError
from .models import Invoice as Invoice
from .service import charge_invoice as charge_invoice

__all__ = [
    "BillingError",
    "InsufficientFundsError",
    "Invoice",
    "charge_invoice",
]
```

PEP 484 redundant `as` aliases (`from .models import Invoice as Invoice`) satisfy Pyright,
mypy, and Ruff `F401` under PEP 561 packages, and pairing them with `__all__` keeps
runtime `from pkg import *` and documentation generators aligned.

## Import Hygiene And Submodule Shadowing

- **Group and sort imports consistently:** Standard library, third-party, then local
  imports (enforced automatically by Ruff `I`). Prefer absolute imports across packages;
  use explicit single-dot relative imports (`from .models import Invoice`) inside a
  capability package.
- **Import modules or clear facades, never wildcard imports:** Avoid `from module import *`
  in production and test code. Follow Google style's clarity principle: when a symbol name
  is ambiguous without context (`parse`, `load`, `connect`), import the module
  (`import tomllib`, `from lib import billing`) and qualify at the call site
  (`billing.charge(...)`).
- **Never perform I/O, network calls, or global state mutation at import time:** Keep
  `__init__.py` and module top levels side-effect free. Opening DB pools, reading remote
  configs, or registering global handlers during import breaks tests, type introspection,
  and tooling.
- **Beware `__all__` submodule shadowing:** If a package `pkg/` contains a submodule
  `pkg/billing.py` and `pkg/__init__.py` defines `def billing(...):` or re-exports a
  function named `billing`, importing `pkg.billing` later silently rebinds the package
  attribute from the function to the module object. Never name a re-exported symbol the
  same as a sibling submodule file.
- **Break circular imports with architecture, not hacks:** If `a.py` and `b.py` import each
  other, extract shared data models/Protocols into a lower-level `models.py` or
  `protocols.py` module that both depend on. Use `if TYPE_CHECKING:` only for genuine
  type-only back-references, never to paper over tangled runtime dependencies.

## Caller-Visible Name Stability

Renaming a symbol is not a purely cosmetic refactor when callers observe it through any of
these five surfaces:

- **Import paths:** Public packages, modules, classes, functions, and constants.
- **Keyword argument names:** Any non-positional-only parameter name (`/` marks
  positional-only parameters that callers cannot pass by keyword).
- **Object attributes and properties:** Dataclass fields, exception attributes, and
  `NamedTuple` field names.
- **Serialized wire and storage keys:** JSON/TOML/YAML field names, Pydantic aliases, DB
  columns, and message-broker payload keys.
- **Operational interfaces:** Environment variable names, CLI flags/subcommands, exit codes,
  and Prometheus/OpenTelemetry metric names.

Prefix genuinely internal helpers and submodules with a single leading underscore
(`_normalize_key`, `_wire.py`). Reserve double-underscore name mangling (`__attr`) for
rare inheritance-collision protection in public base classes — never as a general
"private" convention.
