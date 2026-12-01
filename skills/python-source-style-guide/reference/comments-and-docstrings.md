# Comments And Docstrings

This page answers what a comment and a docstring each establish, where the interpreter stores one and ignores the other, and what a documentation format changes when it is rendered. It refuses the adjacent question of what an annotation means at parse, check, and run time; that question belongs to the annotation page, and this page keeps only the documentation consequence.

## Ordered Inventory

1. The documentation surfaces a reader can confuse: a source comment, a docstring, and the behaviour that executes.
2. The first-statement rule that decides whether a string literal becomes `__doc__`.
3. Attribute and additional docstrings, which only a parsing tool can read.
4. What a markup format changes in rendered output, and what converting one costs.
5. A worked divergence between a documented promise and implemented behaviour.
6. What documentation cannot establish about runtime behaviour, delivery, or reader comprehension.

## Comments Address Maintainers, Docstrings Address Callers

A comment is source text for the person reading the file. In Python 3.11+ the parser ignores it; it is not stored on the object, does not appear in `__doc__`, and does not survive into the compiled code object. PEP 8 recommends comments for non-obvious code and warns that an inaccurate comment is worse than none, because a reader trusts it ([PEP 8: Comments](https://peps.python.org/pep-0008/#comments)).

A comment states an intent; it does not enforce one:

```python
# Raises QuantityError when quantity is zero or negative.
def price_for(quantity: int) -> Decimal:
    return unit_price * quantity
```

The comment promises a failure that no code produces. `price_for(0)` returns `Decimal("0")`, no exception is raised, and a caller never sees the comment. The defect is not that the comment is informally worded; it is that a caller-facing promise was recorded in a surface no caller can observe and no test reads.

A caller relies on the signature, the behaviour, and the project's public promise. A docstring records part of what the caller can read; a comment records none of it. When a guarantee matters to a caller, put it in the contract surface and make the code keep it, rather than relying on a comment to warn maintainers away. Public API promises are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`; this page does not restate them.

## The First-Statement Rule And `__doc__`

PEP 257 defines an ordinary docstring as a string literal that is the first statement in a module, function, class, or method definition; that literal becomes the object's `__doc__` ([PEP 257: What Is A Docstring?](https://peps.python.org/pep-0257/#what-is-a-docstring)). The rule is positional: the string must be the first statement, not merely the first text after the signature.

```python
def read_invoice(invoice_id: str) -> Invoice:
    """Return the invoice identified by `invoice_id`.

    The result reflects the latest committed version.
    """
    ...
```

`read_invoice.__doc__` contains that literal. PEP 257 recommends a concise summary and, when useful, a blank line followed by detail; it does not require a markup system ([PEP 257: Multi-line Docstrings](https://peps.python.org/pep-0257/#multi-line-docstrings)).

Two placement mistakes change the result silently:

```python
def read_invoice(invoice_id: str) -> Invoice:
    invoice = _load(invoice_id)
    """Return the invoice identified by `invoice_id`."""
    return invoice
```

The string is no longer the first statement, so `read_invoice.__doc__` is `None`. The module still imports and the function still runs.

A second bound is the compile mode. Under CPython 3.11+ the `-OO` command-line option compiles without docstrings, so an object defined in a module compiled in that mode has `__doc__` set to `None` even though the source shows a docstring ([Python command line: `-OO`](https://docs.python.org/3.15/using/cmdline.html#cmdoption-OO)). Code that reads `__doc__` at run time therefore depends on how the module was compiled, not only on what the file contains.

`inspect.getdoc` reads the same attribute, cleans indentation, and can fall back to a base class for a class, method, property, or descriptor when the object has no docstring of its own ([Python 3.15.2 `inspect.getdoc`](https://docs.python.org/3.15/library/inspect.html#inspect.getdoc)). That fallback is a library convenience; it does not make an inherited description accurate for the subclass.

## Attribute And Additional Docstrings Are Tooling Texts

PEP 257 names two further string positions. A string immediately after a simple assignment at module or class level is an **attribute docstring**, and a string immediately after another docstring is an **additional docstring**; PEP 257 describes them as material for tools that extract documentation from source ([PEP 257: Specification](https://peps.python.org/pep-0257/#specification)). Neither is the object's ordinary first-statement docstring, and the compiler does not attach either one to the attribute it appears to describe.

```python
class Invoice:
    """A billable record."""

    total = Decimal("0")
    """Net amount before tax."""
```

`Invoice.__doc__` is the class docstring. The second string is not attached to `Invoice.total`; reading `Invoice.total.__doc__` returns the bound object's own docstring, not this text. A documentation tool can present the attribute text only if that tool deliberately parses attribute docstrings.

An additional string behaves the same way:

```python
def invoice_total() -> Decimal:
    """Return the net total."""
    """Explanation for a tool that extracts additional docstrings."""
    return Decimal("0")
```

`invoice_total.__doc__` contains only `Return the net total.` The second literal does not extend it, and a string placed after executable statements is not a docstring at all. Keep information a caller needs inside the first, multi-line docstring unless the project's chosen toolchain deliberately supports another form.

## Markup Changes Rendering, Not `__doc__`

PEP 257 leaves the markup open, so a project's established format is a toolchain and audience decision rather than a language rule. Google's guide uses `Args`, `Returns`, and `Raises` sections; numpydoc uses `Parameters`, `Returns`, and `Raises` headings with underlined section rules ([Google Python Style Guide: Comments And Docstrings](https://google.github.io/styleguide/pyguide.html#s3.8-comments-and-docstrings); [numpydoc format](https://numpydoc.readthedocs.io/en/stable/format.html)). Both are publisher conventions, and both pages are rolling as inspected on 2026-11-16.

```python
def read_invoice(invoice_id: str) -> Invoice:
    """Return the invoice identified by ``invoice_id``.

    Parameters
    ----------
    invoice_id : str
        Stable identifier assigned by the billing system.
    """
    ...
```

In every format, `__doc__` holds the raw text, including the markup. What changes is the generated page: a renderer that implements the format can turn the section into a parameter definition list, link a type, add an index entry, or number a heading; a renderer that does not implement it displays the same characters as ordinary text. Sphinx's Napoleon extension is one example of a parser that reads Google- and NumPy-style sections ([Sphinx Napoleon](https://www.sphinx-doc.org/en/master/usage/extensions/napoleon.html)); a different generator may recognize neither.

Conversion cost is therefore not a find-and-replace. Changing a format means rewriting docstrings across the project, changing or adding the generator extension that parses them, rebuilding and reviewing every rendered page for lost sections and broken cross-references, and accepting that any tool reading the old headings sees plain text until it is updated. A format conversion changes build output, not runtime behaviour, and it is not justified by one format being intrinsically clearer. Preserve an established Google, NumPy/numpydoc, reStructuredText, or other documented format unless the project has decided to pay that cost.

## A Documented Promise That Diverges From Behaviour

```python
def read_invoice(invoice_id: str) -> Invoice:
    """Return the invoice identified by `invoice_id`.

    The result reflects the latest committed version.

    Raises:
        InvoiceNotFound: No invoice exists for `invoice_id`.
    """
    return _CACHE.get(invoice_id)
```

A caller reads the docstring, or the page generated from it, and treats two statements as promises: the result is fresh, and a missing identifier raises `InvoiceNotFound`. Neither promise is implemented. `read_invoice("missing")` returns `None`; no `InvoiceNotFound` is raised; import succeeds; no warning is emitted. `read_invoice.__doc__` and `help(read_invoice)` still display the promise, and the built documentation repeats it.

The failure surfaces later and elsewhere. A caller that writes `try: invoice = read_invoice(key) except InvoiceNotFound: ...` catches nothing, then fails on `invoice.total` with an `AttributeError` whose traceback points at the use site rather than the contract mismatch. A test that only checks the successful path stays green. The docstring is not wrong about syntax or type; it is a promise the code does not keep.

Diagnosing the divergence requires three records kept separate: the documented text, the executed behaviour, and the project's public promise. The interpreter cannot compare them, and the docstring cannot cause the raise. The decision is whether the implementation or the promise is wrong; for a public symbol, that is an API decision owned by the reference API page routed below, not a documentation edit made unilaterally.

## What Documentation Cannot Establish

- **Runtime enforcement.** A docstring that says an argument must be positive does not validate it; the function accepts a negative value and returns whatever the code computes. An annotation is no more enforced at run time; per-construct runtime gaps are stated in [Annotations And Typing Idioms](annotations-and-typing-idioms.md).
- **Accuracy or freshness.** A docstring records what someone wrote. Only a test, a contract check, or an executed call establishes that the current code keeps it, and the divergence case above shows a stale promise surviving import, `help()`, and a documentation build.
- **Tool consumption.** An attribute docstring, an additional docstring, or a markup section is read only when the chosen tool implements that parse. The observable check is the rendered output, not the source text.
- **Delivery.** Whether generated documentation, stubs, or other declared consumer surfaces are built and shipped is a distribution question; it is routed below rather than inferred from a docstring.
- **Supported versions.** Docstring text can claim any Python range. The statement in the text adds no compatibility promise and is not evidence that the range was tested.
- **Reader comprehension.** A clear-looking docstring is not evidence that a reader understood it; no comment or docstring format has a measured comprehension guarantee.

## What Fails

Each entry is an observable outcome, not a style preference.

- A docstring follows an executable statement: the function runs, but `func.__doc__` is `None`.
- A second string follows the docstring: `__doc__` contains only the first literal, and the extra text is invisible to `help()` and to any tool that reads `__doc__`.
- An attribute docstring is expected at `obj.attr.__doc__`: the attribute holds the value's own docstring, not the source text, and the attribute description is missing unless a tool parses it.
- A module is compiled with `-OO`: `__doc__` is `None` at run time although the source still shows the docstring.
- `help()` or a generated page prints a freshness or failure promise the code does not keep: import, definition, and the successful path raise no signal.
- A markup section renders as plain text because the generator has no parser for that format: the characters survive, but the heading, list, and links do not.
- A format conversion drops a section because its heading was not mapped: the loss appears in the rebuilt page, not in a runtime error.
- A comment contradicts the code and misleads review: no exception, log entry, or test failure reports it; only reading the source exposes it.

## Limits And Evidence

This page reports documented mechanism from PEP 257, the CPython 3.15.2 language and library documentation, and the named publisher guides; no interpreter, documentation build, or generator was run for it, so every example is illustrative.

- The first-statement rule and the `__doc__` attribute hold under the Python 3.11+ scope; CPython documentation was rendered as 3.15.2 on 2026-11-16, and a construct introduced later carries its own gate.
- The `-OO` statement is the CPython command-line behavior documented for 3.15.2. It describes compilation, not source content, and other implementations are not covered here.
- PEP 257 defines docstring conventions; the interpreter does not enforce them, and the PEP mandates no markup format.
- Google's guide, numpydoc, and Sphinx are mutable publisher pages inspected on 2026-11-16. The numpydoc `stable` page surfaced no numbered release. They describe their own ecosystems and do not bind an unrelated project.
- Attribute and additional docstrings are tooling conventions. This page makes no claim about any unnamed tool reading them.
- The divergence case is hypothetical and was not executed. It shows the mechanism by which a documented promise can survive unchanged while behaviour differs; it does not report a real project.
- No reader-comprehension measurement exists for this page, and no documentation-generator configuration, theme, or build selection is stated.

## Ownership And Routing

This page owns the documentation-text conventions: the comment-versus-caller-contract boundary for source text, the first-statement rule, `__doc__`, attribute and additional docstrings as tooling texts, markup rendering effects and conversion cost, and the diagnosis of a documented promise that diverges from behaviour. It interprets only and authorizes no documentation edit, build, or configuration change.

- An annotation validates nothing at run time; per-construct runtime gaps are stated in [Annotations And Typing Idioms](annotations-and-typing-idioms.md).
- The public-API promise and deprecation channels are stated in `python-project-reference -> reference/api-contracts-and-deprecation.md#what-a-public-promise-covers`.
- What a project declares and ships as a consumer documentation surface is a distribution question: `python-package-distribution -> reference/metadata-and-declared-surface.md#static-and-dynamic-metadata`, the `Metadata And Declared Surface` question.
- Whether a disagreement about a documented form is a hazard or a convention is settled by the evidence order in [Method And Decision Order](python-source-style-guide.md); this page does not set that order.

A route is a reading pointer; it grants no operation, tool, edit, permission, sequence, approval, or completion authority.
