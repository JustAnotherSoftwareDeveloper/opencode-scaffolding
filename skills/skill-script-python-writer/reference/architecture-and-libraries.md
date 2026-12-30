# Architecture And Libraries

OpenCode `scripts/python/` workspace deltas. Load only the 1–2 guides matching your
active slice:

- Layout and seams: `python-architecture-guide -> reference/project-layout-and-composition.md`
- Module facades, models, and docstrings: `python-style-guide -> reference/module-structure-and-exports.md`,
  `python-style-guide -> reference/data-modeling-and-enums.md`, and
  `python-style-guide -> reference/docstrings-and-comments.md`
- Ruff, Pyright, and packaging: `python-tooling-guide -> reference/ruff-and-formatting.md`,
  `python-tooling-guide -> reference/type-checkers-and-security-scanners.md`, and
  `python-tooling-guide -> reference/builds-and-packaging.md`

## Centralized `src/{lib,cli}` Layout

Hatchling packages `packages = ["src/cli", "src/lib"]` (`requires-python = ">=3.12"`),
so every package under `src/lib/` installs and enters coverage automatically:

```text
scripts/python/
  pyproject.toml                # uv + hatchling, strict pytest, branch coverage
  ruff.toml                     # standalone 88-char ruleset (TID251 bans lib.shared)
  pyrightconfig.json            # strict mode over src and tests
  src/
    cli/                        # thin Click adapters + shared transport
      __init__.py
      runtime.py                # CONTEXT_SETTINGS, ExitCode, OutputFormat, helpers
      <snake_name>.py           # one registered adapter per CLI entry point
    lib/                        # pure, CLI-free, typed capability packages
      __init__.py               # logging.NullHandler() only
      py.typed                  # PEP 561 typed-package marker
      errors.py                 # [Layer 0] root OpenCodeScriptError taxonomy
      fs/                       # [Layer 0] safe I/O, containment, Clock protocol
      markdown/                 # [Layer 0] pure str->data frontmatter/Markdown scan
      json_schema/              # [Layer 0] Draft-07 & Draft-2020-12 validation
      <capability>/             # [Layers 1-3] cohesive domain packages
        __init__.py             # explicit PEP 484 `as` re-exports + __all__
        ...                     # focused modules (~50-250 lines)
  tests/
    conftest.py                 # single-marker enforcement + CliRunner fixture
    fakes/                      # verified in-memory Protocol fakes
    helpers/                    # shared builders (assert-rewritten)
    unit/                       # hermetic tests mirroring src/lib and src/cli
    contract/                   # schema, import-boundary, and protocol checks
    integration/                # CliRunner, console-script, and workflow tests
```

## Acyclic Layer 0–4 Rules

- **Layer 0 (Foundational):** Domain-neutral module `lib.errors` and packages
  `lib.fs`, `lib.markdown`, and `lib.json_schema` with zero domain knowledge.
- **Layers 1–3 (Domain):** Cohesive packages (`skill_metadata`, `task_packets`,
  `skill_catalog`, `skill_validator`, `plan_audit`) composed strictly downward without
  cycles. Never mirror CLIs 1:1 into isolated silos.
- **Layer 4 (`src/cli/`):** Thin Click entry points plus `src/cli/runtime.py`. Keep
  `src/lib/` free of `click`, `cli.*`, `SystemExit`, and `print()`.
- **Facade-only cross-package imports:** Import from `lib.<capability>` (never private
  submodules) and export public symbols via PEP 484 explicit `as` aliases and `__all__`.
- **No grab-bag packages:** Omit `shared/`, `utils/`, `helpers/`, and `common/` under
  `src/lib/`. `tests/contract/test_architecture_boundaries.py` enforces the full
  Layer 0–4 and banned-package matrix; Ruff `TID251` additionally bans `lib.shared`.

## Deterministic Automation Invariants

- **Ordering and encoding:** Sort directory traversals and sets before emission
  (`sorted(paths, key=lambda p: p.as_posix())`). Pass `encoding="utf-8"` and
  `newline="\n"` on direct `Path.open()` writes; use `sort_keys=True` for canonical
  JSON digests.
- **Atomic and exclusive writes:** Use `lib.fs.atomic_write_text` /
  `atomic_write_bytes` for durable updates and `lib.fs.create_exclusive_text` for
  immutable `.tasks/`, `.plans/`, and `.audit/` artifacts. Both text helpers write
  UTF-8 directly (`atomic_write_text` normalizes CRLF/CR to LF; `create_exclusive_text`
  opens with `newline="\n"`).
- **Path containment and packaged assets:** Validate caller paths with
  `lib.fs.contain_path` / `is_within`. Load packaged assets (such as
  `skill-selection.schema.json`) via `importlib.resources.files(...)` rather than
  fragile `Path(__file__).parents[...]` chains; accept an explicit root override for
  repo-root schemas (`schemas/*.schema.json`).
- **Safe subprocess calls:** Pass explicit argv lists, `--` before caller paths,
  explicit `cwd` and `timeout`, and capture `stderr`; never pass `shell=True`.
