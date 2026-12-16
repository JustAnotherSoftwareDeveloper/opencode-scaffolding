---
name: typescript-style-guide
description: "Use as passive guidance for enterprise TypeScript source-code craft in Bun and Node.js projects: module facades, as const unions, Zod v4 boundaries, strict typing, class/value traps, errors and resource safety, async/Pino idioms, code-level testing craft, and anti-LLM-slop patterns."
selection:
  role: reference
  tags:
    actions: [write TypeScript code, review TypeScript code, refactor TypeScript code]
    inputs: [TypeScript source file, TypeScript unit test, code review target]
    outputs: [enterprise TypeScript source style guidance]
    topics: [TypeScript style, discriminated unions, Zod v4, strict typing, errors, testing best practices, anti-slop]
    environments: [TypeScript, Bun, Node.js, scripts/node]
    constraints: [passive reference, TypeScript-only scope, preserve existing repo conventions]
  use_when:
    - "writing, refactoring, or reviewing TypeScript source files or unit tests at the code level"
  not_for:
    - "configuring Bun, pnpm, tsconfig, Biome, ESLint, or builds (use typescript-tooling-guide)"
    - "high-level service, CLI, database, or Docker architecture (use typescript-architecture-guide)"
    - "high-level test pyramid, Testcontainers, MSW, or coverage setup (use typescript-testing-guide)"
    - "standalone JavaScript authoring, allowJs/checkJs checking, or JSDoc-typed .js files"
  supports: [enterprise-typescript-writer, skill-script-node-writer]
class: documentation
---

# Enterprise TypeScript Style Guide

Passive code-level reference for writing maintainable, strictly typed, erasable-syntax-safe
TypeScript source code and unit tests across Bun and Node.js 22/24 LTS.

## Conflict Precedence

When conventions disagree inside a target repository, resolve in this order:

- **Public API and exported type contracts:** Never break an existing import path,
  exported symbol, serialized field, or error contract for cosmetic style.
- **Repository toolchain configuration:** Follow the project's configured `tsconfig.json`,
  Biome, or ESLint rules before imposing external defaults.
- **Existing local conventions:** Match surrounding module conventions in brownfield repos
  unless refactoring is explicitly in scope.
- **Enterprise defaults below:** Apply these standards to all new code and greenfield
  capabilities.

## Reference Files

- [Module Structure And Exports](reference/module-structure-and-exports.md) — Capability
  package facades (`index.ts` explicit named re-exports, no `export *`), small-file
  cohesion (~50–250 lines), `node:` built-in prefixes, `.ts` vs. `.js` specifier rules,
  `import type` (`verbatimModuleSyntax`), import attributes, and cycle hygiene.
- [Data Modeling And Boundaries](reference/data-modeling-and-boundaries.md) — `as const`
  union objects over `enum`/`const enum` (`erasableSyntaxOnly`), discriminated unions +
  exhaustive `never` checks, `readonly` erasure warnings, branded types, Zod v4 edge
  validation (`z.strictObject`, `safeParse`, unified `error`, `z.flattenError`), integer
  cents/`bigint` money, UTC dates, and `Map`/`Set`/null-prototype objects.
- [Typing And Generics](reference/typing-and-generics.md) — `satisfies` vs. annotation vs.
  assertion, `unknown` over `any`, `noUncheckedIndexedAccess` and
  `exactOptionalPropertyTypes`, `isolatedDeclarations`, variance (`in`/`out`), type
  predicates and `asserts`, `NoInfer<T>`, `override`, and type-complexity discipline.
- [Functions, Classes, And APIs](reference/functions-classes-and-apis.md) — Options-object
  signatures, composition over inheritance, detached `this` (`unbound-method`),
  `useDefineForClassFields`/`declare` overwrite traps, `#private` vs. `private`, `??` vs.
  `||` and destructuring `null` traps, shallow spread vs. `structuredClone`, `for...of`
  vs. `for...in`, and callback-arity traps (`map(parseInt)`).
- [Errors And Resource Safety](reference/errors-and-resource-safety.md) — Domain `Error`
  subclasses with `{ cause }`, typed Result unions vs. exceptions, `catch (err: unknown)`
  narrowing, `using`/`await using`, `AbortSignal` (`timeout`/`any`) as request-not-rollback,
  atomic writes, `writeFile` partial-write awareness, and `stream/promises` `pipeline`.
- [Async And Logging Idioms](reference/async-and-logging-idioms.md) — Code-level async
  hygiene (`Promise.allSettled` vs. `Promise.all`, `Promise.race` loser leaks, floating/
  misused promises, `Writable.write()` `'drain'` backpressure), structured Pino object-first
  logging, and contract-first TSDoc comments on exported declarations.
- [Testing Best Practices](reference/testing-best-practices.md) — Code-level test craft
  across `bun:test`, Vitest, and `node:test`: AAA structure, behavior/oracle assertions,
  narrow error/rejection checks, verified fakes over mocks, `spyOn` restore hygiene,
  avoiding `mock.module()` leaks, table-driven tests, and `@ts-expect-error`/`expectTypeOf`.
- [Anti-LLM-Slop Patterns](reference/anti-llm-slop-patterns.md) — Contrastive good-vs-bad
  catalog of recurring LLM TypeScript failure modes to reject in authoring and review.
