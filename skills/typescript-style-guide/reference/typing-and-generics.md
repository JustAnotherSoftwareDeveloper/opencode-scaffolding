# Typing And Generics

Write strict, readable types that preserve real caller-to-callee relationships without
falling back to `any` or drowning maintainers in unmaintainable type-level gymnastics.

## `satisfies` vs. Type Annotations vs. `as` Assertions

- **Use `satisfies` to validate shape while preserving narrow literal inference:**

```ts
const HTTP_STATUS = {
  ok: 200,
  created: 201,
  conflict: 409,
} as const satisfies Record<string, number>;
// HTTP_STATUS.conflict has literal type 409, not number
```

- **Use explicit annotations (`: Config`) on public boundaries and return types** so
  internal implementation refactors cannot accidentally widen or break a caller contract.
- **Avoid `as T` and double assertions (`as unknown as T`):** Assertions silence the
  compiler without validating anything at runtime. Reserve `as` strictly for narrowed
  interop boundaries where an invariant has already been runtime-verified, and document
  why in a one-line comment.

## `unknown`, `noUncheckedIndexedAccess`, And `exactOptionalPropertyTypes`

- **Type untrusted inputs and `catch` bindings as `unknown`, never `any`:** `any` disables
  type checking transitively across every expression it touches. Enable
  `useUnknownInCatchVariables` (part of `strict: true`).
- **Design for `noUncheckedIndexedAccess: true`:** Array indexing (`items[0]`) and
  record lookups (`map[key]`) return `T | undefined`. Check before use instead of
  suppressing with non-null `!`:

```ts
const first = items.at(0);
if (first === undefined) {
  return null;
}
```

- **Respect `exactOptionalPropertyTypes: true`:** Distinguish omitted keys (`{ a?: string }`)
  from keys explicitly carrying `undefined` (`{ a?: string | undefined }`). Do not pass
  `{ timeoutMs: maybeTimeout }` when `maybeTimeout` can be `undefined` unless the target
  type permits `undefined` explicitly; conditionally include the key instead.

## `isolatedDeclarations` Discipline

When authoring publishable libraries or large monorepos (especially with `tsdown` +
`oxc-transform`), enable `isolatedDeclarations: true`:

- Add explicit parameter and return types on every exported function and method.
- Add explicit types on exported constants whose type is not a trivial literal.
- Keep internal unexported helpers inferred so local code stays concise.

## Generics, Variance, And `NoInfer<T>`

- **Only add a type parameter when it links at least two positions** (e.g., input to
  return type, or two parameters). A generic `<T>` that appears once in a parameter and
  nowhere else adds noise — use `unknown` or a concrete constraint instead.
- **Use `NoInfer<T>` (TS 5.4+)** to stop a fallback or default parameter from widening
  the primary type parameter:

```ts
export function pickOption<T extends string>(
  allowed: readonly T[],
  fallback: NoInfer<T>,
): T {
  return allowed[0] ?? fallback;
}
```

- **Mark explicit variance (`in` / `out`)** on heavily used generic interfaces (such as
  `Repository<out T>` or `Handler<in TEvent>`) to speed up type checking and catch
  accidental bivariance on method syntax. Prefer function-property syntax
  (`handle: (event: T) => void`) over method syntax (`handle(event: T): void`) when
  strict contravariance matters.

## Narrowing: Type Predicates, `asserts`, And `override`

- **Keep user-defined type predicates (`x is Foo`) tiny and honest:** TypeScript does not
  verify the body of an `x is Foo` guard against `Foo` (though TS 5.5+ infers simple
  predicates automatically in `.filter()`). Prefer Zod `safeParse()` for multi-field
  objects and reserve manual `x is Foo` guards for trivial runtime checks.
- **Use `asserts condition` for invariant guards** that throw on violation:

```ts
export function assertDefined<T>(
  value: T | null | undefined,
  label: string,
): asserts value is T {
  if (value === null || value === undefined) {
    throw new Error(`Expected ${label} to be defined`);
  }
}
```

- **Enable `noImplicitOverride: true`:** Require the `override` keyword on subclass
  methods so renaming or removing a base method becomes a compile error rather than a
  silent orphan method.
- **Cap type-level complexity:** If a type error produces a 40-line unreadable expansion
  or requires recursive conditional types over arbitrary strings, simplify the runtime API
  and model the contract with explicit interfaces or discriminated unions.
