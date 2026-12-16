# Coverage And CI Verification

Measure branch, line, and function coverage honestly across Bun, Vitest, and Node.js while
avoiding denominator illusions, plus enforce type-level test suites in CI.

## Coverage Engines And Denominator Traps

A percentage alone is meaningless unless you know which files entered the denominator and
how lines/branches were mapped back to TypeScript source:

- **Loaded-only vs. all-files denominator:** Engines that only measure imported modules
  hide completely untested source files (0% files vanish from the denominator). Always
  configure explicit `include` globs covering `src/**/*.ts` (or inspect uncovered modules
  in CI) so new untested files visibly lower coverage.
- **Physical vs. executable lines:** Type-only declarations (`interface`, `type`), blank
  lines, and comments disappear after transpilation; coverage engines count executable
  statements/branches, not raw file lines.

### 1. Bun Native JSC Coverage (`bunfig.toml`)

Bun uses **JavaScriptCore's native coverage engine**, not `c8` or Istanbul (so
`/* c8 ignore next */` pragmas are completely ignored!):

```toml
# bunfig.toml
[test]
coverageSkipTestFiles = true
coverageReporter = ["text", "lcov"]
coverageThreshold = { lines = 0.85, functions = 0.85 }
```

- **Per-file threshold gotcha:** Bun's `coverageThreshold` evaluates **per-file** limits
  (and historically requires the `text` reporter enabled when enforcing thresholds). One
  low-coverage helper file fails the threshold even if the repo average is high.
- **`coverageIgnoreSourcemaps`:** Keep sourcemaps respected (default) so reported lines
  map back to original `.ts` lines rather than transpiled output.

### 2. Vitest v3.2+ / v4 (`@vitest/coverage-v8` AST-Aware Remapping)

- **Default to `provider: "v8"` on Vitest v3.2+ / v4:** Modern Vitest V8 coverage uses
  **AST-based coverage remapping**, delivering native V8 speed with Istanbul-grade branch
  and TypeScript accuracy (eliminating legacy V8 transpilation skew):

```ts
// vitest.config.ts (coverage excerpt)
coverage: {
  provider: "v8",
  include: ["src/**/*.ts"],
  exclude: ["src/**/index.ts", "src/**/types.ts", "**/*.d.ts"],
  reporter: ["text", "lcov"],
  thresholds: {
    lines: 85,
    branches: 80,
    functions: 85,
  },
}
```

### 3. Node.js Native Coverage (`node --test --experimental-test-coverage`)

- Enforce thresholds directly via CLI flags (Node 22.8+ / 24 LTS):
  `node --test --experimental-test-coverage --test-coverage-lines=85 --test-coverage-branches=80 --test-coverage-functions=85`.
- **`--test-coverage-exclude` trap:** Passing `--test-coverage-exclude=<glob>` **replaces**
  Node's built-in default exclude list (such as `node_modules/**` and test files) rather
  than appending to it — always re-include test globs and `node_modules/**` explicitly
  when using this flag.

## Type-Level Test Suites (`*.test-d.ts`)

For libraries and shared domain SDKs, run static type tests in CI alongside runtime tests:

- **Vitest (`vitest typecheck`):** Place type assertions in `*.test-d.ts` files using
  `expectTypeOf(val).toEqualTypeOf<Expected>()` and `toExtend<T>()`, plus
  `@ts-expect-error` for negative cases.
- **Bun / zero-dep TS repos:** Include `tests/types/*.test-d.ts` in `tsconfig.json` and
  assert via `tsc --noEmit` with helper `type Equal<A, B>` + `@ts-expect-error` checks.

## Diff Coverage Ratcheting And CI Matrices

- **Brownfield ratcheting:** Never set a low global threshold that lets new code ship
  untested, and never freeze a legacy team with an unreachable 90% global bar overnight.
  Enforce **diff coverage** (e.g., ≥ 85% line/branch coverage on changed lines from `lcov`)
  so every PR ratchets quality upward.
- **CI matrix discipline:** Run fast checks (`typecheck`, `lint`, `tests/unit`) on every
  push, run `tests/integration` (Testcontainers/MSW) on every PR, and for npm libraries
  verify against **Bun + Node.js 22 LTS + Node.js 24 LTS** with the packed tarball smoke
  test.
