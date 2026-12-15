# CLI And TypeScript

TypeScript/Bun idioms, deterministic I/O safety, `cleye` CLI patterns, and a verified
Biome/`tsc`-clean example for `scripts/node/`.

## TypeScript And Bun Idioms

- **Built-in and relative imports:** Prefix every Node built-in with `node:` (`node:fs`,
  `node:path`, `node:os`). Include the `.ts` extension on all local relative imports
  (`../lib/shared/format.ts`). Avoid barrel `index.ts` files.
- **Strict typing without Biome violations:**
  - Add explicit parameter and return types on all exported functions.
  - Never use non-null assertions (`value!`) — Biome enforces `noNonNullAssertion` as an
    error. Narrow explicitly with `if (value === undefined)`.
  - Avoid `const enum` (breaks under Bun / isolated transpilation). Use a regular `enum`
    or `const ExitCodes = { ... } as const`.
  - Narrow `catch (err: unknown)` with `err instanceof Error ? err.message : String(err)`.
  - Prefer discriminated unions (`{ ok: true; data: T } | { ok: false; error: string }`)
    or typed domain error classes in `src/lib/` instead of calling `process.exit()`
    inside library functions.

## Deterministic And Safe Automation Patterns

- **Locale-independent sorting:** Never use `Array.prototype.sort()` without a
  comparator or `localeCompare()` when deterministic ordering matters across machines;
  use code-unit ordering:
  ```ts
  const sorted = [...items].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  ```
- **Atomic file writes:** Write to a sibling temp file in the destination directory and
  swap with `renameSync(tmpPath, destPath)`, cleaning up the temp file in `catch`.
- **Path containment:** Resolve both root and candidate with `resolve()`, then check
  `relative(resolvedRoot, resolvedTarget)` does not start with `".."` and is not
  absolute (`!isAbsolute(rel)`).
- **Stdout purity:** Emit only the machine-readable payload to stdout
  (`process.stdout.write(`${JSON.stringify(payload)}\n`)`). Send all warnings, progress,
  and `Error: <detail>` messages to `process.stderr.write(...)`.

## `cleye` And Bun `--` Handling

Use the **named** import `import { cli } from "cleye"`.

**Critical Bun gotcha:** When invoked via `bun run script.ts -- -leading-dash.md`, Bun
consumes the first `--` itself. Forward `process.argv.slice(2)` to `cli(...)` so a
second `--` or explicit flags survive intact, and inspect only arguments before `--`
when detecting mode flags (the pattern used in `scripts/node/src/cli/lint-md.ts`):

```ts
const userArgv = process.argv.slice(2);
const endOfFlags = userArgv.indexOf("--");
const optionArgv = endOfFlags === -1 ? userArgv : userArgv.slice(0, endOfFlags);
```

When a CLI accepts NUL-separated path streams from an upstream producer (`--paths-from`),
read the file as a UTF-8 buffer, split on `"\0"`, reject empty streams, and validate
each path fails closed.

## Verified Reference Example

Core module (`src/lib/heading-outline/core.ts`):

```ts
import { readFileSync } from "node:fs";
import { remark } from "remark";
import { visit } from "unist-util-visit";

export interface HeadingEntry {
  depth: number;
  text: string;
  line: number;
}

export class OutlineInputError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "OutlineInputError";
  }
}

export function extractHeadings(markdown: string): HeadingEntry[] {
  const tree = remark().parse(markdown);
  const headings: HeadingEntry[] = [];

  visit(tree, "heading", (node) => {
    const parts: string[] = [];
    visit(node, "text", (textNode) => {
      parts.push(textNode.value);
    });
    headings.push({
      depth: node.depth,
      text: parts.join("").trim(),
      line: node.position?.start.line ?? 0,
    });
  });

  return headings;
}

export function extractHeadingsFromFile(filePath: string): HeadingEntry[] {
  let content: string;
  try {
    content = readFileSync(filePath, "utf8");
  } catch (err: unknown) {
    const detail = err instanceof Error ? err.message : String(err);
    throw new OutlineInputError(`cannot read ${filePath}: ${detail}`);
  }
  return extractHeadings(content);
}
```

Thin CLI adapter (`src/cli/heading-outline.ts`):

```ts
import { resolve } from "node:path";
import { cli } from "cleye";
import {
  OutlineInputError,
  extractHeadingsFromFile,
} from "../lib/heading-outline/core.ts";

const CliExit = {
  OK: 0,
  RUNTIME_ERROR: 1,
  USAGE_ERROR: 2,
} as const;

function fail(message: string, code: number): never {
  process.stderr.write(`Error: ${message}\n`);
  process.exit(code);
}

const argv = cli(
  {
    name: "heading-outline",
    version: "1.0.0",
    parameters: ["<markdown-file>"],
    flags: {
      verbose: {
        type: Boolean,
        alias: "v",
        default: false,
        description: "Print diagnostic lines to stderr.",
      },
    },
  },
  undefined,
  process.argv.slice(2),
);

const rawPath = argv._.markdownFile;
if (!rawPath) {
  fail("missing required argument <markdown-file>", CliExit.USAGE_ERROR);
}

const resolvedPath = resolve(rawPath);
if (argv.flags.verbose) {
  process.stderr.write(`Reading: ${resolvedPath}\n`);
}

try {
  const headings = extractHeadingsFromFile(resolvedPath);
  process.stdout.write(`${JSON.stringify({ path: resolvedPath, headings })}\n`);
  process.exit(CliExit.OK);
} catch (err: unknown) {
  if (err instanceof OutlineInputError) {
    fail(err.message, CliExit.RUNTIME_ERROR);
  }
  const detail = err instanceof Error ? err.message : String(err);
  fail(`unexpected failure: ${detail}`, CliExit.RUNTIME_ERROR);
}
```
