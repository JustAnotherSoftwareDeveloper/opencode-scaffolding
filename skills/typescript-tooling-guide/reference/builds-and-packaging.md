# Builds And Packaging

Package TypeScript libraries so ESM, CJS (when required), bundlers, Bun, and every
TypeScript `moduleResolution` mode resolve runtime code and `.d.ts` declarations cleanly.

## `package.json` `exports` Map And Condition Ordering

Node.js, Bun, bundlers, and TypeScript evaluate `"exports"` conditions **top-to-bottom**
and stop at the first match. Getting key order wrong is the #1 source of broken npm
packages:

1. **`"types"` MUST come first** inside every condition block so TypeScript resolves
   declarations before matching runtime entrypoints.
2. **`"import"` MUST precede `"require"`** (when dual-publishing) so ESM consumers and
   modern bundlers never fall back to CommonJS.
3. **End with `"default"`** as a fallback when appropriate.
4. **Match declaration extensions to runtime module format** to prevent *Masquerading as
   CJS* (`FalseCJS`) / *Masquerading as ESM* errors in `node16`/`nodenext`:
   - ESM runtime (`.mjs`, or `.js` under `"type": "module"`) → `.d.mts` (or `.d.ts` under `"type": "module"`)
   - CJS runtime (`.cjs`) → `.d.cts`

### Pure ESM Package (Recommended Default For New Libraries)

With Node 22.12+ supporting `require(esm)` for synchronous ESM and Bun running ESM
natively, prefer **ESM-only** for new libraries unless explicit Node 18/legacy CJS
support is required (eliminating the dual-package hazard):

```json
{
  "name": "@acme/billing-sdk",
  "version": "1.0.0",
  "type": "module",
  "sideEffects": false,
  "files": ["dist"],
  "exports": {
    ".": {
      "types": "./dist/index.d.mts",
      "import": "./dist/index.mjs",
      "default": "./dist/index.mjs"
    },
    "./testing": {
      "types": "./dist/testing.d.mts",
      "import": "./dist/testing.mjs",
      "default": "./dist/testing.mjs"
    }
  }
}
```

### Dual ESM + CJS Package (When Legacy CJS Support Is Required)

```json
{
  "exports": {
    ".": {
      "import": {
        "types": "./dist/index.d.mts",
        "default": "./dist/index.mjs"
      },
      "require": {
        "types": "./dist/index.d.cts",
        "default": "./dist/index.cjs"
      }
    }
  }
}
```

## Choosing The Right Build Tool

- **`tsdown` (Rolldown + `oxc-transform`) — Recommended for publishable npm libraries:**
  - Automatically externalizes `dependencies` and `peerDependencies` while bundling
    private build helpers.
  - Pair with `"isolatedDeclarations": true` and `"declarationMap": true` in
    `tsconfig.json` so `tsdown` generates `.d.mts`/`.d.cts` via Rust `oxc-transform`
    instead of slow `tsc` fallback.
  - Enable built-in `publint` and `attw` checks (`'ci-only'` keeps local watch fast):

```ts
// tsdown.config.ts
import { defineConfig } from "tsdown";

export default defineConfig({
  entry: ["src/index.ts", "src/testing.ts"],
  format: ["esm"],
  dts: { sourcemap: true },
  clean: true,
  publint: "ci-only",
  attw: "ci-only",
  failOnWarn: "ci-only",
});
```

- **`bun build` / `bun build --compile` — Recommended for Bun apps and standalone CLIs:**
  - Bundles TypeScript apps with `--target=bun --minify` or compiles standalone single-file
    executables via `bun build --compile --minify --sourcemap=external ./src/cli/app.ts --outfile ./dist/app`.
  - Use `--obfuscate` only when stripping symbol/path metadata in distributed binaries.
- **`tsc` emit — Recommended for pure TypeScript monorepo packages or zero-bundler Node
  libraries:** Preserves 1:1 file layout under `dist/`, guarantees full compiler fidelity,
  and works cleanly with `tsc -b` project references.

## Archive Hygiene: `files` Allowlist And `.npmignore` Traps

- **Always declare an explicit `"files": ["dist"]` allowlist** in `package.json`
  (`package.json`, `README.md`, and `LICENSE` are included automatically by npm). Never
  rely solely on `.gitignore` to keep `.env`, fixtures, or test snapshots out of tarballs.
- **Beware nested `.npmignore` files:** A nested `.npmignore` inside a subdirectory can
  silently exclude files listed in root `"files"`, or override `.gitignore` in unexpected
  ways. Delete stray `.npmignore` files when using `"files"`.
- **Declare `"sideEffects": false`** (or an array of side-effectful files) so downstream
  bundlers can tree-shake unused exports safely.
