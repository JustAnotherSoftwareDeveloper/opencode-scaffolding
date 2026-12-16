# Library Selection And Dependencies

Reach for Bun and Node.js built-ins before adding npm packages, separate app vs. library
dependency placement cleanly, and enforce supply-chain controls at install and CI time.

## Built-In First Rubric (Zero-Dependency Baseline)

Before adding a third-party package, check whether modern Bun / Node.js 22–24 LTS already
ships a faster, zero-CVE built-in:

- **HTTP client:** Global `fetch` (backed by `undici` on Node, native on Bun) +
  `AbortSignal.timeout()` / `AbortSignal.any()` instead of `node-fetch`, `cross-fetch`,
  or `axios` (unless interceptors/retries justify `ky`/`undici`).
- **Crypto, UUIDs, hashing:** `node:crypto` (`crypto.randomUUID()`, `timingSafeEqual()`,
  Web Crypto `crypto.subtle`, `scrypt`) or `Bun.password` (Argon2id built-in!) instead of
  `uuid` or legacy `md5`/`sha1` packages.
- **File I/O & globbing:** `node:fs/promises` (`cp`, `rm`, `mkdtemp`), `Bun.file`/`Bun.write`,
  and `Bun.Glob` / `node:fs` `glob` instead of `rimraf`, `mkdirp`, or `fs-extra`.
- **CLI arg parsing (simple tools):** `node:util` `parseArgs` (or `cleye` for typed CLIs).
- **Deep cloning & URL routing:** Global `structuredClone()`, `URL`, `URLSearchParams`,
  `URLPattern`.
- **Testing (greenfield Bun / simple Node):** `bun:test` or `node:test` + `node:assert/strict`
  (add Vitest when targeting cross-runtime Node suites needing V8 AST coverage, `projects`,
  or `expectTypeOf`).

## Evaluating Third-Party Dependencies

When a real dependency is justified (HTTP router, ORM, schema validator, logger, queue),
verify five criteria before adding it:

1. **ESM-native + first-party TypeScript types:** Ships `.d.ts`/`.d.mts` directly rather
   than lagging `@types/*` definitions.
2. **Minimal transitive footprint:** Inspect install tree depth (`bun pm ls` / `pnpm why`);
   prefer zero- or few-dependency modern packages (Hono, Zod v4, Valibot, Drizzle, Pino).
3. **Active maintenance & runtime compatibility:** Actively maintained against Node 22/24
   LTS and Bun 1.2+ without native `node-gyp` build surprises when pure JS/TS suffices.
4. **License compatibility:** Permissive SPDX license (`MIT`, `Apache-2.0`, `BSD-3-Clause`,
   `ISC`) compatible with the project.
5. **No install lifecycle scripts** unless strictly necessary for a prebuilt binary.

## Dependency Placement And Pinning Strategy

- **Applications & services (deployables):**
  - Keep runtime libraries in `"dependencies"`, build/lint/test/typecheck tools and
    `@types/*` in `"devDependencies"`.
  - Commit the lockfile (`bun.lock` / `pnpm-lock.yaml`) as the exact reproducible pin;
    use semver carets (`^`) in `package.json` or `catalog:` and bump deliberately via PRs.
- **Publishable npm libraries:**
  - Keep `"dependencies"` minimal and use wide compatible semver ranges (`^`) so consumers
    do not suffer duplicate copies in `node_modules`.
  - Put shared framework/runtime integrations (e.g., `zod`, `hono`, `react`, `drizzle-orm`)
    in `"peerDependencies"` (marking optional integrations in `"peerDependenciesMeta":
    { "pkg": { "optional": true } }`) — never bundle a consumer's peer dependency.
  - **CRITICAL `@types/*` rule for libraries:** If your exported `.d.ts` files reference a
    type from `@types/foo`, `@types/foo` MUST be in `"dependencies"` (or `"peerDependencies"`),
    not `"devDependencies"`, or consumers fail with `TS7016`/`TS2307`.
- **Transitive overrides (`overrides` / `pnpm.overrides`):** Use only for temporary CVE
  remediation with a comment or tracking issue, and remove once upstream releases a fix.

## Supply-Chain Hygiene

- Block arbitrary `postinstall` scripts (`trustedDependencies` in Bun;
  `onlyBuiltDependencies` in `pnpm` 10+).
- Enforce release-age cooldowns (`minimumReleaseAge = 604800` in `bunfig.toml`) so newly
  published malicious versions cannot auto-resolve.
- Run vulnerability audits in CI (`bun pm audit` / `pnpm audit --audit-level=high` /
  `osv-scanner`) and emit a CycloneDX SBOM (`@cyclonedx/cyclonedx-npm`) on release tags.
