---
name: typescript-tooling-guide
description: "Use as passive guidance for enterprise TypeScript tooling and delivery on Bun and Node.js: Bun and pnpm 10+ workspaces/catalogs, library selection and supply-chain security, strict tsconfig, Biome v2 and ESLint Flat Config, tsdown/bun build packaging, publint/attw, CI, and npm OIDC Trusted Publishing."
selection:
  role: reference
  tags:
    actions: [configure TypeScript tooling, manage npm dependencies, build npm package, configure TypeScript CI]
    inputs: [package.json, tsconfig.json, bunfig.toml, dependency request, packaging request]
    outputs: [enterprise TypeScript tooling and packaging guidance]
    topics: [Bun, pnpm, tsconfig, Biome, ESLint, tsdown, exports, publint, attw, CI, OIDC Trusted Publishing]
    environments: [TypeScript application, Bun project, Node.js project, npm library, scripts/node]
    constraints: [passive reference, TypeScript-only scope, preserve existing repo package manager unless migrating]
  use_when:
    - "configuring Bun, pnpm, tsconfig, Biome, ESLint, CI, dependencies, or TypeScript package builds and publishing"
  not_for:
    - "code-level TypeScript idioms, typing style, or unit-test craft (use typescript-style-guide)"
    - "high-level service, CLI, database, or Docker architecture (use typescript-architecture-guide)"
    - "high-level test pyramid, Testcontainers, MSW, or coverage setup (use typescript-testing-guide)"
  supports: [enterprise-typescript-writer, skill-script-node-writer]
class: documentation
---

# Enterprise TypeScript Tooling Guide

Passive reference for modern TypeScript project tooling, dependency governance, static
analysis, builds, CI pipelines, and secure npm distribution — **Bun-first** for greenfield
projects with first-class **Node.js 22/24 LTS / `pnpm` 10+** support.

Preserve an existing repository's package manager (`bun`, `pnpm`, `npm`, `yarn`), linter,
and build pipeline unless migration is explicitly authorized. For greenfield projects,
default to **Bun 1.2/1.3+** (`bun.lock`, `bunfig.toml`) + strict `tsconfig.json` +
**Biome v2** + `tsdown` (for publishable npm libraries) or `bun build` (for apps/CLIs).

## Reference Files

- [Package Managers And Workspaces](reference/package-managers-and-workspaces.md) —
  Bun-first lifecycle (`bun.lock` text lockfile, `--frozen-lockfile`, `bunfig.toml`
  `minimumReleaseAge`, `trustedDependencies` override semantics, `workspaces` + `catalog:`),
  `pnpm` 10+ (`onlyBuiltDependencies` lifecycle-script blocking, `pnpm deploy`,
  `pnpm-workspace.yaml` catalogs), npm/Yarn equivalents, Corepack removal in Node 25+,
  and competing-lockfile triage.
- [Library Selection And Dependencies](reference/library-selection-and-dependencies.md) —
  Bun built-in + `node:*` stdlib-first rubric, app vs. library dependency placement
  (`dependencies`, `devDependencies`, `peerDependencies`, `peerDependenciesMeta`,
  `overrides`), `@types/*` placement, and supply-chain controls (`minimumReleaseAge`,
  lifecycle script blocking, audits, CycloneDX SBOM).
- [Tsconfig And Typechecking](reference/tsconfig-and-typechecking.md) — Production
  `tsconfig.json` blueprints (Bun apps `bundler` + `noEmit`, Node native/compiled
  `NodeNext`, publishable libraries with `isolatedDeclarations`), `strict` +
  `noUncheckedIndexedAccess` + `exactOptionalPropertyTypes` + `verbatimModuleSyntax` +
  `erasableSyntaxOnly` + `noImplicitOverride`, `tsc --showConfig`/`--listFilesOnly`,
  `tsc -b` project references, and TS 6.0/`tsgo` awareness.
- [Linting And Formatting](reference/linting-and-formatting.md) — Biome v2 default
  (`types` domain type-aware rules without `tsc`, framework domains, `extends: "//"`
  monorepos, scanner vs. diagnosed set, covering `src/` and `tests/`), ESLint v9+ Flat
  Config + `typescript-eslint` v8 `strictTypeChecked` + `projectService: true`, Prettier
  cwd ignore trap, and brownfield ratcheting.
- [Builds And Packaging](reference/builds-and-packaging.md) — `package.json` `exports`
  (`types` condition first, `import` before `require`, `"default"` fallback), ESM-only vs.
  dual ESM/CJS and `.d.mts`/`.d.cts` pairing, `files` allowlist and nested `.npmignore`
  traps, `sideEffects: false`, `tsdown` (Rolldown + `oxc-transform` `isolatedDeclarations`
  + `publint`/`attw` `ci-only`), `bun build`/`--compile`, and `tsc` emit.
- [CI, Pre-Commit, And Publishing](reference/ci-precommit-and-publishing.md) — Four-layer
  package verification (`bun pm pack`/`npm pack` + `--ignore-scripts` trap, real `.tgz`
  inspection, `publint`, `attw --pack .`, clean consumer install outside workspace),
  GitHub Actions CI, `lefthook`, Changesets, and npm Trusted Publishing (OIDC + Sigstore
  provenance).
