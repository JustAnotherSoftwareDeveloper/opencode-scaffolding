# CLI Architecture

Design enterprise TypeScript CLIs aligned with `clig.dev`: thin, unit-testable adapters in
`src/cli/`, pure domain logic in `src/lib/`, clean Unix stream semantics, and deterministic
exit codes.

## Thin Adapter Pattern And `if (import.meta.main)`

Keep each command file under `src/cli/<name>.ts` ≤ 80–120 lines. Export a pure `run*()`
function accepting `argv` and injectable `CliIo` (`stdout`, `stderr`, `stdin`, `env`,
`isTTY`) so unit tests exercise every flag, output format, and error path without spawning
a subprocess:

```ts
#!/usr/bin/env bun
import { cli } from "cleye";
import { InvoiceNotFoundError, exportInvoices } from "../lib/billing/index.ts";

export const ExitCode = {
  Ok: 0,
  RuntimeError: 1,
  UsageError: 2,
  NotFound: 3,
} as const;

export interface CliIo {
  readonly stdout: (chunk: string) => void;
  readonly stderr: (chunk: string) => void;
  readonly isStdoutTty: boolean;
}

export async function runExportCli(argv: string[], io: CliIo): Promise<number> {
  const parsed = cli(
    {
      name: "export-invoices",
      flags: {
        format: { type: String, alias: "f", default: "json" },
        since: { type: String },
      },
    },
    undefined,
    argv,
  );

  try {
    const result = await exportInvoices({ since: parsed.flags.since });
    io.stdout(`${JSON.stringify(result)}\n`);
    return ExitCode.Ok;
  } catch (err: unknown) {
    if (err instanceof InvoiceNotFoundError) {
      io.stderr(`Error: ${err.message}\n`);
      return ExitCode.NotFound;
    }
    const msg = err instanceof Error ? err.message : String(err);
    io.stderr(`Error: ${msg}\n`);
    return ExitCode.RuntimeError;
  }
}

if (import.meta.main) {
  process.stdout.on("error", (err: NodeJS.ErrnoException) => {
    if (err.code === "EPIPE") process.exit(0);
    throw err;
  });
  process.exitCode = await runExportCli(process.argv.slice(2), {
    stdout: (s) => process.stdout.write(s),
    stderr: (s) => process.stderr.write(s),
    isStdoutTty: Boolean(process.stdout.isTTY),
  });
}
```

## Choosing A Parser Library

- **`node:util` `parseArgs`:** Zero dependencies, built into both Node 22/24 and Bun; ideal
  for simple single-command CLIs with `strict: true` and `allowPositionals`.
- **`cleye`:** Lightweight, strongly typed flags/commands with clean TypeScript inference;
  always import via `import { cli } from "cleye"` and forward `process.argv.slice(2)`
  explicitly because `bun run script.ts -- -flag` strips the first `--`.
- **`commander` / `citty`:** Best for large multi-level subcommand trees (`mycli org users
  invite`) with generated help text and shell completions.

## Stream Purity, `process.exitCode`, And `EPIPE`

- **`stdout` is for primary data; `stderr` is for diagnostics, progress, and errors:**
  When `--output json` (or `--json`) is active, emit strictly valid JSON (or NDJSON) to
  `stdout` so `mycli list --json | jq ...` never breaks on banners or warnings.
- **Set `process.exitCode`, avoid `process.exit()`:** Calling `process.exit()` aborts the
  process immediately and can truncate buffered chunks on redirected/piped `stdout` or
  `stderr`. Let the event loop drain naturally after closing handles.
- **Handle `EPIPE` on `process.stdout`:** When a user pipes output to `head -n 5`, the
  downstream reader closes early and Node/Bun emits an `EPIPE` stream error. Catch
  `err.code === "EPIPE"` on `process.stdout` and terminate cleanly with exit code `0`.

## `clig.dev` Ergonomics And Configuration Precedence

- **4-tier config precedence (highest to lowest):** CLI flags → environment variables →
  project/user config file → safe defaults. Never accept secrets via CLI flags (visible
  in `ps aux` and shell history); read them from env vars, stdin, or secret files.
- **Color and TTY discipline:** Check `process.stdout.isTTY` and `process.stderr.isTTY`
  independently (piping stdout must not break stderr prompts, and vice versa). Honor
  `NO_COLOR` (any non-empty value disables ANSI escapes), `TERM=dumb`, and explicit
  `--no-color` / `--color`.
- **Non-interactive support:** Never hang waiting for interactive prompts when
  `!process.stdin.isTTY` or `CI=true`; require explicit `--yes` / `--non-interactive`
  flags and fail fast with exit code `2` if required input is missing.
- **Graceful `SIGINT`/`SIGTERM`:** Wire an `AbortController` to `SIGINT`/`SIGTERM` so
  in-flight HTTP/file work cancels cleanly and exits with `130` (`SIGINT`) / `143`
  (`SIGTERM`) without leaving partial files.

## Distributing Standalone Binaries (`bun build --compile`)

Bun compiles a TypeScript CLI into a self-contained native executable requiring no
pre-installed Bun or Node runtime on the target host:

```bash
bun build --compile --minify --sourcemap=external ./src/cli/mycli.ts --outfile ./dist/mycli
```

Ship external sourcemaps separately (not embedded) for production stack traces, and test
the compiled binary directly in CI alongside unit tests.
