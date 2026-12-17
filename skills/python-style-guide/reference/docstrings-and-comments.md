# Docstrings And Comments

Docstrings and comments serve different audiences: **docstrings** describe a symbol's
public contract to callers and tooling; **comments** explain non-obvious rationale to
maintainers reading the source. Use each deliberately.

## Google-Style Docstrings

Google recommends a docstring for every symbol that is part of the public API, has
nontrivial size, or has non-obvious logic — enough for a caller to use the symbol without
reading its code. Implementation details that matter only to maintainers belong in
comments beside the code.

Scope and exemptions:

- **Public modules, classes, functions, methods, and properties** carry a Google-style
  docstring. Private helpers (`_method`, `_function`) may omit it but carry a concise
  comment after the `def` line when behavior is non-obvious.
- **Test modules and many test methods** may omit docstrings.
- **`@override` methods** need no docstring unless the behavior materially refines the
  base contract or adds details such as side effects. Without `@override`, a docstring is
  expected.
- **Decorated functions and classes** document the behavior after decoration — what
  callers actually observe.
- **Properties** use attribute-style descriptions (`"""The Bigtable path."""`), not
  `Returns ...` sentences.

Enforce the convention with Ruff: `select = ["D"]` is required because `D` rules are not
selected by default; `convention = "google"` then disables every `D` rule not included in
the convention. Under the Google convention, `D400`, `D401`, and `D404` are disabled while
`D405`, `D415`, and `D417` are enabled. The house ruleset re-enables `D400`, `D401`, and
`D404` through a fully qualified `extend-select` in the canonical config at
`python-tooling-guide -> reference/ruff-and-formatting.md`.

### Mandatory Rules

- **Summary line:** House rule — one imperative sentence ending in a period on one
  physical line. Google allows descriptive or imperative summaries consistent within a
  file; PEP 257 prescribes imperative, which this guide adopts. Ruff `D415` enforces
  terminal punctuation (period, question mark, or exclamation point); the house `D400`
  extension enforces the terminal period. Never start a docstring with "This" — for
  example "This function ..." or "This method ..." (house rule enforced by the re-enabled
  `D404`, which flags any "This" opener; the Google convention disables `D404`). Never
  restate the function signature or return type (`D402`).
- **Blank line:** After the summary when the docstring has additional body or sections.
- **Line width:** Wrap code, docstrings, and comments at 88 characters to match
  `line-length = 88`. This is a house choice that explicitly overrides Google's
  80-character summary cap and PEP 8's 72-character docstring and comment cap.
- **Closing quotes:** On their own line for multi-line docstrings (PEP 257); on the same
  line only for one-liners.
- **Class body layout:** In a class body, the docstring sits immediately after the
  `class` line and is followed by a blank line (PEP 257).
- **Never repeat type annotations** inside `Args:` or `Returns:` — the signature is the
  single source of truth. Add semantic constraints the type system cannot express (units,
  invariants, side effects, failure conditions, valid ranges).
- **Section order:** `Args:` → `Returns:` (or `Yields:`) → `Raises:`. Maintain this
  consistent order across the codebase. Ruff `D420` is preview-only and, under the Google
  convention, enforces only this relative order.

### Function And Method Docstrings

```python
def calculate_backoff(
    attempt: int, *, base_seconds: float = 0.5, cap_seconds: float = 30.0
) -> float:
    """Compute bounded exponential backoff delay in seconds.

    Applies full jitter: each delay is a uniform random value between
    0 and the calculated exponential bound.  Used by the Tenacity retry
    loop in `billing.service.charge_invoice`.

    Args:
        attempt: Zero-based retry attempt index. Must be >= 0.
        base_seconds: Initial delay floor before jitter. Must be > 0.
        cap_seconds: Absolute upper bound after exponential growth.
            Must be > base_seconds.

    Returns:
        Delay in fractional seconds, uniformly distributed between
        0 and min(base_seconds * 2^attempt, cap_seconds).

    Raises:
        ValueError: If attempt is negative or any timing bound is non-positive.
    """
```

Key points from the example:

- `Args:` describes **what** each parameter means, not its type. Omit the section entirely
  when every parameter is self-explanatory from its name and the summary.
- `Returns:` describes semantics (units, meaning, edge cases like empty results). Omit
  when the function returns `None` or the summary already fully describes the return.
- `Raises:` lists only exceptions relevant to the **public contract** — the caller might
  catch them specifically. Omit exceptions that indicate API misuse (the contract is
  violated, so behavior is undefined).
- For generators, use `Yields:` instead of `Returns:`, documenting the object produced
  by `next()`, not the generator object.

### Class Docstrings

Document public attributes in an `Attributes:` section:

```python
class RetryPolicy:
    """Exponential backoff policy for transient-failure retries.

    Configure once at startup and inject into every outbound adapter.
    Instances are immutable and safe to share across threads.

    Attributes:
        max_attempts: Total attempts including the initial call (>= 1).
        base_seconds: Initial delay before first retry.
        cap_seconds: Maximum delay regardless of attempt count.
    """

    def __init__(
        self,
        max_attempts: int = 3,
        *,
        base_seconds: float = 0.5,
        cap_seconds: float = 30.0,
    ) -> None:
        """Initialize a retry policy.

        Args:
            max_attempts: Total call attempts including the first.
            base_seconds: Lowest backoff delay before jitter.
            cap_seconds: Hard ceiling on computed delay.
        """
```

Document `__init__` parameters separately in its own docstring — never bury constructor
arguments inside the class-level docstring.

### Module Docstrings

Every non-test module (`.py` file) opens with a docstring summarizing its purpose:

```python
"""Domain models and value objects for the billing capability.

Invoice, LineItem, and Money are immutable dataclasses validated on
construction.  All monetary values use Decimal with ROUND_HALF_EVEN.
"""
```

Place module docstrings before all imports per PEP 257. Keep them concise — one or two
sentences for focused modules, a short paragraph for broader capability facades
(`__init__.py`).

### Package Docstrings (`__init__.py`)

The `__init__.py` of each capability package describes the capability's public surface:

```python
"""Billing domain — invoice creation, charging, and payment reconciliation.

Exports Invoice, LineItem, and Money as immutable domain models, charge_invoice
and void_invoice as service operations, and BillingError and InsufficientFunds
as domain exceptions.
"""
```

### `-OO` Warning

Python's `-OO` flag strips all `__doc__` attributes. Never build runtime validation,
CLI argument parsing, or business logic that depends on `fn.__doc__` being non-`None`.

### Brownfield Consistency

In an existing codebase that already uses NumPy or Sphinx/reST docstrings, match the
prevailing style. Only enforce Google style on new modules and during explicit docstring
migrations.

---

## When To Comment

A comment should answer **why**, not **what**. If the code's intent can be clarified by
renaming a variable or extracting a function, prefer that over a comment. Every comment
in the codebase must earn its maintenance cost — stale or false comments are worse than
no comments.

### Comment These

- **Non-obvious design decision** where upstream contradicts a simpler approach:
  `# SHA-256 is deliberate here, not SHA-512: the downstream system only supports 256-bit hashes.`
- **Algorithm or pattern name** that gives the reader a search target:
  `# Hirschberg's algorithm — O(nm) time, O(min(n,m)) space.`
- **Workaround for an external bug** with a tracking reference:
  `# Workaround for boto3 issue #1234: S3 copy_object corrupts Content-Encoding on files >5 GB. Remove after boto3 >= 1.35.`
- **Concurrency or ordering invariant** the type system cannot enforce:
  `# acquire(lock_a) MUST precede acquire(lock_b) everywhere to prevent deadlocks.`
- **Magic number justification** when extracting a constant would reduce readability:
  `TIMEOUT_SECONDS = 90  # ALB idle timeout (60s) + 30s grace for TLS renegotiation`
- **Protocol quirk or non-obvious standard**:
  `# RFC 7230 §4.1.2: trailing whitespace after chunk-size is optional but common.`
- **Performance-sensitive path** with measured justification:
  `# Inline dict literal beats dict() constructor by ~15% in hot path (benchmarked 2025-12 on CPython 3.12).`
- **Security-sensitive invariant**:
  `# Constant-time comparison required: the input is an HMAC derived from user-controlled data.`
- **TODO for future work** with an owner and tracking reference:
  `# TODO(billing-team): BILL-567 — Replace polling loop with pub/sub once the queue API ships.`

### Do Not Comment These

- **Narrating what the code does:** Delete the comment — the code is the authority on
  *what*.
- **Restating an obvious operation** (`# Increment counter by 1` above `count += 1`):
  Delete it.
- **Explaining a poorly named variable:** Rename the variable.
- **A long block describing a code section:** Extract the section into a well-named
  function with a docstring.
- **Commented-out code with `#` or `"""` fences:** Delete it — git history preserves old
  code, and Ruff `ERA001` flags commented-out code as dead code.
- **Obvious type or parameter restatement:** Delete it — types live in signatures.
- **ASCII diagrams or complex formatting:** Replace with a concise written description or
  a link to external docs.
- **Rants, jokes, or attributions** (`# added by Bob on 2023-03-14`): Delete them — git
  blame is authoritative.
- **Closing-brace annotations** (`# end if`, `# end for`): Delete them — Python's
  indentation already scopes blocks visually.

### Comment Style Rules

- **Block comments** are complete sentences starting with `# ` (hash, single space).
  Capitalize the first word. End sentences with periods.
- **Inline comments** are separated from code by at least two spaces. Use them sparingly —
  a well-named variable is usually better. The comment starts with `# `.
- **Multi-paragraph block comments** separate paragraphs with a line containing only `#`.
- **TODO comments** use `# TODO(<owner>): <issue-url-or-key> — <explanation>`. This house
  format satisfies both Google (which prefers a resource or bug link and discourages bare
  usernames) and Ruff `TD002`/`TD003` (author and issue link). If a repository enforces
  Google's link-only form, configure `ignore = ["TD002"]` at project level.
- **Never use triple-quoted strings** as block comments inside function bodies — they
  become stray string literals, not docstrings, and are visible in `dis` output.

### The Refactoring Litmus Test

Before writing a comment, ask: **"Can I make the code say the same thing?"**

1. Can I give this block a name by extracting a function?
2. Can I replace an index or magic number with a named constant?
3. Can I introduce an intermediate variable whose name tells the story?
4. House tip: can I use tuple unpacking to name anonymous elements?

If the answer is yes, do that instead. If the code genuinely cannot express the
rationale, write the comment. The goal is **sparse, high-signal comments** that a
future maintainer will be grateful to find.
