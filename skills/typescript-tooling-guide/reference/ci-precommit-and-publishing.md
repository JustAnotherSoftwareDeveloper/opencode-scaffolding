# CI, Pre-Commit, And Publishing

Verify built packages at all four consumer layers before release, run fast deterministic
CI pipelines on Bun and Node.js, and publish exclusively via npm OIDC Trusted Publishing.

## Four-Layer Package Verification Ladder

Source-tree tests and workspace symlinks hide packaging bugs. Before releasing any npm
library, verify all four layers in order:

1. **Pack & inspect the real `.tgz` tarball:**
   - **Trap:** Both `npm pack --dry-run` and `bun pm pack --dry-run` still execute
     `prepack`, `prepare`, and `postpack` lifecycle scripts! Pass `--ignore-scripts` if
     you only want a read-only preview without side effects.
   - Generate the actual tarball (`bun pm pack` or `npm pack`) and inspect every member
     (`tar -tzf *.tgz`) to verify `dist/` outputs, `.d.mts`/`.d.cts`, `LICENSE`, and zero
     leaked `.env`/tests/fixtures.
2. **Validate `package.json` structure with `publint`:** Catches broken `exports` paths,
   missing files, bad condition order, and ESM/CJS extension mismatches.
3. **Validate TypeScript resolution across all modes with `@arethetypeswrong/cli` (`attw`):**
   Simulates `node10`, `node16`, `nodenext`, and `bundler` resolution against the packed
   tarball (`bunx @arethetypeswrong/cli --pack .`), catching `FalseCJS`, `FalseESM`, and
   missing declaration exports.
4. **Clean consumer install smoke test outside the workspace:** Create a fresh temp
   directory outside the repository, install the `.tgz` tarball, and run both a real
   runtime import (`bun -e ...` / `node -e ...`) and a strict `tsc --noEmit` consumer
   type-check (under `NodeNext` and `Bundler`).

```json
{
  "scripts": {
    "build": "tsdown",
    "verify:pack": "bunx publint && bunx @arethetypeswrong/cli --pack ."
  }
}
```

## GitHub Actions CI Blueprint (Bun-First + Optional Node Matrix)

Run frozen installs, strict typecheck, read-only Biome/ESLint check, unit + coverage
tests, audit, and package verification on every PR:

```yaml
name: CI
on: [pull_request, push]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: oven-sh/setup-bun@v2
        with:
          bun-version: "1.2.15"
      - run: bun install --frozen-lockfile
      - run: bun run typecheck
      - run: bun run lint
      - run: bun test --coverage
      - run: bun pm audit
```

- For published npm libraries targeting both Bun and Node.js consumers, add a secondary
  matrix job running `node: [22, 24]` with the clean tarball smoke test and Vitest /
  `node --test` suite.

## Local Git Hooks (`lefthook`)

Keep pre-commit hooks fast and version-pinned so developers do not bypass them with
`--no-verify`:

- Run staged Biome formatting/lint checks (`lefthook` with `{staged_files}`) on commit;
  defer full `tsc --noEmit`, integration tests, and `publint`/`attw` to pre-push or CI.
- Pin tool versions via `bun.lock` / `package.json` rather than unpinned `npx`/`bunx`
  invocations in hooks.

## Versioning (Changesets) And npm Trusted Publishing (OIDC)

- **Use Changesets (`@changesets/cli`)** for monorepos and libraries to generate semantic
  version bumps, coordinated workspace ranges, and changelogs via automated release PRs.
- **Publish via npm Trusted Publishing (OIDC) — zero static `NPM_TOKEN` secrets:**
  1. Ensure `package.json` declares an exact matching `repository.url`.
  2. Register your GitHub repository + release workflow filename as a Trusted Publisher
     under package settings on `npmjs.com`.
  3. Grant `id-token: write` and `contents: read` permissions in the release workflow;
     public packages published from public repos automatically receive Sigstore
     cryptographic provenance attestations without storing long-lived npm tokens.
- Never publish directly from a developer laptop or unreviewed branch; require an
  explicit user authorization and passing verification ladder before any release tag.
