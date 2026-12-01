# Configuration, Secrets, And Data Boundaries

This page answers which source supplied a configuration value, whether that value is
present, correctly typed, and validated, and which output route can expose it. It covers
the process-environment mapping, third-party loader products and their own precedence,
TOML parsing, randomness intended for security purposes, the hazards `pickle` and `json`
carry, and masking as a property of one serializer. It refuses the adjacent
question of whether a particular value is sensitive, where it may be stored, how long it
is retained, and which channel delivers it to a deployment; that is a local policy and
deployment decision rather than a mechanism, and the requester or organization owns it.
Why one record appears twice, or why a formatter drops a field, is the record page's
question and is routed below rather than answered here.

## What This Page Uses, In Order

1. The environment mapping: captured at first import, exported on mutation.
2. Presence, string type, and validation as three separate facts.
3. Third-party loader products and their own documented precedence.
4. TOML parsing, its parse-only operation, and its branch bound.
5. Security-purpose randomness: `secrets` and `random`.
6. Serialization hazards in `pickle` and `json`.
7. Masking as local to one serializer.
8. One worked sentinel case and an observable diagnostic inventory.

## The Environment Mapping: Captured Once, Exported On Mutation

CPython 3.15.2 [`os`](https://docs.python.org/3.15/library/os.html) (inspected
2026-11-16) describes `os.environ` as a mapping object whose keys and values are strings
representing the process environment. The mapping is captured the first time the `os`
module is imported, and environment changes made after that moment are not reflected in
`os.environ`, except for changes made by modifying `os.environ` directly. Modifying the
mapping calls `putenv()` automatically, which is what exports the change into the process
environment. On Unix, keys and values use `sys.getfilesystemencoding()` with the
`surrogateescape` error handler, and `os.environb` stays synchronized with the mapping.

```python
import os

at_first_read = os.environ.get("APP_MODE")  # the value present when os was imported
os.environ["APP_MODE"] = "batch"            # mapping mutation, exported through putenv()
after_mutation = os.environ["APP_MODE"]     # "batch"
```

The fragment is illustrative and was not executed. The mutation line is the documented
export; the following line reads back through the same mapping and therefore sees the
change. A change made after capture by any mechanism other than modifying the mapping is
not reflected in `os.environ`.

Two consequences matter at the process boundary. First, because keys and values are
strings, the mapping carries no type: `"1"`, `"false"`, and `"0.5"` arrive as text.
Second, a child process started after a mapping mutation inherits the exported value.
The second step is a plain-language inference rather than a documented statement: the
inspected `os` page states the export through `putenv()` and does not state child-process
inheritance, which is standard process semantics rather than a quoted sentence. Treat it as
a consequence of export, not as a promise the `os` documentation makes.

## Presence, String Type, And Validation Are Three Facts

Presence asks whether a key exists, type asks what the process can do with the text, and
validation asks whether the application accepts it. The environment answers only the
first two, and it answers the second with one type. In the CPython 3.15.2 mapping
described above (inspected 2026-11-16), `os.environ.get("X")` returns `None` when the key
is absent and `""` when it is present with an empty value, while `os.environ["X"]` raises
`KeyError` when the key is absent. Neither call establishes that the value is usable.

The recurring failure is a truthiness test on text. In the Python 3.11+ language this
reference covers, a non-empty string is truthy, so the value `"false"` reads as enabled:

```python
import os

raw = os.environ.get("FEATURE_ENABLED")
enabled = bool(raw)  # "" -> False, "false" -> True
```

That expression evaluates to `True` for `"false"` and to `False` for `""`; it is
illustrative, not a test. It also conflates an absent key with an empty one, because both
become falsy. A parser that reports the three facts separately keeps them visible:

```python
def parse_flag(raw: str | None) -> tuple[bool, bool, bool | None]:
    """Return (present, valid, enabled)."""
    if raw is None:
        return False, False, None
    if raw == "true":
        return True, True, True
    if raw == "false":
        return True, True, False
    return True, False, None  # present, but not a recognized value
```

Called with `None`, `"true"`, `"false"`, and `"maybe"`, that parser returns
`(False, False, None)`, `(True, True, True)`, `(True, True, False)`, and
`(True, False, None)`. The example is illustrative and was not executed. The accepted
spellings are an application convention; this page sets none, and `"false"`, `"0"`, and
the empty string mean only what the project's own contract says they mean. A required
setting can fail without echoing its value:

```python
token = os.environ.get("API_TOKEN")
if not token:
    raise RuntimeError("required API_TOKEN is missing")
```

The snippet is illustrative and was not executed. It treats absent and empty as the same
finding, which matches only when the project's contract says so. The observable failure
names the missing key and never interpolates the value; it certifies that one output
route, not every route the value can take.

## Loader Products Carry Their Own Precedence

A third-party settings loader is a separate product with its own documented source order,
its own extension points, and its own version. pydantic-settings v2.16.2
([source-hook documentation](https://github.com/pydantic/pydantic-settings/blob/v2.16.2/docs/index.md),
inspected 2026-11-16) documents a default order in which constructor values precede the
environment, dotenv, and file-secret sources, with field defaults added afterward. The
same documentation says environment values outrank dotenv values, and that command-line
sources can be added and source hooks customized.

Three bounds belong to that statement. It is the default order for that product and
version, not a universal Python rule. The `secrets_dir` option identifies a source, and
does not establish that a mounted file exists, that permissions are correct, or that the
named source wins. And precedence and flags do not transfer between products: another
loader's order is established by that loader's own documentation, at its own version,
with its own options. Nothing here selects a loader or endorses an order.

## TOML Parsing Is Parse-Only And Bounded

CPython 3.15.2 [`tomllib`](https://docs.python.org/3.15/library/tomllib.html) (inspected
2026-11-16) parses TOML and does not support writing it. `load()` takes a binary file
object, returns a `dict`, and raises `TOMLDecodeError` for an invalid document. The module
was added in 3.11 with support for TOML 1.0.0, and the 3.15 page records TOML 1.1.0
support as an addition in that release.

The version bound is not cosmetic. The 3.11.18 rendering of the same module page
documents parse-only operation but states no TOML release level, and it carries no
untrusted-input warning. The 3.15.2 page states that a malicious TOML string may cause the
decoder to consume considerable CPU and memory resources, and recommends limiting the
size of data to be parsed. The absence of that warning on the 3.11 branch is a fact about
the page, not evidence that the 3.11 decoder is cheap; no runtime measurement was made
for either branch.

```python
import tomllib

with open("pyproject.toml", "rb") as handle:  # binary mode is the documented input
    document = tomllib.load(handle)           # a plain dict of TOML data
```

The fragment is illustrative and was not executed. Parsing establishes syntax and
structure, not acceptance: the returned object holds TOML's tables, arrays, and scalar
values, and whether a value is a valid setting is the application's next step. A file
name in an example is a placeholder, not a claim about a project.

## Security-Purpose Randomness

CPython 3.15.2 [`secrets`](https://docs.python.org/3.15/library/secrets.html) (inspected
2026-11-16) documents the module as generating cryptographically strong random numbers
suitable for managing data such as passwords, account authentication, security tokens,
and related secrets. It says `secrets` should be used in preference to the default
pseudo-random number generator in `random`, which is designed for modelling and
simulation rather than for security or cryptography. `SystemRandom` draws on the
highest-quality sources provided by the operating system, and the token helpers return
random strings; the documentation states no universal token size.

Generation is the whole claim. The module returns values and documents no storage,
retrieval, rotation, or revocation, so a generated token is not a managed credential. That
separation is a boundary statement, not a second mechanism.

## Serialization Formats And Their Hazards

Each format carries a different hazard, and none of them is a safe place for a value
merely because the value was masked somewhere else.

`pickle` is an arbitrary-code-execution hazard. CPython 3.15.2
[`pickle`](https://docs.python.org/3.15/library/pickle.html) (inspected 2026-11-16) states
that malicious pickle data can be constructed to execute arbitrary code during
unpickling, and that data from an untrusted source or data that could have been tampered
with must not be unpickled. The same page notes that safer serialization formats such as
JSON may be more appropriate for untrusted data, and that deserializing untrusted JSON
does not in itself create an arbitrary-code-execution vulnerability. Unpickling a class
instance additionally requires the class definition to be importable and in the same
module. The hazard therefore attaches to the byte string's provenance, not to the code
that calls `loads`.

`json` carries two documented fidelity gaps. CPython 3.15.2
[`json`](https://docs.python.org/3.15/library/json.html) (inspected 2026-11-16) states that
keys in JSON objects are always strings, that all dictionary keys are converted to strings
on encoding, and that `loads(dumps(x))` therefore differs from `x` when `x` has non-string
keys; `sort_keys` sorts before that conversion. The defaults are `skipkeys=False`,
`ensure_ascii=True`, and `allow_nan=True`, and with `allow_nan` true the encoder emits
`NaN`, `Infinity`, and `-Infinity`, which the page describes as outside the JSON spec
while the decoder understands them as corresponding float values. `allow_nan=False`
refuses those values instead, and `parse_constant` and `parse_float` allow stricter
decoding. The format's object model is a map with string keys, an array, a string, a
number, a boolean, or null, so a Python value outside that model either changes shape on
the way out or has no direct representation.

```python
import json

json.loads(json.dumps({1: "one"}))            # {'1': 'one'}: the key is now text
json.dumps({"value": float("nan")})           # {"value": NaN}: outside the JSON spec
json.dumps({"value": float("nan")}, allow_nan=False)  # refuses the value
```

The fragment is illustrative and was not executed.

## Masking Belongs To One Serializer

Pydantic v2.14.1 ([secret types](https://github.com/pydantic/pydantic/blob/v2.14.1/pydantic/types.py),
[serialization](https://github.com/pydantic/pydantic/blob/v2.14.1/docs/concepts/serialization.md),
inspected 2026-11-16) documents `SecretStr` masking in `repr()` and `str()` and in default
JSON output, while `get_secret_value()` and a custom field serializer can reveal the
plaintext. Python-mode `model_dump()` may still contain a secret object whose
representation is masked. The mask therefore belongs to one serializer's view, not to the
value: another serializer, an exception message, an export payload, or a template can
present the same value in clear text.

The bound is the product and version. The guarantee is stated for those Pydantic 2.14.1
representations, not for Python's exception text, not for an arbitrary logging or export
route, and not for another version of the library. Masking is a display property, not an
access control, a vault, or a guarantee about every output path.

## Worked Case: A Sentinel Absent From One Captured Route

A test that asserts a sentinel is absent from one captured output certifies that route and
nothing more. Suppose a settings object holds a non-production sentinel in a
`SecretStr`, one route renders the object, and a second route builds an export payload:

```python
import json

from pydantic import SecretStr

SENTINEL = "cfg-sentinel-not-a-real-credential"
token = SecretStr(SENTINEL)

captured_display = repr(token)
captured_export = json.dumps({"token": token.get_secret_value()})

assert SENTINEL not in captured_display   # the documented mask holds on this route
assert SENTINEL in captured_export        # a different serializer exposes the value
```

Both statements are illustrative and were not executed; they rest on the documented
Pydantic 2.14.1 behavior above. The first assertion passes because the representation
masks the value, and it is the sentinel-absence check the page is describing. The second
assertion is deliberately kept in the case: the export route calls `get_secret_value()`
and hands the plaintext to a different serializer, so the sentinel appears there. Read
together, they show why a masking type cannot be tested once and trusted everywhere.

The same shape applies to every route the change touches. A captured error message, a
captured serialization, and a captured export are separate observations; each test
establishes absence on the path it captured and says nothing about the others. A passing
sentinel test is not evidence that the value is absent from an untested route, and a
masked representation is not evidence that another serializer is safe.

## Failures And Diagnostics

Each entry is an observable outcome located under the documentation cited above. Dates in
parentheses are the inspection dates for the statements the observation rests on.

- **A required setting is reported missing.** `os.environ.get("API_TOKEN")` returned
  `None`, the key is absent, and a failure that names the key without its value locates
  the absence without exposing anything (3.15.2; inspected 2026-11-16).
- **A required setting is present and empty.** The same `get` returns `""`, and a
  truthiness guard reports it as missing; the two findings differ only if the code
  distinguishes `None` from `""` (CPython 3.15.2 mapping; inspected 2026-11-16).
- **A disabled feature reads as enabled.** `bool("false")` is `True`; the parse outcome
  is valid-and-enabled unless the code compares against accepted spellings (Python 3.11+
  truthiness; the accepted spellings are the application's convention).
- **A numeric setting raises on conversion.** The mapping returned text such as
  `"eighty"`, and `int(...)` raised `ValueError`; the failure is a validation outcome, not
  a missing key (CPython 3.15.2; inspected 2026-11-16).
- **A subscripted key raises `KeyError`.** `os.environ["NAME"]` names an absent key,
  whereas `get` would have returned `None` (CPython 3.15.2; inspected 2026-11-16).
- **A process value changes after capture and `os.environ` still reports the old one.** The
  mapping was captured at first `os` import; only mutations made through it are
  reflected (3.15.2; inspected 2026-11-16).
- **A child process sees a value the parent exported.** The export through `putenv()` is
  documented; the inheritance step is a plain-language inference, not a quoted `os`
  sentence.
- **A TOML document fails to parse.** `tomllib.load()` raised `TOMLDecodeError` for an
  invalid document; the file is rejected rather than silently defaulted (3.15.2;
  inspected 2026-11-16).
- **A JSON round trip changes a key or admits a non-spec number.** A non-string key comes
  back as text, and `NaN` is emitted with the default `allow_nan=True` even though it is
  outside the JSON spec (3.15.2; inspected 2026-11-16).
- **Unpickling untrusted bytes runs code, or a class instance will not load.** The
  documented outcome for malicious data is arbitrary code execution during unpickling; an
  instance whose class is not importable in the same module fails to reconstruct
  (3.15.2; inspected 2026-11-16).
- **A masked value appears in clear text on another route.** The sentinel is absent from
  `repr()` and present in the export payload built from `get_secret_value()` (Pydantic
  2.14.1; inspected 2026-11-16).

## Limits And Evidence

This page reports documented mechanism only: no example was executed, and no project,
environment, deployment, or output pipeline was inspected.

- CPython statements come from the 3.15.2 renderings inspected on 2026-11-16, inside the
  family's Python 3.11+ scope. The `tomllib` paragraph separately states what the 3.11.18
  rendering does and does not document; the absence of a warning there is a page fact,
  not a runtime measurement.
- The pydantic-settings v2.16.2 and Pydantic v2.14.1 statements are product documentation
  for those versions. They are separately scoped evidence and not a tested compatibility
  pair. A later release can change a source order, a serializer, or a masking rule.
- The child-process inheritance of an exported environment variable is a plain-language
  inference with one sourced premise (export through `putenv()`) and one premise from
  standard process semantics. It is not stated by the inspected `os` page.
- A sentinel test covers the paths it captured. It does not cover a traceback, a
  downstream collector, another serializer, a build artifact, or an untested export, and
  no masking claim here is a whole-system secrecy guarantee.
- This page does not classify data, approve a store, set retention, choose a delivery
  channel, define a rotation cadence, or state a breach response. Those are local policy
  and deployment decisions, and none of them follows from a mechanism stated here.
- No universal source precedence, token size, or validation rule is stated. Each loader,
  format, and masking behavior stays with its named product, version, and mode.

## Ownership And Routing

This page interprets configuration sources, validation, randomness generation,
serialization hazards, and output-route boundaries. It is passive: it does not change a
configuration, validate a project, authorize a channel, or promise secrecy. A route is a
reading pointer and grants no operation, tool, edit, sequence, approval, or completion
authority.

- Hierarchy, propagation, and record mechanics are stated in
  [Logging And Records](logging-and-records.md#record-content); this page names only the
  output-route question that reaches them.
- A request to change a project's configuration or the behavior it controls is a
  production change, not a reference answer; that work belongs to the
  `python-project-writer` operation.
- Whether a value is sensitive, which store is approved, how long it is retained, which
  channel delivers it, and how a credential is rotated remain with the requester or the
  organization; no answer page owns that decision.
