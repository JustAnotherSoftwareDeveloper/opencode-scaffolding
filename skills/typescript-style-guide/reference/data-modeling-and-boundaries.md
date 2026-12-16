# Data Modeling And Boundaries

Model domain invariants with narrow, erasable TypeScript types and validate every
untrusted payload explicitly at the system boundary before it enters `src/lib/`.

## `as const` Objects Over `enum` And `const enum`

Under `erasableSyntaxOnly: true` (required for Node 22/24 native type-stripping and clean
ECMAScript alignment), TypeScript `enum` declarations fail because they emit runtime IIFE
code. `const enum` additionally breaks under Bun and isolated transpilers.

Prefer `as const` objects paired with a derived union type — zero runtime emit quirks,
full autocomplete, iterable values, and direct Zod integration:

```ts
export const OrderStatus = {
  Pending: "pending",
  Paid: "paid",
  Cancelled: "cancelled",
} as const;

export type OrderStatus = (typeof OrderStatus)[keyof typeof OrderStatus];
```

## Discriminated Unions And Exhaustiveness

Model mutually exclusive states as discriminated unions with a shared literal tag instead
of optional-property bags where impossible combinations compile:

```ts
export type PaymentResult =
  | { readonly kind: "settled"; readonly transactionId: string; readonly settledAt: string }
  | { readonly kind: "declined"; readonly reason: "insufficient_funds" | "expired_card" }
  | { readonly kind: "retryable_error"; readonly retryAfterMs: number };

function assertNever(value: never): never {
  throw new Error(`Unhandled discriminant: ${JSON.stringify(value)}`);
}

export function describePayment(result: PaymentResult): string {
  switch (result.kind) {
    case "settled":
      return `Settled ${result.transactionId}`;
    case "declined":
      return `Declined (${result.reason})`;
    case "retryable_error":
      return `Retry in ${result.retryAfterMs}ms`;
    default:
      return assertNever(result);
  }
}
```

## Immutability, Branded Types, And Erasure Awareness

- **Mark domain DTOs `readonly` (including `readonly T[]`):** Prevents accidental
  in-place mutation across service layers.
- **Remember `readonly` is erased at runtime:** `readonly` and `as const` do not stop
  runtime code (or third-party libraries) from mutating an object passed by reference. Use
  `Object.freeze()` only when runtime immutability across untrusted boundaries is required.
- **Use branded primitives for mixable IDs:** Prevent swapping `UserId` and `TenantId` at
  zero runtime cost:

```ts
declare const brand: unique symbol;
export type Brand<T, Name extends string> = T & { readonly [brand]: Name };

export type TenantId = Brand<string, "TenantId">;
export type UserId = Brand<string, "UserId">;
```

## The Boundary Pattern With Zod v4

Static types disappear at runtime. Parse untrusted HTTP bodies, CLI flags, env vars, queue
payloads, webhooks, and `JSON.parse()` outputs once at the boundary into typed domain
objects using **Zod v4** (or any Standard Schema v1 validator like Valibot):

- **Use `z.strictObject()` / `z.looseObject()` (Zod v4):** Chained `.strict()` and
  `.passthrough()` were replaced by top-level constructors for tree-shaking and speed.
- **Use the unified `error` parameter (Zod v4):** `invalid_type_error` and
  `required_error` were removed, and `message` is deprecated.
- **Use standalone formatting helpers and `.issues` (Zod v4):** Legacy `err.errors` was
  removed; use `err.issues`, `z.flattenError(err)`, `z.treeifyError(err)`, or
  `z.prettifyError(err)`.

```ts
import { z } from "zod";

export const CreateOrderInputSchema = z.strictObject({
  customerId: z.uuid({ error: "customerId must be a valid UUID" }),
  amountCents: z.int().positive({ error: "amountCents must be a positive integer" }),
  currency: z.enum(["USD", "EUR", "GBP"]),
});

export type CreateOrderInput = z.infer<typeof CreateOrderInputSchema>;

export function parseCreateOrderInput(raw: unknown): CreateOrderInput {
  const parsed = CreateOrderInputSchema.safeParse(raw);
  if (!parsed.success) {
    throw new InputValidationError(z.flattenError(parsed.error));
  }
  return parsed.data;
}
```

## Money, Time, And Dynamic Dictionaries

- **Never use IEEE-754 `number` for currency amounts:** Store minor units as integer
  `number` (within `Number.isSafeInteger`, validated via `z.int()`) or `bigint`, paired
  with an explicit ISO 4217 currency code. Use a decimal library (`decimal.js`) when
  fractional unit arithmetic or exchange-rate rounding is required.
- **Keep timestamps in UTC:** Exchange ISO-8601 UTC strings (`2026-12-16T15:30:00.000Z`)
  or epoch milliseconds at boundaries; never parse locale-formatted date strings with
  `new Date(str)`. Where `Temporal` is available on modern runtimes, prefer `Temporal.Instant`
  / `Temporal.PlainDate` over mutable `Date`.
- **Use `Map` and `Set` for dynamic keys:** Avoid plain `{}` dictionaries for untrusted
  or arbitrary string keys (eliminates `__proto__`/`constructor`/`toString` prototype
  collisions and improves delete/iteration performance). If an object dictionary is
  unavoidable, initialize it with `Object.create(null)`.
