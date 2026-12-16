# Anti-LLM-Slop Patterns

Contrastive catalog of recurring LLM-generated TypeScript anti-patterns. Reject these
during authoring and code review.

## 1. Type-Safety Theater (`as any`, `as unknown as T`, Non-Null `!`)

- **Reject:** Silencing compiler errors with `const user = JSON.parse(raw) as User;` or
  `const first = items[0]!;` or `value as unknown as Target`.
- **Replace with:** Boundary Zod v4 `safeParse()` for untrusted data, and explicit
  narrowing (`const first = items.at(0); if (first === undefined) ...`) for
  `noUncheckedIndexedAccess`.

## 2. Non-Erasable `enum` And `const enum`

- **Reject:** `enum Status { Active = "ACTIVE" }` or `const enum Mode { Fast, Slow }`
  (fails `erasableSyntaxOnly`, breaks Node native type-stripping, and `const enum` breaks
  Bun/isolated transpilers).
- **Replace with:** `export const Status = { Active: "active" } as const; export type Status = (typeof Status)[keyof typeof Status];`.

## 3. Silent Swallowing Or String-Only `catch` Blocks

- **Reject:** `try { await sync(); } catch (e) { console.log(e); return null; }` or
  `catch (e: any) { throw new Error(e.message); }` (drops `{ cause }`, leaks `any`,
  silently turns failures into `null`).
- **Replace with:** Narrow `catch (err: unknown)`, preserve `{ cause: err }`, handle only
  known recoverable errors, and rethrow or translate into a typed domain error.

## 4. `||` Clobbering Valid Falsy Values

- **Reject:** `const port = Number(env.PORT) || 3000;` or `const retries = opts.retries || 3;`
  (turns intentional `0` into `3000` or `3`, and `""` into a fallback).
- **Replace with:** Nullish coalescing `??` after explicit boundary validation.

## 5. `process.exit()` Or `console.log()` Inside `src/lib/`

- **Reject:** Calling `process.exit(1)` or `console.log(...)` inside reusable domain
  modules (kills unit-test workers, truncates buffered `stdout`, corrupts JSON CLIs).
- **Replace with:** Throw typed domain `Error` subclasses from `src/lib/`; inject a
  `Logger` interface; translate errors to `process.exitCode` only in thin `src/cli/`
  adapters.

## 6. Blind Side-Effect Imports And Module-Scope Singletons

- **Reject:** `import "dotenv/config";` at the top of library files, or
  `export const pool = new Pool({ connectionString: process.env.DATABASE_URL });`
  evaluated on import (makes unit testing impossible, breaks env precedence, leaks pools).
- **Replace with:** Build config, pools, and clients inside one explicit `bootstrap.ts`
  composition root and inject them via constructor/factory arguments.

## 7. Wildcard Barrel Re-Exports (`export *`) And God Files

- **Reject:** `export * from "./a"; export * from "./b";` across nested barrels, or
  800-line `utils.ts` / `service.ts` dumping grounds.
- **Replace with:** Explicit named re-exports (`export { fn } from "./mod.ts"; export type { T } from "./types.ts";`) in `src/lib/<capability>/index.ts` over focused ~50–250 line submodules.

## 8. Unbounded Concurrency And Leaking `Promise.race` Timeouts

- **Reject:** `await Promise.all(tenThousandIds.map(fetchUser))` or
  `Promise.race([fetch(url), timeoutPromise])` without cancellation.
- **Replace with:** Bounded concurrency (`p-limit` / worker pool) and
  `AbortSignal.timeout(ms)` / `AbortSignal.any([...])`.

## 9. Over-Mocked Tests Testing Mocks Instead Of Behavior

- **Reject:** Calling `mock.module()` on 6 internal modules and asserting
  `expect(mockRepo.save).toHaveBeenCalledTimes(1)` without verifying real state, output,
  or error behavior.
- **Replace with:** Verified in-memory fakes injected via interfaces for unit tests, and
  real Testcontainers / MSW v2 / `app.request()` seams for integration tests.

## 10. Floating-Point Money And Prototype-Unsafe Object Maps

- **Reject:** `price * 1.0825` using IEEE-754 `number`, or `const cache: Record<string, User> = {}; cache[userInputKey] = user;` (vulnerable to `__proto__`/`constructor` collisions).
- **Replace with:** Integer minor units (`amountCents` / `bigint`) or `decimal.js` for
  currency, and `new Map<string, User>()` for dynamic keys.
