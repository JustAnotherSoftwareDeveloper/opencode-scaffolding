# Architecture And Libraries

OpenCode `scripts/python/` workspace deltas extending `python-architecture-guide`,
`python-style-guide`, and `python-tooling-guide`.

For general Python module structure, data modeling, typing, docstrings, and comments,
consult `python-style-guide -> reference/module-structure-and-exports.md`,
`python-style-guide -> reference/data-modeling-and-enums.md`, and
`python-style-guide -> reference/docstrings-and-comments.md`. For Ruff, Pyright, and
Hatchling packaging mechanics, consult
`python-tooling-guide -> reference/ruff-and-formatting.md`,
`python-tooling-guide -> reference/type-checkers-and-security-scanners.md`, and
`python-tooling-guide -> reference/builds-and-packaging.md`.

## Centralized `src/{lib,cli}` Layout (Zero `shared/` Grab-Bag)

All executable Python helper scripts live exclusively under centralized `scripts/python/`
(never inside `skills/<name>/`). Hatchling packages `packages = ["src/cli", "src/lib"]`,
so every package under `src/lib/` installs and enters coverage automatically:

```text
scripts/python/
  pyproject.toml                # uv + hatchling, strict pytest, branch coverage
  ruff.toml                     # standalone 88-char house enterprise ruleset
  pyrightconfig.json            # strict mode over src and tests
  src/
    cli/                        # thin Click adapters (<= ~80-120 lines/file)
      __init__.py
      runtime.py                # ExitCode(IntEnum), error/JSON output, CLI wrapper
      <snake_name>.py           # one registered adapter per CLI entry point
    lib/                        # pure, CLI-free, typed capability packages
      __init__.py               # attaches logging.NullHandler() only
      py.typed                  # PEP 561 typed-package marker
      errors.py                 # root OpenCodeScriptError taxonomy
      fs/                       # [Layer 0] safe filesystem I/O, containment, Clock
      markdown/                 # [Layer 0] pure str->data frontmatter & Markdown engine
      json_schema/              # [Layer 0] Draft-07 & Draft-2020-12 validation engine
      <capability>/             # [Layers 1-3] cohesive domain capability packages
        __init__.py             # explicit PEP 561 `as` re-exports + __all__
        errors.py               # capability exception hierarchy
        models.py               # frozen slotted dataclasses, StrEnum, NewType
        ...                     # focused single-responsibility modules (~50-250L)
  tests/
    conftest.py                 # marker enforcement + shared Click runner fixture
    fakes/                      # verified in-memory fakes for Protocol ports
    helpers/                    # shared test builders (registered for assert rewrite)
    unit/                       # fast hermetic unit tests mirroring src/lib & src/cli
    contract/                   # schema, architecture-boundary, and fake-vs-real tests
    integration/                # Click CliRunner, entry-point, and workflow tests
```

## Acyclic Capability Boundaries

Replace legacy `src/lib/shared/` catch-all buckets with named foundational packages and
strict inward dependency tiers:

- **Layer 0 (Foundational Technical Capabilities):** Cohesive, domain-neutral packages
  with zero domain knowledge — `lib.errors` (root exception base), `lib.fs` (path
  containment, UTF-8/size-checked reads, atomic writes, `Clock` protocol), `lib.markdown`
  (pure `str -> data` frontmatter and Markdown scanning with zero filesystem I/O), and
  `lib.json_schema` (generic schema loading and cached Draft-07/Draft-2020-12 checks).
- **Layers 1–3 (Domain Capabilities):** Cohesive domain packages (`skill_metadata`,
  `task_packets`, `skill_catalog`, `skill_validator`, `plan_audit`) composed strictly
  downward without circular imports. Never mirror CLIs 1:1 into isolated silos.
- **Layer 4 (`src/cli/`):** Thin Click entry points plus `src/cli/runtime.py` owning
  `ExitCode`, `Error:` formatting, and JSON stdout serialization. `src/lib/` never
  imports `click`, `cli.*`, `SystemExit`, or `print()`.
- **Facade-only cross-package imports:** Every cross-package import targets the owning
  package's `__init__.py` facade (`from lib.fs import atomic_write_text`), never a
  private submodule (`from lib.fs.io import ...`). Export every public symbol in
  `__init__.py` with explicit PEP 561 `as` aliases and `__all__`.
- **No grab-bag directories:** Do not create `shared/`, `utils/`, `helpers/`, or
  `common/` packages under `src/lib/`. Mechanical AST boundary tests and Ruff `TID251`
  enforce these rules.

## Deterministic And Automation-Safe Invariants

Skill scripts execute non-interactively under automated agents and CI gates:

- **Deterministic ordering and encoding:** Explicitly sort every directory traversal and
  set before emission (`sorted(paths, key=lambda p: p.as_posix())`). Always specify
  `encoding="utf-8"` and `newline="\n"`; use `sort_keys=True` on canonical JSON digests.
- **Atomic writes and exclusive artifact creation:** Use `lib.fs.atomic_write_text` /
  `atomic_write_bytes` (same-directory temp file + `os.replace`, unlinking on
  `BaseException`) for durable updates, and `lib.fs.create_exclusive_text` (`O_EXCL`)
  for immutable `.tasks/`, `.plans/`, and `.audit/` artifacts.
- **Path containment and packaged assets:** Validate caller-supplied paths with
  `lib.fs.contain_path` / `is_within` (resolving both endpoints and catching both
  `OSError` and `RuntimeError` for symlink loops). Load packaged assets (such as
  `skill-selection.schema.json`) via `importlib.resources.files(...)` rather than
  fragile `Path(__file__).parents[...]` chains; allow an explicit root override for
  repository-root schemas (`schemas/*.schema.json`).
- **Safe external command wrapping:** Never use `shell=True`. Pass explicit argv lists,
  `--` before caller paths, explicit `cwd` and `timeout`, and capture `stderr`.

## Workspace Toolchain Contracts

`scripts/python/` adopts the full enterprise Python toolchain directly from
`python-tooling-guide`:

- **`pyproject.toml`:** `requires-python = ">=3.12"`, Hatchling `packages = ["src/cli",
  "src/lib"]`, runtime deps `PyYAML`, `click`, `jsonschema`, `pydantic`, registered
  console scripts under `[project.scripts]`, strict pytest options
  (`--import-mode=importlib`, `strict_markers`, `strict_config`, `xfail_strict`,
  `filterwarnings = ["error"]`), and branch coverage (`branch = true`, `exclude_also`,
  `fail_under = 100`).
- **`ruff.toml`:** Standalone 88-character enterprise ruleset matching
  `python-tooling-guide -> reference/ruff-and-formatting.md` (Google docstrings with
  `D400`, `D401`, `D404`, `TC` with `pydantic.BaseModel` runtime evaluation, `TID251`
  banning `lib.shared`, `yaml.load`, and `pkg_resources`, plus `RUF100`).
- **`pyrightconfig.json`:** `typeCheckingMode = "strict"`,
  `reportUnnecessaryTypeIgnoreComment = "error"`, `include = ["src", "tests"]`, paired
  with `src/lib/py.typed`.
