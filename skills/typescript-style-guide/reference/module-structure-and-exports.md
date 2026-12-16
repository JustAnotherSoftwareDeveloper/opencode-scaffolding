# Module Structure And Exports

Organize TypeScript modules so public boundaries are explicit, static analysis stays fast,
and emitted or natively executed ESM resolves deterministically under both Bun and Node.js.

## Capability Facades And Explicit Named Re-Exports

Group domain code by business capability under `src/lib/<capability>/` and expose one
explicit facade in `index.ts`. Sibling capabilities and adapters (`src/cli/`, `src/api/`,
`src/workers/`) import only from the capability facade — never from internal submodules.

```ts
// src/lib/billing/index.ts
export { calculateInvoiceTotal, createInvoice } from "./invoice.ts";
export { InvoiceNotFoundError, InvalidCurrencyError } from "./errors.ts";
export type { CurrencyCode, Invoice, InvoiceDraft } from "./types.ts";
```

- **Avoid wildcard `export * from "./..."`:** Wildcard re-exports obscure the public
  surface, break tree-shaking and Biome/ESLint visibility, trigger silent name collisions,
  and create subtle circular initialization graphs.
- **Avoid default exports in internal modules and libraries:** Prefer named exports so
  refactoring, grep, IDE auto-imports, and `index.ts` re-exports stay consistent. Use
  `export default` only where a framework convention requires it (e.g., `vitest.config.ts`,
  `tsdown.config.ts`, or a Hono Bun entry file).

## Small-File Cohesion

Keep each module focused on one clear responsibility:

- **Capability submodules (`src/lib/<capability>/*.ts`):** Target **~50–250 lines** per
  file (`types.ts`, `schemas.ts`, `service.ts`, `repository.ts`, `errors.ts`). Treat
  **~300 lines** as a soft split trigger before a file turns into a monolith.
- **Thin adapters (`src/cli/*.ts`, `src/api/routes/*.ts`):** Target **≤ 80–120 lines** —
  parse/validate input, call `src/lib/<capability>/index.ts`, format output, map errors.
- **Single-file start:** A genuinely small single-concern capability (< ~150 lines) may
  begin as `src/lib/<capability>.ts`; promote it to `src/lib/<capability>/index.ts` +
  submodules as soon as a second concern appears.

## Built-In Prefixes, Extensions, And `verbatimModuleSyntax`

- **Always use the `node:` prefix for Node built-ins:** Write `import { readFile } from
  "node:fs/promises"` and `import { join } from "node:path"`. Bare specifiers like `"fs"`
  or `"test"` are ambiguous (and `node:test` / `node:sqlite` require `node:`).
- **Match relative import extensions to your `moduleResolution` mode:**
  - **Bun-native or bundler projects (`moduleResolution: "bundler"` +
    `allowImportingTsExtensions: true` + `noEmit: true`):** Include explicit `.ts`
    extensions (`import { parseOrder } from "./parse.ts"`).
  - **Node.js `tsc`-compiled ESM (`module: "NodeNext"`, `moduleResolution: "NodeNext"`):**
    Write the emitted `.js` extension (`import { parseOrder } from "./parse.js"`).
  - **Node 22/24 native type-stripping (`allowImportingTsExtensions: true` +
    `rewriteRelativeImportExtensions: true` or `noEmit: true`):** Include explicit `.ts`
    extensions because Node's native loader never guesses extensions or resolves
    `tsconfig.json` `paths`.
- **Enforce `import type` with `verbatimModuleSyntax: true`:** Separate type-only imports
  and exports explicitly so single-file transpilers (Bun, `oxc`, `esbuild`, Node type
  stripping) never leave dangling runtime imports or accidentally strip side effects:

```ts
import { type Invoice, createInvoice } from "./invoice.ts";
import type { Clock } from "../shared/clock.ts";
```

- **Use standard Import Attributes for JSON:** Replace deprecated `assert { type: "json" }`
  with ES2025 `with`:

```ts
import pkg from "../package.json" with { type: "json" };
```

## Side-Effect-Free Modules And Cycle Hygiene

- **Zero import-time side effects in `src/lib/`:** Importing a library module must never
  read `process.env`, open database/Redis pools, register signal handlers, call
  `dotenv/config`, or mutate globals. Wire all I/O and config inside an explicit
  composition root (`bootstrap.ts`).
- **Keep dependency direction acyclic:** `src/cli/` / `src/api/` / `src/workers/` →
  `src/lib/<capability>/` → `src/lib/shared/`. If two capabilities need shared types or
  primitives, extract a narrow interface or value module rather than importing across
  barrels in a cycle (cyclic ESM modules produce `ReferenceError` on Temporal Dead Zone
  bindings at import time).
- **Caller-visible naming stability:** Exported symbol names, serialized JSON keys, and
  subpath entry points are public contracts. Rename internal helpers freely, but never
  rename caller-visible exports without an authorized breaking-change plan or a
  `@deprecated` alias.
