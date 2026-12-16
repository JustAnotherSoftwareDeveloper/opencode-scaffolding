# Package Managers And Workspaces

Keep dependency resolution deterministic, lock down install lifecycle scripts by default,
and eliminate version drift across monorepos using native workspaces and catalogs.

## Bun-First Default (`bun.lock` + `bunfig.toml`)

- **Commit the text lockfile (`bun.lock`):** Bun 1.2+ writes a human-reviewable JSONC
  text lockfile `bun.lock` (migrating legacy binary `bun.lockb` via
  `bun install --save-text-lockfile --frozen-lockfile --lockfile-only && rm bun.lockb`).
- **Enforce frozen installs in CI and Docker:** Always run `bun install --frozen-lockfile`
  (add `--production` for runtime container stages). Never hand-edit `bun.lock`.
- **Supply-chain hardening in `bunfig.toml`:**

```toml
[install]
# Require newly published npm versions to age 7 days before resolution
# (already-locked versions in bun.lock bypass this check)
minimumReleaseAge = 604800
```

- **Understand `trustedDependencies` semantics (critical gotcha):**
  - Bun blocks npm lifecycle scripts (`preinstall`, `install`, `postinstall`) by default,
    except for a small curated built-in allowlist.
  - **Declaring `"trustedDependencies": [...]` in `package.json` REPLACES Bun's built-in
    default allowlist** — it does not extend it! If you list one package, explicitly
    include any other needed build-script packages (e.g., `sharp`, `esbuild`).
  - Set `"trustedDependencies": []` (or `ignoreScripts = true` in `bunfig.toml`) to block
    all dependency install scripts completely.
  - Local `file:`/`link:` and Git dependencies are never auto-trusted even if their name
    matches Bun's default list.
- **Native Workspaces & Catalogs:** Define shared dependency versions once in the root
  `package.json` and consume them across packages with `"catalog:"` / `"workspace:*"`:

```json
{
  "private": true,
  "workspaces": {
    "packages": ["apps/*", "packages/*"],
    "catalog": {
      "zod": "^4.0.0",
      "typescript": "^5.8.0"
    },
    "catalogs": {
      "testing": {
        "fast-check": "^4.0.0"
      }
    }
  }
}
```

## Node.js LTS Alternative: `pnpm` 10+

For Node-first repositories and large monorepos:

- **Lifecycle scripts blocked by default (pnpm 10+):** `pnpm` 10 blocks all dependency
  build scripts unless explicitly allowlisted under `pnpm.onlyBuiltDependencies` (or
  `allowBuilds`) in `package.json` / `pnpm-workspace.yaml`:

```json
{
  "pnpm": {
    "onlyBuiltDependencies": ["esbuild", "sharp"]
  }
}
```

- **Catalogs & pruned container deploys:** Define `catalog:` in `pnpm-workspace.yaml`,
  enforce `pnpm install --frozen-lockfile` in CI, and extract standalone production trees
  for Docker with `pnpm --filter @org/api --prod deploy /prod`.

## Brownfield Managers, Corepack, And Competing Lockfiles

- **npm (`package-lock.json`):** Use `npm ci --ignore-scripts` in CI where scripts are
  unneeded; never run `npm install` in CI (it mutates `package-lock.json`).
- **Yarn Modern (`yarn.lock`):** Use `yarn install --immutable` in CI; respect whether
  the repo uses `nodeLinker: node-modules` or Plug'n'Play (`.pnp.cjs`).
- **Corepack removal in Node 25+:** Do not rely on `corepack` being pre-bundled forever;
  still record `"packageManager": "pnpm@10.x.y"` (or pin Bun/pnpm explicitly in CI via
  `oven-sh/setup-bun` / `pnpm/action-setup`) for version pinning.
- **Never allow competing lockfiles:** A repo containing both `bun.lock` and
  `package-lock.json` causes silent CI/local divergence. Keep exactly one authoritative
  lockfile matching the project's declared package manager.
- **Separate the 7 invocation evidence layers:** Manifest `package.json`, lockfile,
  workspace glob, installed `node_modules/.bin`, `packageManager` field, invoked wrapper
  (`bun run` vs. `pnpm run`), and executed runtime binary (`bun` vs. `node`) each answer
  a separate question — inspect actual invocations rather than guessing from one file.
