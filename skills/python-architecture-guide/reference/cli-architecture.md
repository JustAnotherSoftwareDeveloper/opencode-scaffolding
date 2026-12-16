# CLI Architecture

Design enterprise Python CLIs following the **Command Line Interface Guidelines (`clig.dev`)**
with Click or Typer: human-friendly at an interactive terminal, strictly machine-parsable
in pipes and CI/CD, and decoupled from business logic.

## Thin CLI Adapter Over `src/lib/<capability>/`

Keep every command file under `src/cli/` thin (≤ ~80–120 lines) with zero business logic.
Command handlers parse flags, load config, invoke `src/lib/<capability>` entry points,
format output, and map domain exceptions to exit codes. Always include `__main__.py`
(`python -m my_cli`) and register console scripts under `[project.scripts]` in
`pyproject.toml`.

## Standard Streams (`stdout` vs. `stderr`) And `--output json`

- **`stdout`:** Strictly reserved for primary command output and machine-readable payloads
  (`--output json` / `--json`). Never write logs, progress spinners, banners, or warnings
  to `stdout` — doing so corrupts `my-cli list --json | jq ...`.
- **`stderr`:** Reserved for human diagnostics, progress bars, prompts, warnings, and
  error messages. Do not spam raw `INFO`/`DEBUG` log levels onto `stderr` unless the user
  explicitly passes `--verbose` / `-v`.

## Predictable Exit Codes (`ExitCode(IntEnum)`)

Treat exit codes as a stable shell/CI API. Map domain exceptions centrally so users never
see raw Python tracebacks unless `--debug` / `--verbose` is set:

```python
from enum import IntEnum


class ExitCode(IntEnum):
    SUCCESS = 0
    GENERAL_ERROR = 1
    USAGE_OR_CONFIG_ERROR = 2
    AUTH_ERROR = 3
    NOT_FOUND = 4
    CONFLICT = 5
    INTERRUPTED = 130  # 128 + SIGINT(2)
```

## `NO_COLOR`, `TERM=dumb`, And Independent TTY Detection

Follow `clig.dev` and `no-color.org` rules precisely:

- **Disable ANSI color** whenever **any** of these hold:
  - `NO_COLOR` is present in `os.environ` **and non-empty** (`bool(os.environ.get("NO_COLOR"))`).
  - `os.environ.get("TERM") == "dumb"`.
  - The user passed `--no-color`.
  - The target stream is not an interactive terminal (`not stream.isatty()`).
- **Check `stdout` and `stderr` independently:** If `stdout` is piped (`my-cli run | jq`),
  `stdout` gets plain JSON while `stderr` can still render colored status or progress if
  `stderr.isatty()` is true.
- **Never mandate interactivity:** Scripts and CI hang forever on mandatory `y/n` prompts.
  Always provide non-interactive flags (`--yes` / `--force` / explicit arguments) and fail
  fast with an actionable message if input is needed while `not sys.stdin.isatty()`.
- **Support `-` for stdin/stdout** on file-processing commands so CLIs compose cleanly in
  Unix pipelines.

```python
import json
import os
import sys
from dataclasses import dataclass
from rich.console import Console


@dataclass(frozen=True, slots=True)
class CliRuntime:
    output_format: str
    verbose: bool
    out: Console
    err: Console


def build_runtime(*, output_format: str, verbose: bool, no_color: bool) -> CliRuntime:
    env_no_color = bool(os.environ.get("NO_COLOR")) or os.environ.get("TERM") == "dumb"
    disable_color = no_color or env_no_color
    return CliRuntime(
        output_format=output_format,
        verbose=verbose,
        out=Console(no_color=disable_color or not sys.stdout.isatty()),
        err=Console(stderr=True, no_color=disable_color or not sys.stderr.isatty()),
    )


def emit_result(runtime: CliRuntime, payload: dict[str, object], human_text: str) -> None:
    if runtime.output_format == "json":
        sys.stdout.write(json.dumps(payload, sort_keys=True) + "\n")
    else:
        runtime.out.print(human_text)
```

## Four-Tier Configuration Precedence

Evaluate settings in strict descending precedence:

1. **CLI flags** (`--timeout 10`, highest precedence)
2. **Environment variables** (`MYCLI_TIMEOUT=10`)
3. **Config file** (`$XDG_CONFIG_HOME/mycli/config.toml` or `~/.config/mycli/config.toml`,
   parsed with `tomllib.load` in `"rb"` mode)
4. **Hardcoded defaults** (lowest precedence)

## Help Ergonomics, Actionable Errors, And Signal Handling

- **Example-first `--help` / `-h`:** Support both `-h` and `--help` on every command and
  subcommand, leading with 2–3 concrete copy-pasteable invocation examples and exiting `0`.
- **Actionable error messages:** State *what* failed, *why*, and *how to fix it* (e.g.,
  *"Config file not found at /path/config.toml. Run 'mycli init' or pass --config PATH."*).
- **Graceful `SIGINT` / `SIGTERM`:** Register clean signal handlers or `try`/`except
  KeyboardInterrupt` in the CLI entrypoint to release temp files/locks, restore terminal
  cursor state, print a short cancellation note to `stderr`, and exit with
  `ExitCode.INTERRUPTED` (`130`).
