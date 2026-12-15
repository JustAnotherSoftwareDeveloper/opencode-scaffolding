# CLI Contract

Thin `cleye` adapter rules, Bun `--` argument handling, stdout/stderr purity, generic
exit codes, unit-testable `if (import.meta.main)` wiring, and a verified multi-file
`remark` capability + thin CLI example for `scripts/node/`.

## Thin `cleye` Adapter Rules

Keep one small file per CLI under `src/cli/<kebab-name>.ts` (target ≤ 80–120 lines):

- **Named import:** Always write `import { cli } from "cleye"` (never a default import).
- **Bun leading-`--` stripping workaround:** When invoked via
  `bun run script.ts -- -leading-dash.md`, Bun consumes the first `--` itself. Always
  pass `userArgv` explicitly into `cli(..., undefined, userArgv)` and inspect only
  arguments before `--` when detecting mode flags:
  ```ts
  const endOfFlags = userArgv.indexOf("--");
  const optionArgv = endOfFlags === -1 ? userArgv : userArgv.slice(0, endOfFlags);
  ```
- **NUL-separated path streams (`--paths-from`):** Read the file as UTF-8, split on
  `"\0"`, reject empty streams, and validate every path fail-closed.
- **Import from capability facades:** Import from `../lib/<capability>/index.ts` and
  `../lib/shared/index.ts`, not from private internal submodules.

## Stdout Purity And Generic Exit Codes

- **Stdout:** Emit only the machine-readable payload
  (`process.stdout.write(`${JSON.stringify(payload)}\n`)`). Never mix logs, banners, or
  stack traces into stdout.
- **Stderr:** Send all warnings, `--verbose` diagnostics, and `Error: <detail>` lines to
  stderr.
- **Generic exit codes (from `src/lib/shared/`):**
  - `0` (`OK`) — Success; primary payload written to stdout (and `--help`).
  - `1` (`RUNTIME_ERROR`) — Runtime failure, validation rule failure, or unreadable input.
  - `2` (`USAGE_ERROR`) — Invalid flags, missing required arguments, or malformed usage.
  - `3` (`ENV_ERROR`) — Environment/tooling setup failure.

## Keeping Adapters Clean For 100% Unit Coverage

Bun's unit coverage gate measures both `src/lib/` and `src/cli/`. Keep every CLI adapter
directly unit-testable without spawning a subprocess:

- Export a pure runner function `run<Name>(userArgv, io)` that parses `userArgv`, calls
  `src/lib/<capability>/index.ts`, writes to injectable `io.stdout` / `io.stderr`, and
  returns the numeric exit code.
- Guard process startup behind `if (import.meta.main)` at the bottom of the file so
  importing `src/cli/<name>.ts` in unit tests never executes `process.exit()`.

## Verified Capability Package + Thin CLI Example

Types (`src/lib/markdown-outline/types.ts`):

```ts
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
```

Core extraction (`src/lib/markdown-outline/extract.ts`):

```ts
import { readFileSync } from "node:fs";
import { remark } from "remark";
import { visit } from "unist-util-visit";
import { type HeadingEntry, OutlineInputError } from "./types.ts";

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

Public capability facade (`src/lib/markdown-outline/index.ts`):

```ts
export { extractHeadings, extractHeadingsFromFile } from "./extract.ts";
export { type HeadingEntry, OutlineInputError } from "./types.ts";
```

Thin unit-testable `cleye` adapter (`src/cli/heading-outline.ts`):

```ts
import { resolve } from "node:path";
import { cli } from "cleye";
import {
  OutlineInputError,
  extractHeadingsFromFile,
} from "../lib/markdown-outline/index.ts";

export interface CliIo {
  stdout: (chunk: string) => void;
  stderr: (chunk: string) => void;
}

const defaultIo: CliIo = {
  stdout: (chunk) => {
    process.stdout.write(chunk);
  },
  stderr: (chunk) => {
    process.stderr.write(chunk);
  },
};

export const ExitCode = {
  OK: 0,
  RUNTIME_ERROR: 1,
  USAGE_ERROR: 2,
} as const;

export function runHeadingOutline(
  userArgv: string[],
  io: CliIo = defaultIo,
): number {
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
    userArgv,
  );

  const rawPath = argv._.markdownFile;
  if (!rawPath) {
    io.stderr("Error: missing required argument <markdown-file>\n");
    return ExitCode.USAGE_ERROR;
  }

  const resolvedPath = resolve(rawPath);
  if (argv.flags.verbose) {
    io.stderr(`Reading: ${resolvedPath}\n`);
  }

  try {
    const headings = extractHeadingsFromFile(resolvedPath);
    io.stdout(`${JSON.stringify({ path: resolvedPath, headings })}\n`);
    return ExitCode.OK;
  } catch (err: unknown) {
    if (err instanceof OutlineInputError) {
      io.stderr(`Error: ${err.message}\n`);
      return ExitCode.RUNTIME_ERROR;
    }
    const detail = err instanceof Error ? err.message : String(err);
    io.stderr(`Error: unexpected failure: ${detail}\n`);
    return ExitCode.RUNTIME_ERROR;
  }
}

if (import.meta.main) {
  process.exit(runHeadingOutline(process.argv.slice(2)));
}
```
