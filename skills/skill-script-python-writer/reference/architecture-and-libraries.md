# Architecture And Libraries

Centralized `scripts/python/` package architecture, shared-by-default capability design,
small-file hygiene, automation-safety patterns, and workspace toolchain contracts.

For general Python naming, imports, docstrings, annotations, and control flow, load
`python-source-style-guide` and consult
`python-source-style-guide -> reference/python-source-style-guide.md`. For general
checker and importability mechanics, load `python-project-reference` and consult
`python-project-reference -> reference/quality-scope-and-check-effects.md`.

## Centralized `src/{lib,cli}` Layout

All executable Python helper scripts live exclusively under centralized `scripts/python/`
(never inside `skills/<name>/`). Hatchling packages `packages = ["src/cli", "src/lib"]`,
so every new capability package under `src/lib/` is immediately importable without
editing build tables:

```text
scripts/python/
  pyproject.toml              # uv + hatchling ([project.scripts], packages = src/cli, src/lib)
  ruff.toml                   # py312, 80-char E501, Google docstrings + D400 (src + tests)
  pyrightconfig.json          # standard mode over src and tests
  src/
    cli/                      # one thin registered Click adapter file per CLI (<= ~80-120 lines)
      <snake_name>.py
    lib/                      # expansive, shared-by-default capability library layer
      __init__.py
      shared/                 # domain-neutral primitives reused across capabilities
        __init__.py           # explicit __all__ public facade
        files.py              # atomic writes, O_EXCL creation, path containment
        schema.py             # repo-relative Path(__file__) schema load + validation
        git.py                # git root / porcelain helpers
        output.py             # canonical JSON/text formatters
      <capability>/           # reusable domain capability package (NOT 1:1 per CLI)
        __init__.py           # explicit __all__ public facade
        models.py             # small single-responsibility module (~50-250 lines)
        parser.py
        validate.py
        render.py
  tests/
    conftest.py               # sys.path injection, mandatory unit/integration hook, fixtures
    test_<capability>_*.py    # unit tests mirroring capability submodules
    test_<cli>_cli.py         # Click CliRunner / subprocess integration tests
```

## Shared-By-Default Library Design

Design `src/lib/` as an expansive, reusable internal library rather than isolated
per-command scripts:

- **Organize by capability, never 1:1 by CLI name:** Multiple CLIs should compose the
  same capability packages (for example, packet initialization, validation, rendering,
  and plan auditing share one `task_packets` / `schemas` layer instead of duplicating
  models and validators). Never create `src/lib/<cli_name>/core.py` by reflex.
- **Public facade in `src/lib/<capability>/__init__.py`:** Re-export the capability's
  stable public functions, dataclasses, and domain exceptions in `__init__.py` with an
  explicit `__all__`. CLIs (`src/cli/`) and sibling capability packages import from
  `lib.<capability>` rather than reaching into private submodules.
- **Workspace-wide primitives in `src/lib/shared/`:** Place a helper in `src/lib/shared/`
  when it is domain-neutral and reused across multiple capabilities (or enforces a
  workspace-wide safety invariant such as atomic writes, path containment, or schema
  loading). Keep `src/lib/shared/__init__.py` clean with explicit `__all__`; never
  register a `src/lib/` module in `[project.scripts]` and never maintain manual consumer
  lists in docstrings (they drift; rely on imports and grep).
- **Pure, CLI-free library boundary:** Keep `src/lib/` free of `click.echo()`,
  `click.Context`, and `SystemExit`. Raise small, explicit domain exceptions
  (`InvalidInputError`, `ValidationFailureError`, `EnvironmentSetupError`) and translate
  them at the single `src/cli/` boundary.

## Small-File Hygiene

Large monolithic script files are a design smell and make 100% unit testing painful.
Enforce tight, cohesive file boundaries:

- **Thin CLI adapters (`src/cli/<snake_name>.py`):** Target **≤ 80–120 lines**. Parse
  arguments, invoke `lib.<capability>` entry points, write formatted stdout/stderr, and
  map exceptions to exit codes — zero business logic.
- **Focused capability modules (`src/lib/<capability>/*.py`):** Target **~50–250 lines**
  per file with one clear concern (`models.py`, `parser.py`, `rules.py`, `validate.py`,
  `render.py`, `io.py`). Treat **~300 lines** as a soft split trigger before a file grows
  into a monolith; never ship 500–1,000+ line script files.
- **Tiny single-file exception:** A genuinely small single-concern helper (< ~150 lines)
  may live as `src/lib/<capability>.py` initially; promote it to
  `src/lib/<capability>/__init__.py` + focused submodules as soon as it gains a second
  concern.
- **Mirrored test modules:** Split tests cleanly per capability module
  (`tests/test_<capability>_parser.py`, `tests/test_<capability>_rules.py`) rather than
  appending everything into a single oversized test file.

## Deterministic And Automation-Safe Patterns

Skill scripts run non-interactively under automated workers. Engineer every capability
for repeatability and fail-closed safety:

### Stable Ordering And Canonical Serialization

Never depend on `Path.iterdir()`, `rglob()`, `os.listdir()`, or `set` iteration order.
Always sort explicitly before emitting output or traversing trees:

```python
paths = sorted(root.rglob("*.md"), key=lambda p: p.as_posix())
```

Use explicit `encoding="utf-8"` and `\n` newlines on every read and write. Pass
`sort_keys=True` to `json.dumps()` whenever byte-identical output matters across runs.

### Atomic File Writes And No-Overwrite Creation

When updating durable state, write to a sibling temp file in the **same destination
directory** and atomically swap with `os.replace()`:

```python
import os
import tempfile
from pathlib import Path


def atomic_write_text(dest: Path, content: str) -> None:
    """Atomically write UTF-8 text to *dest*."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".tmp-")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
```

When creating an immutable artifact (`.tasks/`, `.plans/`, `.audit/`), prevent clobbering
with `os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)` or a collision-checked
publish helper.

### Path Containment And Repo-Relative Resolution

Validate caller-supplied paths constrained to a root with `Path.is_relative_to()` after
resolving both endpoints — never `str(p).startswith(...)`, which falsely accepts
`/repo-other` as inside `/repo`:

```python
def contain_path(root: Path, candidate: Path) -> Path:
    """Resolve *candidate* and reject escapes outside *root*."""
    resolved_root = root.resolve()
    resolved = (
        candidate if candidate.is_absolute() else resolved_root / candidate
    ).resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"Path escapes root {resolved_root}: {candidate}")
    return resolved
```

Resolve repository-owned assets (such as `schemas/*.json`) relative to `Path(__file__)`
with an optional explicit root override for tests — never hardcode
`Path.home() / ".config" / "opencode"`, which breaks worktrees, clones, and CI checkouts.

### Safe External Command Wrapping (Why Python Replaces Bash)

When a script invokes `git`, `jq`, `shellcheck`, or another CLI, wrap it in Python using
an explicit argv list rather than writing a Bash script:

```python
import subprocess
from pathlib import Path


def run_git_status(repo_root: Path) -> str:
    """Return porcelain git status or raise RuntimeError on failure."""
    proc = subprocess.run(
        ["git", "status", "--porcelain=v1", "--"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit code {proc.returncode}"
        raise RuntimeError(f"git status failed: {detail}")
    return proc.stdout
```

Never pass `shell=True`. Pass `--` before user-controlled path arguments, set an explicit
`cwd` and `timeout`, and capture `stderr` for clean diagnostics.

## Workspace Toolchain Contracts

- **`pyproject.toml`:** `requires-python = ">=3.12"`, runtime dependencies `PyYAML`,
  `click`, `jsonschema`; hatchling `packages = ["src/cli", "src/lib"]`. Register every
  CLI as `<kebab-name> = "cli.<snake_name>:main"` under `[project.scripts]` and run
  `uv sync --project scripts/python` after manifest edits.
- **`ruff.toml`:** `target-version = "py312"`, `line-length = 80`, active `E501`
  (`max-line-length = 80`), rules `E, F, I, N, W, UP, B, SIM, ARG, D, D400` with Google
  docstring convention over both `src` and `tests`. Start public/module docstrings with a
  concise one-line summary ≤ 80 chars ending in a period (`D400`).
- **`pyrightconfig.json`:** `typeCheckingMode = "standard"`, `include = ["src", "tests"]`.
  Annotate all function signatures in both source and tests; use `object` rather than
  `Any` for untrusted payloads and narrow explicitly.
