# Builds And Packaging

Modern PEP 517/621/639/735 packaging configuration in `pyproject.toml`, build backend
selection, package data delivery, and native wheel engineering.

## Canonical `pyproject.toml` Anatomy (PEP 621 + PEP 639 + PEP 735)

Use PEP 639 SPDX license strings (`license = "MIT"`, `license-files = ["LICEN[CS]E*"]`)
instead of deprecated license trove classifiers, and keep local dev dependencies in
`[dependency-groups]` rather than consumer extras:

```toml
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[project]
name = "acme-billing"
version = "0.1.0"
description = "Enterprise billing capability library and CLI."
readme = "README.md"
license = "MIT"
license-files = ["LICENSE"]
requires-python = ">=3.12"
dependencies = [
    "click>=8.2",
    "httpx>=0.28",
    "pydantic>=2.10",
]

[project.scripts]
acme-billing = "cli.billing:main"

[project.optional-dependencies]
postgres = ["asyncpg>=0.30", "sqlalchemy[asyncio]>=2.0"]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=1.0",
    "pytest-cov>=6.0",
    "ruff>=0.9",
    "pyright>=1.1",
]

[tool.hatch.build.targets.wheel]
# For apps/services/CLIs using src/{lib,cli}:
packages = ["src/lib", "src/cli"]
# For publishable PyPI libraries, use a unique top-level namespace instead:
# packages = ["src/acme_billing"]
```

### PEP 621 Metadata Rules To Respect

- **Static vs. `dynamic`:** `name` must always be static. Any field listed in `dynamic =
  ["version"]` must **not** also be set statically in `[project]` (and vice versa).
- **Entry-point tables:** Put CLI scripts in `[project.scripts]` and GUI scripts in
  `[project.gui-scripts]`, never duplicated inside `[project.entry-points]` (the spec
  forbids `console_scripts` / `gui_scripts` inside `[project.entry-points]`). Entry-point
  names must be unique within their group.
- **License files:** PEP 639 installs matched `license-files` into `.dist-info/licenses/`
  inside both wheels and sdists automatically.

## Choosing And Configuring A Build Backend

Pick the cleanest backend for the project's build complexity:

- **`hatchling` (default for pure-Python projects):** Fast, standards-first, great for
  both `src/{lib,cli}` app layouts (`packages = ["src/lib", "src/cli"]`) and published
  `src/<pkg>/` libraries, with clean VCS versioning via `hatch-vcs` and explicit
  `force-include` / `artifacts` rules.
- **`uv_build` (Astral's native Rust build backend):** Zero-Python-overhead backend for
  pure-Python `uv` projects; supports both single packages and multi-module `src/{lib,cli}`
  layouts via `[tool.uv.build-backend]`:

```toml
[build-system]
requires = ["uv_build>=0.6,<0.7"]
build-backend = "uv_build"

[tool.uv.build-backend]
module-root = "src"
module-name = ["lib", "cli"]
```

- **`setuptools` (brownfield or simple C extensions):** Watch two classic setuptools traps:
  (1) `include-package-data` defaults to `true` in `pyproject.toml` but `false` in legacy
  `setup.cfg`; (2) stale `*.egg-info/SOURCES.txt` caches can silently omit newly added data
  files or retain deleted ones until cleaned.
- **`maturin`:** Industry standard for Python packages containing Rust extensions (PyO3).
- **`scikit-build-core` / `meson-python`:** Modern standards for C/C++/Cython/Fortran
  scientific and native extensions (replacing legacy `distutils`/`setup.py` hacks).

## VCS Dynamic Versioning Traps (`hatch-vcs` / `setuptools-scm`)

- **Shallow clones break version derivation:** CI checkouts default to `fetch-depth: 1`,
  missing git tags and producing `0.0.0.dev0` or build failures. Always set
  `fetch-depth: 0` in CI release workflows.
- **Docker builds without `.git`:** Because `.dockerignore` excludes `.git/`, VCS
  versioning fails inside Docker builds unless you pass a build arg
  (`SETUPTOOLS_SCM_PRETEND_VERSION` / `HATCH_VCS_PRETEND_VERSION`) or keep static versions
  for containerized apps.

## Package Data, `py.typed`, And Native Wheels

- **Shipping `py.typed` and non-`.py` assets:** Place an empty `py.typed` file inside the
  root package directory (e.g., `src/acme_billing/py.typed`) and verify it actually lands
  inside the built `.whl` archive — a `py.typed` sitting in git but omitted from the wheel
  does nothing for downstream consumers. Load packaged JSON/SQL/template assets at runtime
  via `importlib.resources.files("acme_billing.data")`.
- **Native / binary wheels:** Pure-Python wheels carry the tag `py3-none-any`. Compiled
  extensions produce platform/ABI tags (e.g., `cp312-cp312-manylinux_2_28_x86_64`, or
  `cp311-abi3-...` when targeting the Stable ABI for forward Python compatibility). Build
  cross-platform wheels in CI using **`cibuildwheel`** and repair shared-library bindings
  with **`auditwheel`** (Linux), **`delocate`** (macOS), or **`delvewheel`** (Windows).
  Set `SOURCE_DATE_EPOCH` for reproducible build timestamps.
