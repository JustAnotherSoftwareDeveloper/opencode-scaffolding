# Functions, Classes, And APIs

Write predictable functions, classes, and value transformations that avoid JavaScript's
well-known runtime footguns (`this` detachment, field-init overwrites, falsy coercion,
shallow mutation, and callback arity).

## Function Signatures And Options Objects

- **Switch to an options object beyond 2–3 parameters or whenever boolean flags appear:**
  `fetchOrders({ tenantId, includeArchived: true, limit: 50 })` is self-documenting and
  extensible without breaking callers, whereas `fetchOrders(tenantId, true, 50, false)` is
  error-prone.
- **Prefer pure functions and composition over class hierarchies:** Use plain modules and
  factory functions returning typed interfaces for services and repositories. Use classes
  when encapsulating long-lived stateful resources (connection managers, domain `Error`
  subclasses, `Disposable` handles) or when an SDK/framework contract requires one.

## Receivers (`this`) And Class Field Traps

- **Detached methods lose `this`:** Passing `service.handle` as a callback (`items.map(service.handle)`
  or `emitter.on("data", service.handle)`) drops the receiver unless bound. TypeScript
  does **not** always catch unbound methods by default — enforce
  `@typescript-eslint/unbound-method` (or Biome equivalent), or wrap explicitly:
  `emitter.on("data", (chunk) => service.handle(chunk))`.
- **Avoid class parameter properties (`constructor(private readonly db: Db)`):** They are
  non-erasable syntax rejected by `erasableSyntaxOnly: true` and Node native type
  stripping. Declare fields explicitly and assign them in the constructor.
- **Watch `useDefineForClassFields: true` (standard for `target: ES2022+`):** An
  uninitialized subclass property (`override foo: string;`) compiles to
  `Object.defineProperty(this, "foo", { value: undefined })` and silently overwrites a
  value set by the base constructor! Use `declare foo: string;` if only narrowing the
  inherited type without re-initializing.
- **Distinguish TS `private` from ECMAScript `#private`:** TS `private` is compile-time
  only (visible in `Object.keys()` and JSON serialization). Use `#field` when true
  runtime encapsulation and non-enumerability are desired (e.g., hiding credentials on a
  client instance).

## Values, Defaults, Cloning, And Iteration

- **Use `??` (nullish coalescing), not `||`, for defaults:** `0`, `""`, `false`, and `NaN`
  are valid values that `||` silently clobbers:

```ts
const port = config.port ?? 3000;          // preserves 0 (ephemeral port)
const retries = options.retries ?? 3;      // preserves 0 (no retries)
```

- **Destructuring defaults only trigger on `undefined`, never on `null`:**
  `const { limit = 50 } = { limit: null }` yields `limit === null`. Normalize nullable
  fields explicitly or handle them in the boundary Zod schema.
- **Object spread (`{ ...obj }`) and `[...arr]` are shallow copies:** Nested objects and
  arrays remain shared references. Use `structuredClone(value)` for deep cloning plain
  data graphs (noting it throws on functions and drops class prototypes).
- **Avoid `for...in` on arrays and plain data:** `for...in` walks inherited prototype keys
  as strings. Use `for...of` for iterables and `Object.entries()` / `Map` entries for
  key-value traversal.
- **Guard against callback-arity mismatch:** Higher-order helpers like `Array.prototype.map`
  pass `(value, index, array)` to callbacks. Passing a multi-argument function directly
  (`["10", "20", "30"].map(parseInt)` → `[10, NaN, NaN]`) passes the index as the radix!
  Always wrap external functions in an explicit arrow: `items.map((s) => Number.parseInt(s, 10))`.
- **Use deterministic code-unit sorting when order matters:** Bare `Array.prototype.sort()`
  converts numbers to strings (`[10, 2].sort()` → `[10, 2]`), and `localeCompare()` varies
  by OS locale. Write explicit comparators:

```ts
const sortedNames = [...names].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
const sortedNums = [...nums].sort((a, b) => a - b);
```

## Deprecating Public APIs

Mark superseded exports with JSDoc `@deprecated` stating the exact replacement and
removal target so IDEs and linters guide callers without breaking them abruptly:

```ts
/** @deprecated Use `createInvoiceV2` instead; scheduled for removal in v3.0. */
export function createInvoiceLegacy(input: LegacyInput): Invoice { ... }
```
