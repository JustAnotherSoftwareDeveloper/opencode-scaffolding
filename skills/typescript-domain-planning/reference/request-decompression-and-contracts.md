# Request Decompression And Contracts

Use this guide when a TypeScript request compresses multiple architectural choices into a
short phrase, or when deciding what `planningContext.sharedContracts`, per-task
`contracts`, and `verification` must lock down.

## Decompressing Ambiguous TypeScript Requests

Before slicing, clarify or record explicit assumptions (in `planningContext.assumptions`)
whenever a request uses broad shorthand:

- **"Make it production ready":** Unpack which layers are actually in scope — (a) error/
  timeout/Zod boundary hardening (`typescript-style-guide` + `typescript-architecture-guide`),
  (b) Pino structured logging, OpenTelemetry trace correlation, and `/healthz`/`/readyz`
  probes (`typescript-architecture-guide`), (c) multi-stage Bun or Node `Dockerfile` and
  graceful `SIGTERM` shutdown (`typescript-architecture-guide`), (d) CI strict `tsc`/Biome/
  audit/SBOM gates (`typescript-tooling-guide`), or (e) Testcontainers/MSW integration
  suite (`typescript-testing-guide`). Split distinct seams into ordered slices.
- **"Enable strict TypeScript and make it pass":** Separate (1) tightening `tsconfig.json`
  (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`,
  `verbatimModuleSyntax`, `erasableSyntaxOnly`) and verifying program membership via
  `tsc --showConfig` / `--listFilesOnly` (`typescript-tooling-guide`) from (2) fixing
  source and test modules (`typescript-style-guide`). On brownfield repos, ratchet per
  workspace or project reference rather than boiling the ocean in one diff.
- **"Migrate to Bun" (or "migrate to pnpm / ESM"):** Separate (1) runtime vs. package
  manager scope (using `bun install` + `bun.lock` does not automatically migrate a Node
  runtime or `node:test`/Vitest suite) (`typescript-tooling-guide`) from (2) runtime
  adapter, Dockerfile (`oven/bun:1-slim`), and OTel/logging changes
  (`typescript-architecture-guide`).
- **"Containerize the app":** Confirm target runtime (`oven/bun:1-slim` / `1-distroless` /
  `bun build --compile` vs. `node:22-slim`/`24-slim` + `dumb-init`), whether Drizzle/DB
  migrations run as an isolated pre-deploy job (never inside web server startup), and
  non-root execution (`USER bun` or `USER node`).
- **"Fix flaky tests" or "improve coverage":** Separate diagnosing isolation and
  denominator leaks (`mock.module()` global cache leaks in `bun test`, Vitest `forks` vs.
  `threads`, Testcontainers shared-DB collisions, coverage remapping traps)
  (`typescript-testing-guide`) from fixing exposed production bugs (`typescript-style-guide`).
- **"Package and publish to npm":** Separate local `exports`/build/`publint`/`attw`/
  clean-tarball verification (`typescript-tooling-guide`) from external registry
  publication (require explicit user authorization before publishing; prefer npm OIDC
  Trusted Publishing over static tokens).

## Six Distinct Artifact And Evidence Layers

Keep these layers distinct when specifying `verification` commands in task packets — a
green check at an earlier layer never proves a later layer:

1. **Manifest Declaration (`package.json`, `tsconfig.json`, `bunfig.toml`):** Declares
   `"type": "module"`, `engines`, dependencies, `exports`, and compiler/runner flags. A
   manifest entry does not prove what runtime executed or which files were checked.
2. **Resolution And Lockfile (`bun.lock`, `pnpm-lock.yaml`, `package-lock.json`):**
   Reproducible resolved graph and integrity hashes. Verify drift non-mutatively via
   `--frozen-lockfile` / `npm ci`, and never assume `bun.lock` proves the runtime is Bun.
3. **Installed Dependency Tree (`node_modules`):** What the local environment or container
   actually installed (respecting `trustedDependencies` / `onlyBuiltDependencies`).
4. **Static Checks And Compilation (`tsc --noEmit`, Biome / ESLint, `bun build` / `tsdown`):**
   Covers only the files included in `tsconfig.json` / linter globs. Static types vanish at
   runtime, and `tsc --noEmit` can pass while `moduleResolution: "bundler"` emits specifiers
   Node ESM rejects.
5. **Test And Coverage Runs (`bun test`, Vitest, `node --test`):** Proves only collected
   tests and measured coverage denominators; workspace symlinks and source-tree imports
   hide broken `exports`, missing `.d.mts`/`.d.cts`, and omitted `files`.
6. **Packed Tarball And Clean Consumer Install (`.tgz` + `publint` + `attw`):** Proves
   real archive membership, condition key order, declaration pairing, and consumer
   importability only when packed and installed into a fresh directory outside the repo.

## What TypeScript Contracts Must Pin

Populate `planningContext.sharedContracts` and per-task `contracts` with concrete facts:

- **Runtime & Toolchain:** Active runtime (Bun 1.2/1.3+ or Node.js 22/24 LTS), package
  manager (`bun`, `pnpm`, `npm`, `yarn`), module mode (ESM `"type": "module"`), test runner
  (`bun test`, Vitest, `node:test`), linter (Biome v2 or ESLint Flat Config), and bundler
  (`tsdown`, `bun build`, or `tsc`).
- **Module & Capability Boundaries:** Layout (`src/lib/<capability>/` + `src/lib/shared/`
  + thin `src/cli/`, `src/api/`, `src/workers/`), explicit `index.ts` named re-exports,
  and dependency direction (adapters import `src/lib/`; `src/lib/` never imports adapters).
- **Public Types & Runtime Schemas:** Exported function/interface signatures, `as const`
  discriminated unions, Zod v4 boundary schemas (`z.strictObject`), domain `Error`
  subclasses, CLI flags/exit codes/JSON schema, or HTTP endpoints/RFC 9457 status codes.
- **Database, Async, & Packaging Invariants:** Drizzle migration rules (`generate` +
  committed SQL, `lock_timeout` / `CONCURRENTLY` for Postgres), `AbortSignal` timeouts,
  graceful shutdown order (HTTP drain → DB pool close), and `exports` condition order.
- **Runnable Verification Commands:** Exact repo-root commands (`bun run typecheck`,
  `bun run lint`, `bun test --coverage`, `bun install --frozen-lockfile`, `publint`,
  `attw --pack .`) with explicit pass criteria.
