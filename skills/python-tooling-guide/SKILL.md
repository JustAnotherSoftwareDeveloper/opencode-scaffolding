---
name: python-tooling-guide
description: "Use as passive guidance for enterprise Python 3.11+ tooling and delivery: uv and workspaces, library selection and pinning, Ruff, Pyright/Mypy/ty, Hatchling/uv_build/native packaging, CI/pre-commit, clean-wheel verification, and OIDC Trusted Publishing."
selection:
  role: reference
  tags:
    actions: [configure Python tooling, manage Python dependencies, build Python package, configure Python CI]
    inputs: [pyproject.toml, Python toolchain config, dependency request, packaging request]
    outputs: [enterprise Python tooling and packaging guidance]
    topics: [uv, Ruff, Pyright, Mypy, ty, Hatchling, packaging, wheel, PEP 639, PEP 735, CI, OIDC]
    environments: [Python application, Python service, Python CLI, Python library, scripts/python]
    constraints: [passive reference, preserve existing repo package manager unless migrating]
  use_when:
    - "configuring uv, Ruff, Pyright, Mypy, ty, pre-commit, CI, dependencies, or Python package builds and publishing"
  not_for:
    - "code-level Python idioms, typing style, docstring or comment authoring, or unit-test craft (use python-style-guide)"
    - "high-level service, CLI, database, or Docker architecture (use python-architecture-guide)"
    - "high-level test pyramid, Testcontainers, xdist, or coverage architecture (use python-testing-guide)"
  supports: [enterprise-python-writer, skill-script-python-writer]
class: documentation
---

# Enterprise Python Tooling Guide

Passive reference for modern Python 3.11+ project tooling, dependency governance, static
analysis, builds, CI pipelines, and secure distribution.

Preserve an existing repository's package manager (`poetry`, `pdm`, `pip-tools`, `uv`),
type checker, and build backend unless migration is explicitly requested. For greenfield
projects, default to `uv` + `pyproject.toml` + a standalone `ruff.toml` (house convention;
Google docstring convention) + strict `pyright`/`mypy`/`ty` + `hatchling` (or
`uv_build`).

## Reference Files

- [uv And Workspaces](reference/uv-and-workspaces.md) — `uv` project lifecycle, lockfile
  flags (`uv lock --check`, `--locked` vs. `--frozen` vs. `--no-sync`), Cargo-style
  workspaces, explicit private index pinning, `exclude-newer` supply-chain cooldowns,
  PEP 751 `pylock.toml` export, and brownfield manager equivalents.
- [Library Selection And Dependencies](reference/library-selection-and-dependencies.md) —
  Stdlib-first evaluation rubric, library vs. application pinning strategy, PEP 440/508
  specifier and marker edge cases, PEP 735 `[dependency-groups]` vs. published extras,
  and supply-chain controls (`pip-audit`, `--require-hashes`, CycloneDX SBOM).
- [Ruff And Formatting](reference/ruff-and-formatting.md) — Enterprise `ruff.toml` (or
  `pyproject.toml`) ruleset (`E`/`W`/`F`/`I`/`UP`/`B`/`S`/`ASYNC`/`DTZ`/`TRY`/`PT`/`SIM`/
  `TC`/`ERA`/`PERF`/`PLC`/`PLE`/`PLW`/`RUF`/`D`), the standalone-`ruff.toml` house
  convention, `pydocstyle` Google convention with house `extend-select = ["D400", "D401",
  "D404"]`, formatter-conflict warning semantics with the explicit `lint.ignore` list
  (`W191`/`E111`/`E114`/`E117`/`D206`/`D300`/`COM812`/`ISC001`/`ISC002`),
  `flake8-type-checking` `runtime-evaluated-base-classes`, `--show-settings` /
  `--show-files`, config precedence, and brownfield ratcheting.
- [Type Checkers And Security Scanners](reference/type-checkers-and-security-scanners.md) —
  Pyright/basedpyright (`--verbose`, `exclude` vs. `ignore`, path-scoped `strict`,
  `--verifytypes`), Mypy (`--strict`, unannotated-body skip, plugins, cache hygiene),
  Astral `ty`, and SAST/secret scanning (`bandit`, Ruff `S`).
- [Builds And Packaging](reference/builds-and-packaging.md) — PEP 517/621/639 `pyproject.toml`
  metadata (`license` SPDX + `license-files`), selecting and configuring `hatchling`,
  `uv_build` (`module-root`/`module-name`), `setuptools`, `maturin`, and
  `scikit-build-core`, VCS versioning traps, `py.typed`, and native wheel tooling.
- [CI, Pre-Commit, And Publishing](reference/ci-precommit-and-publishing.md) — Build,
  archive inspection (`zipfile`/`tarfile`, `twine check`, `check-wheel-contents`),
  clean-venv install smoke testing vs. PEP 660 editable traps, GitHub Actions CI blueprint,
  `pre-commit` version-drift hygiene, `tox`/`nox`, and OIDC Trusted Publishing.
