# Testing And Coverage

`bun:test` isolation, `Bun.spawnSync` CLI integration testing, mocking pitfalls, and
enforced 100% unit test coverage for `scripts/node/`.

For general test execution, runner isolation, and coverage-denominator mechanics, load
`typescript-testing-guide` and consult
`typescript-testing-guide -> reference/coverage-and-ci-verification.md`.

## Test Layout Mirroring `src/{lib,cli}`

Keep test files small and aligned with the capability structure:

- `tests/<capability>/<module>.test.ts` (or `tests/<capability>.test.ts` for small
  capabilities) — Direct unit tests for `src/lib/<capability>/` and exported `src/cli/`
  `run*()` adapters.
- `tests/shared/*.test.ts` (or `tests/shared.test.ts`) — Unit tests for
  `src/lib/shared/`.
- `tests/<cli>.cli.test.ts` — Subprocess CLI integration tests invoking
  `src/cli/<cli>.ts` via `Bun.spawnSync`.

Keep every test active — never commit `.skip` or `.todo` modifiers.

## Isolation And Real `bun:test` Gotchas

### Per-Test Temp Directories (`withTempDir`)

Prefer a synchronous `try/finally` helper per test over shared `beforeAll`/`afterAll`
directories so failed assertions never leak temp dirs and tests stay order-independent:

```ts
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

function withTempDir(fn: (dir: string) => void): void {
  const dir = mkdtempSync(join(tmpdir(), "script-test-"));
  try {
    fn(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
```

### Avoid `mock.module()` — It Leaks Across Test Files

In Bun, `mock.module()` replaces entries in the **process-global module cache** and
persists into subsequent test files in the same `bun test` run. Instead:

- Prefer **dependency injection** (such as `io: CliIo` on `runHeadingOutline` or small
  reader/clock parameters) for pure unit tests.
- When intercepting a method on an object (`process.stderr.write`, `process.exit`), use
  `spyOn(...)` and always restore via `afterEach(() => mock.restore())`.

### Unit-Testing `die()` / `process.exit()`

Throw a sentinel error from a `process.exit` spy so a `never`-returning helper stops
control flow cleanly without terminating the test runner:

```ts
import { afterEach, describe, expect, mock, spyOn, test } from "bun:test";
import { ExitCode, die } from "../src/lib/shared/index.ts";

afterEach(() => {
  mock.restore();
});

describe("die", () => {
  test("writes message to stderr and exits with code", () => {
    const stderrSpy = spyOn(process.stderr, "write").mockImplementation(() => true);
    const exitSpy = spyOn(process, "exit").mockImplementation(() => {
      throw new Error("EXIT_SENTINEL");
    });

    expect(() => die("Error: bad input", ExitCode.USAGE_ERROR)).toThrow("EXIT_SENTINEL");
    expect(stderrSpy).toHaveBeenCalledWith("Error: bad input\n");
    expect(exitSpy).toHaveBeenCalledWith(ExitCode.USAGE_ERROR);
  });
});
```

### Unit-Testing Exported CLI Runners (`run*()`)

Call the exported `run*()` function directly with injected `stdout`/`stderr` collectors
to cover `src/cli/` at 100% unit coverage without spawning Bun:

```ts
import { describe, expect, test } from "bun:test";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { ExitCode, runHeadingOutline } from "../src/cli/heading-outline.ts";

describe("runHeadingOutline", () => {
  test("emits JSON stdout and verbose stderr on success", () => {
    withTempDir((dir) => {
      const target = join(dir, "doc.md");
      writeFileSync(target, "# Title\n\n## Details\n", "utf8");
      const out: string[] = [];
      const err: string[] = [];

      const code = runHeadingOutline(["--verbose", target], {
        stdout: (s) => out.push(s),
        stderr: (s) => err.push(s),
      });

      expect(code).toBe(ExitCode.OK);
      const parsed = JSON.parse(out.join(""));
      expect(parsed.headings).toHaveLength(2);
      expect(err.join("")).toContain("Reading:");
    });
  });
});
```

### Subprocess CLI Integration Tests (`Bun.spawnSync`)

Resolve `cliPath` from `import.meta.dir` so tests work from any working directory,
decode UTF-8 streams, and verify every documented exit code:

```ts
import { describe, expect, test } from "bun:test";
import { writeFileSync } from "node:fs";
import { join } from "node:path";

const cliPath = join(import.meta.dir, "../src/cli/heading-outline.ts");

function runCli(...args: string[]) {
  return Bun.spawnSync(
    ["bun", "run", cliPath, ...(args.length > 0 ? ["--", ...args] : [])],
    { env: { ...process.env } },
  );
}

describe("heading-outline CLI", () => {
  test("emits pure JSON on stdout and diagnostics on stderr", () => {
    withTempDir((dir) => {
      const target = join(dir, "doc.md");
      writeFileSync(target, "# Title\n\n## Details\n", "utf8");

      const result = runCli("--verbose", target);

      expect(result.exitCode).toBe(0);
      const parsed = JSON.parse(result.stdout.toString("utf8"));
      expect(parsed.headings).toEqual([
        { depth: 1, text: "Title", line: 1 },
        { depth: 2, text: "Details", line: 3 },
      ]);
      expect(result.stderr.toString("utf8")).toContain("Reading:");
    });
  });

  const errorCases = [
    { args: [] as string[], code: 1, stderr: "Missing required parameter" },
    { args: ["/nonexistent/file.md"], code: 1, stderr: "Error: cannot read" },
  ] as const;

  describe.each(errorCases)("error path: $args", ({ args, code, stderr }) => {
    test(`exits ${code}`, () => {
      const result = runCli(...args);
      expect(result.exitCode).toBe(code);
      expect(result.stdout.toString("utf8")).toBe("");
      expect(result.stderr.toString("utf8")).toContain(stderr);
    });
  });
});
```

## Enforced 100% Unit Coverage And Verification Ladder

Bun measures coverage using **JavaScriptCore's native coverage engine**, not `c8` (so
`/* c8 ignore */` pragmas are ignored). `scripts/node/bunfig.toml` enforces **100% line
and function coverage** (`coverageThreshold = { lines = 1.0, functions = 1.0 }`) on unit
tests so uncovered lines fail the gate non-zero.

- **Anti-gaming discipline:** Assert observable return values, thrown errors, JSON
  output, stderr diagnostics, and filesystem state — never write assertion-free calls or
  mock away the capability under test merely to satisfy 100% coverage.

Run the complete verification ladder from the repo root:

1. `bun run --cwd scripts/node typecheck` — `tsc --noEmit` over both `src/` and `tests/`.
2. `bun run --cwd scripts/node lint` — Biome check over both `src/` and `tests/`.
3. `bun run --cwd scripts/node test:unit:coverage` — enforced **100% unit line and
   function coverage** across `src/lib/` and `src/cli/`.
4. `bun run --cwd scripts/node test` — full unit + `Bun.spawnSync` CLI integration suite.
5. `bun run --cwd scripts/node <script-name> --help` — verify help exits `0`.
