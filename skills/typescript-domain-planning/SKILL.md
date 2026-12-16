---
name: typescript-domain-planning
description: "Use as a passive planning router for TypeScript-only Bun and Node.js projects: maps TypeScript workflows (project setup, CLI, web service/Docker, features, tests, tooling, packaging) to slice order, contracts, enterprise-typescript-writer, and passive TypeScript guides."
selection:
  role: reference
  tags:
    actions: [plan TypeScript project, route TypeScript workflow, slice TypeScript tasks]
    inputs: [TypeScript project request, Bun or Node.js architecture goal]
    outputs: [TypeScript workflow route, TypeScript slice plan, skill assignments]
    topics: [TypeScript domain planning, Bun, Node.js, TypeScript workflows, skill routing]
    environments: [TypeScript application, Bun service, Node.js service, TypeScript CLI, npm library]
    constraints: [passive planning reference, TypeScript-only scope, no side effects]
  use_when:
    - "a request plans, decomposes, or architects work in a TypeScript Bun or Node.js project"
  not_for:
    - "editing TypeScript files, running commands, or authoring repo scripts under scripts/node/"
    - "standalone JavaScript authoring, allowJs/checkJs diagnostics, or JSDoc-typed .js files"
  supports: [breakdown-tasks, plan-writer, proposal]
class: planning
---

# TypeScript Domain Planning Router

Passive workflow router for planning and decomposing work in TypeScript-only user
applications, services, CLIs, libraries, and monorepos targeting Bun or Node.js 22/24 LTS.
Pair this router with `task-contract` for generic slicing and handoff rules, and with
`planning-pipeline-architecture` for upstream stage selection.

Scope is strictly **TypeScript-only** (`.ts`, `.mts`, `.cts`, `.tsx`, `tsconfig.json`,
declarations, and TSDoc comments on exported declarations). Standalone JavaScript source
authoring, `allowJs`/`checkJs` checking, and JSDoc-typed `.js` files are out of scope.
Repository-local helper scripts under `scripts/node/` belong to `skill-script-node-writer`,
not to this family.

## TypeScript Skill Family Map

Assign user TypeScript execution tasks to one operational owner plus the **1–2 passive
documentation guides** matching the slice's abstraction level (within `task-contract`'s
0–2 documentation cap):

- **`enterprise-typescript-writer` (`operation`):** Sole operational owner for user
  TypeScript projects — handles greenfield setup, production code, tests, quality gates,
  dependency and lockfile updates, Dockerfiles, and npm package/tarball verification.
- **`typescript-style-guide` (`documentation`):** Code-level enterprise TypeScript craft —
  module facades, `as const` unions, Zod v4 boundaries, modern typing, class/receiver/value
  hazards, errors/resource safety, async/Pino idioms, code-level testing craft, and
  anti-LLM-slop patterns.
- **`typescript-architecture-guide` (`documentation`):** High-level system architecture —
  `src/lib/<capability>/` + thin adapter topology, `clig.dev` CLIs, Hono on `Bun.serve`
  and Fastify v5 web services, Drizzle/PostgreSQL migrations, BullMQ workers/resilience,
  Bun vs. Node 22/24 runtime/concurrency mechanics, Pino + OpenTelemetry observability,
  OWASP security, and multi-stage Bun/Node Dockerfiles.
- **`typescript-tooling-guide` (`documentation`):** Toolchain, dependency governance, and
  delivery — Bun (`bun.lock`, `bunfig.toml`, `trustedDependencies`, workspaces/catalogs)
  and `pnpm` 10+, library selection, strict `tsconfig.json`, Biome v2 / ESLint Flat Config,
  `tsdown`/`bun build` packaging, `publint`/`attw`, CI, and npm OIDC Trusted Publishing.
- **`typescript-testing-guide` (`documentation`):** High-level test suite architecture —
  test layers and verified fakes, `bun test` / Vitest v3–4 / `node:test` runner and
  isolation architecture, Testcontainers + MSW v2 + in-process HTTP seams, async/CLI
  testing, `fast-check`/contract/StrykerJS mutation testing, and coverage/CI matrices.

## Quick Workflow Routing

Route each workflow slice to `enterprise-typescript-writer` plus these default passive
guides:

- **Setting up a new TypeScript project:** `typescript-tooling-guide` +
  `typescript-architecture-guide`
- **Building a CLI application:** `typescript-architecture-guide` +
  `typescript-style-guide` (use `typescript-tooling-guide` on bundling/binary/bin-export
  slices)
- **Building a web service, API, or worker (with Docker):** `typescript-architecture-guide`
  + `typescript-style-guide` (use `typescript-testing-guide` on integration/contract test
  slices)
- **Adding or modifying functionality (feature, bugfix, refactor):**
  `typescript-style-guide` (add `typescript-architecture-guide` only when introducing a
  new capability or adapter seam)
- **Architecting or expanding a test suite:** `typescript-testing-guide` +
  `typescript-style-guide`
- **Managing dependencies, quality tooling, or CI gates:** `typescript-tooling-guide`
- **Packaging and distributing an npm library:** `typescript-tooling-guide` (add
  `typescript-architecture-guide` when defining or changing public package boundaries)

## Default Precedence And Layout Posture

- **Brownfield first:** Preserve an existing repository's runtime (Bun vs. Node.js LTS),
  package manager (`bun`, `pnpm`, `npm`, `yarn`), test runner (`bun test`, Vitest,
  `node:test`, Jest), linter (Biome vs. ESLint), layout, and public API contracts unless
  migration is explicitly requested.
- **Greenfield default (Bun-first):** Use **Bun 1.2/1.3+**, `bun.lock`, `bunfig.toml`,
  strict `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`, `verbatimModuleSyntax`,
  `erasableSyntaxOnly`), Biome v2, `bun test`, and `src/lib/<capability>/` (explicit named
  `index.ts` facades over small focused submodules) + `src/lib/shared/` + thin adapters
  (`src/cli/`, `src/api/`, `src/workers/`). For publishable npm libraries targeting Node
  and Bun consumers, expose a clean `src/index.ts` facade backed by the same internal
  `src/lib/<capability>/` structure and build with `tsdown` (`publint` + `attw`).

## Reference Files

- [Workflow Routes](reference/workflow-routes.md) — Concrete vertical slice order,
  per-slice guide assignments, shared contracts, and verification ladders for all seven
  TypeScript workflows.
- [Request Decompression And Contracts](reference/request-decompression-and-contracts.md) —
  Unpacking ambiguous TypeScript requests into concrete scope boundaries, the six artifact
  and evidence layers, and what TypeScript task contracts must pin.
