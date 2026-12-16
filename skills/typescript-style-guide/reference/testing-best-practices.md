# Testing Best Practices

Code-level craft for writing deterministic, fast, readable TypeScript unit tests across
`bun:test`, Vitest, and `node:test`. For high-level suite architecture (Testcontainers,
MSW v2, parallel pools, coverage engines, mutation/property testing), consult
`typescript-testing-guide`.

## Structure: Arrange, Act, Assert (AAA)

Keep every test focused on one observable behavior with explicit Arrange / Act / Assert
phases and zero hidden shared mutable state between tests:

```ts
import { describe, expect, test } from "bun:test"; // or "vitest"
import { calculateInvoiceTotal, InvalidCurrencyError } from "../src/lib/billing/index.ts";

describe("calculateInvoiceTotal", () => {
  test("sums integer line-item cents and applies tax rounding half-to-even", () => {
    const items = [
      { sku: "A1", unitCents: 1005, quantity: 2 },
      { sku: "B2", unitCents: 499, quantity: 1 },
    ];

    const total = calculateInvoiceTotal({ currency: "USD", taxBps: 825, items });

    expect(total).toEqual({
      currency: "USD",
      subtotalCents: 2509,
      taxCents: 207,
      totalCents: 2716,
    });
  });
});
```

## Oracle Assertions And Narrow Error Checks

- **Assert concrete expected values, not tautologies or weak existence checks:** Avoid
  `expect(result).toBeTruthy()`, `expect(result).toBeDefined()`, or re-implementing the
  production formula inside the test. Assert exact outputs, exit codes, status codes, or
  invariant properties.
- **Assert specific error classes and codes/messages on failure paths:** Bare
  `expect(fn).toThrow()` passes even when a `TypeError` crashes the function for the wrong
  reason:

```ts
expect(() => calculateInvoiceTotal({ currency: "ZZZ", taxBps: 0, items: [] }))
  .toThrow(InvalidCurrencyError);

await expect(service.getInvoice("missing-id")).rejects.toThrow(
  new InvoiceNotFoundError("missing-id"),
);
```

- **Always `await` rejected promise assertions:** A missing `await` before
  `expect(promise).rejects.toThrow(...)` silently passes even when the promise resolves!

## Verified Fakes And Dependency Injection Over Module Mocking

- **Prefer injected in-memory fakes over `mock.module()` / `vi.mock()`:** Inject port
  interfaces (`OrderRepository`, `Clock`, `CliIo`) directly into services and exported CLI
  `run*()` functions. Run the same contract test suite against both the in-memory fake and
  the real adapter so fakes cannot drift.
- **Avoid `mock.module()` inside test files in `bun:test`:** Bun's `mock.module()` mutates
  the process-global module cache and leaks into subsequent test files. Use DI or
  `spyOn()` with mandatory cleanup:

```ts
import { afterEach, mock, spyOn } from "bun:test";

afterEach(() => {
  mock.restore(); // or vi.restoreAllMocks() in Vitest
});
```

- **Never mock what you do not own:** Do not mock internal Drizzle query-builder methods,
  `pg.Pool` internals, or third-party HTTP library internals — test against a real local
  seam (Testcontainers Postgres, MSW v2 HTTP handler, or `withTempDir` filesystem).

## Table-Driven Tests And Clean Parametrization

Use `test.each` / `describe.each` for boundary matrices with explicit case names so every
failing row reports its exact input:

```ts
const boundaryCases = [
  { name: "zero discount", priceCents: 1000, discountBps: 0, expected: 1000 },
  { name: "full discount", priceCents: 1000, discountBps: 10_000, expected: 0 },
  { name: "fractional cent truncates", priceCents: 99, discountBps: 500, expected: 95 },
] as const;

test.each(boundaryCases)("$name", ({ priceCents, discountBps, expected }) => {
  expect(applyDiscount(priceCents, discountBps)).toBe(expected);
});
```

## Type-Level Assertions

For public libraries and complex generics, verify both positive inference and compile-time
rejection of invalid calls using `@ts-expect-error` (which fails `tsc --noEmit` if the
line stops erroring!) or Vitest's `expectTypeOf` in `*.test-d.ts` files:

```ts
// @ts-expect-error Branded TenantId must not be assignable to UserId
const invalid: UserId = tenantId;
```

## Discipline Against Test Rot

- Never commit `.skip`, `.only`, or `.todo` tests.
- Never write assertion-free smoke calls just to inflate coverage metrics.
- Never rely on real wall-clock `setTimeout` sleeps for coordination; inject a fake clock,
  use runner fake timers, or synchronize on explicit events/promises.
