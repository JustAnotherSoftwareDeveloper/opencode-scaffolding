# Property, Contract, And Mutation Testing

Go beyond hand-picked examples on critical domain logic, wire protocols, and security
parsers using property-based, contract, and incremental mutation testing.

## Property-Based Testing With `fast-check`

Use **`fast-check`** (works identically in `bun:test`, Vitest via `@fast-check/vitest`,
and `node:test`) to test universal domain invariants across hundreds of generated inputs
with automatic **shrinking** down to the minimal failing counterexample:

- **High-ROI invariants to test:**
  - **Round-trip:** `parse(format(x))` equals `x` (serializers, cursor tokens, config files).
  - **Idempotency:** `normalize(normalize(x))` equals `normalize(x)`, or repeating an
    idempotent command produces identical state.
  - **Conservation / monotonicity:** Invoice line-item sums equal total minus tax;
    discounted price never exceeds original price or drops below zero.
  - **Oracle comparison:** Optimized algorithm matches a trivial reference implementation.

```ts
import { describe, expect, test } from "bun:test";
import * as fc from "fast-check";
import { decodeCursor, encodeCursor } from "../../src/lib/pagination/index.ts";

describe("cursor pagination properties", () => {
  test("encodeCursor -> decodeCursor round-trips for any valid cursor", () => {
    fc.assert(
      fc.property(
        fc.record({
          id: fc.uuid(),
          createdAtMs: fc.integer({ min: 0, max: 4_102_444_800_000 }),
        }),
        (cursor) => {
          expect(decodeCursor(encodeCursor(cursor))).toEqual(cursor);
        },
      ),
      { numRuns: 200 },
    );
  });
});
```

- **Reproduce CI failures deterministically:** When `fast-check` fails, copy the printed
  `seed` and `path` into `{ seed, path }` locally to replay the exact minimal shrunken
  case, then add a permanent regression example test alongside the property.
- **Keep properties pure and fast:** Avoid network/disk I/O inside `fc.property` bodies
  so 100–200 runs finish in milliseconds.

## Contract Testing (Ports, Schemas, And Service Boundaries)

- **Shared Port Contract Suites (Verified Fakes):** Write one parameterized contract test
  factory (`runInvoiceRepoContract(createRepo)`) and execute it against **both** the fast
  in-memory fake used in unit tests and the real Drizzle/Testcontainers repository. Any
  semantic drift between fake and Postgres fails CI immediately.
- **Schema / OpenAPI Wire Contracts:** Validate serialized HTTP responses and emitted
  event payloads in integration tests against the published Zod v4 / Standard Schema /
  OpenAPI contract so accidental breaking field renames or nullable widenings fail fast.
- **Consumer-Driven Contracts (PactJS):** For multi-team microservices deployed
  independently, publish consumer Pact files and verify provider adherence in CI without
  spinning up brittle full-staging E2E environments.

## Incremental Mutation Testing With StrykerJS

Coverage measures whether a line executed, not whether assertions would catch a bug. Run
**StrykerJS** on high-risk domain capabilities (billing, auth, parsers, state machines)
on a scheduled CI job or PR incremental pass:

```json
{
  "$schema": "./node_modules/@stryker-mutator/core/schema/stryker-schema.json",
  "testRunner": "vitest",
  "incremental": true,
  "incrementalFile": "reports/stryker-incremental.json",
  "tsconfigFile": "tsconfig.json",
  "checkers": ["typescript"],
  "typescriptChecker": {
    "prioritizePerformanceOverAccuracy": true
  },
  "vitest": {
    "configFile": "vitest.config.ts",
    "related": true
  },
  "mutate": [
    "src/lib/**/*.ts",
    "!src/lib/**/index.ts",
    "!src/lib/**/types.ts"
  ],
  "coverageAnalysis": "perTest",
  "ignoreStatic": true
}
```

- **Key speed levers:** `incremental: true` skips unchanged modules, `vitest.related: true`
  and `coverageAnalysis: "perTest"` run only tests covering the mutated line, and
  `prioritizePerformanceOverAccuracy: true` avoids re-typechecking unrelated files.
- **Scope `mutate` tightly:** Exclude barrel facades, pure type files, generated schemas,
  and test files so mutation scores reflect real domain assertion strength.
