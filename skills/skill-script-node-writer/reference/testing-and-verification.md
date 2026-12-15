# Testing And Verification

`bun:test` isolation, `Bun.spawnSync` CLI integration testing, mocking pitfalls, and
honest JavaScriptCore coverage verification for `scripts/node/`.

## Test File Mapping

- `tests/<name>.test.ts` — Unit tests calling `src/lib/<domain>/*.ts` directly.
- `tests/<name>.cli.test.ts` — CLI integration tests invoking `src/cli/<name>.ts` via
  `Bun.spawnSync`.
- `tests/shared.test.ts` (or `tests/<shared-module>.test.ts`) — Unit tests for
  `src/lib/shared/*.ts`.

Keep every test active — never commit `.skip` or `.todo` modifiers.

## Isolation And Real `bun:test` Gotchas

### Per-Test Temp Directories (`withTempDir`)

Prefer a synchronous `try/finally` helper per test over shared `beforeAll`/`afterAll`
directories so failed assertions never leak temp dirs and parallel/reordered tests never
share mutable files:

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
persists into subsequent test files in the same `bun test` invocation. Instead:

- Prefer **dependency injection** (pass small reader/clock/runner functions as optional
  parameters) for pure unit tests.
- When intercepting a method on an object (`process.stderr.write`, `process.exit`), use
  `spyOn(...)` and always restore in `try/finally` or `afterEach(() => mock.restore())`.

### Unit-Testing `die()` / `process.exit()`

Throw a sentinel error from a `process.exit` spy so the `never`-returning helper stops
control flow cleanly without terminating the test runner:

```ts
import { afterEach, describe, expect, mock, spyOn, test } from "bun:test";
import { ExitCode } from "../src/lib/shared/exit-codes.ts";
import { die } from "../src/lib/shared/format.ts";

afterEach(() => {
  mock.restore();
});

describe("die", () => {
  test("writes message to stderr and exits with code", () => {
    const stderrSpy = spyOn(process.stderr, "write").mockImplementation(() => true);
    const exitSpy = spyOn(process, "exit").mockImplementation(() => {
      throw new Error("EXIT_SENTINEL");
    });

    expect(() => die("Error: bad input", ExitCode.INVALID_INPUT)).toThrow(
      "EXIT_SENTINEL",
    );
    expect(stderrSpy).toHaveBeenCalledWith("Error: bad input\n");
    expect(exitSpy).toHaveBeenCalledWith(ExitCode.INVALID_INPUT);
  });
});
```

### Subprocess CLI Tests With `Bun.spawnSync`

Resolve `cliPath` from `import.meta.dir` so tests work regardless of current working
directory, decode `stdout` and `stderr` with `.toString("utf8")`, and exercise every
documented exit code:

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

## Honest Coverage And Verification Workflow

Bun measures coverage using **JavaScriptCore's native coverage engine**, not `c8` (so
`/* c8 ignore */` pragmas are not honored). Without a `coverageThreshold` entry in
`bunfig.toml`, `bun test --coverage` prints uncovered line numbers and **still exits
`0`**. Always inspect the coverage table for the files you created or edited.

Run the complete verification sequence from the repo root:

1. `bun run --cwd scripts/node typecheck` — `tsc --noEmit` over `src/`.
2. `bun run --cwd scripts/node lint` — Biome lint & format check over `src/` (also run
   `bunx --cwd scripts/node biome check tests/` for touched test files).
3. `bun run --cwd scripts/node test` — full Bun test suite.
4. `bun run --cwd scripts/node test:coverage` — inspect uncovered lines in every
   touched `src/` module and add targeted tests for reachable branches and error paths.
5. `bun run --cwd scripts/node <script-name> --help` — verify help exits `0`.
