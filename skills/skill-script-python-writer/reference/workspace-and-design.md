# Workspace And Design

Engineering conventions and automation-safety patterns for deterministic Python scripts
under `scripts/python/`.

## Script-Root Resolution And Layout

`scripts/python/src/lib/resolve_script_root/core.py` resolves the Python scripts root in
this exact order:

1. Non-empty `OPENCODE_SCRIPTS_PYTHON` environment variable.
2. Project-local `<project-root>/opencode/scripts/python` when that directory exists.
3. Global fallback `~/.config/opencode/scripts/python`.

Keep one thin CLI adapter directory (`src/cli/`) and one internal library root
(`src/lib/`):

```text
scripts/python/
  pyproject.toml          # uv + hatchling ([project.scripts], packages = src/cli, src/lib)
  ruff.toml               # py312, 80-char E501, Google docstrings + D400
  pyrightconfig.json      # standard mode over src and tests
  src/
    cli/<snake_name>.py   # thin Click CLI adapter
    lib/<domain>/         # cohesive feature/domain package (or single <domain>.py if small)
      __init__.py
      core.py
    lib/shared/           # small domain-neutral primitives reused across domains
  tests/
    conftest.py           # sys.path injection, unit/integration hook, shared fixtures
    test_<domain>.py      # unit tests for lib/ and direct CLI callbacks
    test_<name>_cli.py    # Click CliRunner / subprocess integration tests
```

### Cohesive Sizing Rule

Size structure to complexity:

- Organize `src/lib/` by cohesive capability or domain, not one package per CLI command.
- A 40-line single-purpose helper can live in `src/lib/<domain>.py` instead of a
  multi-file package.
- Check existing `src/lib/` packages before adding new code; extend the canonical
  implementation rather than copying logic.
- Preserve existing package and module names unless the task specifically refactors them.

## Real `src/lib/shared/` Inventory

Reuse these checked-in primitives before writing new ones:

- **`lib.shared.files`** — `resolve_path(path_str: str, base: Path | None = None) -> Path`,
  `read_text(path: Path, encoding: str = "utf-8") -> str`,
  `write_text(path: Path, content: str, encoding: str = "utf-8") -> None`.
- **`lib.shared.git`** — `find_git_root(start: Path | None = None) -> Path | None`.
- **`lib.shared.output`** — `format_json(data: object, *, indent: int = 2, sort_keys: bool = False, default: Any = str) -> str`,
  `format_text_result(data: Mapping[str, object], *, separator: str = ": ") -> str`,
  `format_error(message: str) -> str`.
- **`lib.shared.schema`** — `validate_required_keys(data, required) -> list[str]`,
  `validate_type(data, schema) -> list[str]`,
  `validate_json_schema(instance, schema) -> list[str]` (fails closed if `jsonschema`
  is unavailable).

Placement discipline for `src/lib/shared/`:

- Add a module only when the helper is small, domain-neutral, and reused across
  distinct domains.
- Never register a `src/lib/shared/` module in `[project.scripts]`.
- Do not maintain manual consumer lists in docstrings (they drift quickly; rely on
  imports and grep).

## Deterministic And Automation-Safe Patterns

Skill scripts are invoked by automated workers with no interactive TTY. Engineer every
script for repeatability and fail-closed safety:

### Stable Ordering And Canonical Serialization

Never depend on `Path.iterdir()`, `rglob()`, `os.listdir()`, or `set` iteration order.
Always sort explicitly before emitting output or traversing trees:

```python
paths = sorted(root.rglob("*.md"), key=lambda p: p.as_posix())
```

Normalize line endings (`\n`) and encoding (`encoding="utf-8"`) explicitly on every file
read and write. Pass `sort_keys=True` to `json.dumps()` when byte-identical output
matters across runs.

### Atomic File Writes And No-Overwrite Creation

When updating a durable file, write to a temp file in the **same destination directory**
and atomically swap with `os.replace()` so interrupted runs never leave truncated state:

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

When an artifact must never overwrite an existing file (like `.tasks/`, `.plans/`, or
`.audit/` outputs), create it exclusively with `os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)` or publish via a collision-checked rename.

### Path Containment And Symlink Boundaries

When accepting caller-supplied paths constrained to a workspace root, resolve both paths
and use `Path.is_relative_to()` — never string prefix checks (`str(p).startswith(...)`),
which falsely accept `/repo-other` as inside `/repo`:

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

### Safe External Command Wrapping (Why Python Replaces Bash)

When a script needs `git`, `jq`, `shellcheck`, or another CLI, wrap it in Python with an
explicit argv list rather than writing a Bash script:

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

Never pass `shell=True`. Pass `--` before user-controlled path arguments, set an
explicit `cwd` and `timeout`, and capture `stderr` for clean diagnostics.

### Domain Exception Hierarchy

Keep `src/lib/` free of `click.echo()` and `SystemExit`. Raise small, explicit domain
exceptions (`InvalidInputError`, `ValidationFailureError`, `EnvironmentError`) and map
them at the single `src/cli/` boundary.

## Toolchain Configuration Contracts

- **`pyproject.toml`:** `requires-python = ">=3.12"`, runtime dependencies `PyYAML`,
  `click`, `jsonschema`; hatchling builds `packages = ["src/cli", "src/lib"]`. Register
  CLIs as `<kebab-name> = "cli.<snake_name>:main"` under `[project.scripts]` and run
  `uv sync --project scripts/python` after edits.
- **`ruff.toml`:** `target-version = "py312"`, `line-length = 80`, active `E501`
  (`max-line-length = 80`), selected rules `E, F, I, N, W, UP, B, SIM, ARG, D, D400`
  with Google docstring convention. Start every public/module docstring with a concise
  one-line summary ≤ 80 chars ending in a period (`D400`); add `Args:`/`Returns:`/
  `Raises:` only when they clarify non-obvious contracts.
- **`pyrightconfig.json`:** `typeCheckingMode = "standard"`, `include = ["src", "tests"]`.
  Annotate all function parameters and return types using Python 3.12 native syntax
  (`list[str]`, `dict[str, object]`, `Path | None`, `collections.abc.Mapping`). Use
  `object` rather than `Any` for unknown payloads and narrow explicitly.
