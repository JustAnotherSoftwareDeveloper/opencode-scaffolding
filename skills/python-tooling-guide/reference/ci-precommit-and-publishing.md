# CI, Pre-Commit, And Publishing

Verify built packages the way real consumers install them, eliminate local-vs-CI drift,
and publish releases without static long-lived API tokens.

## Build, Inspect, And Clean-Install Verification

Never treat an editable checkout pass (`uv run pytest`) as proof that your package builds
or installs cleanly. PEP 660 editable wheels cover `purelib`/`platlib` only (not scripts,
headers, or sdist completeness) and often mask missing `package_data`, missing `py.typed`,
or undeclared runtime dependencies.

Run the full four-step consumer verification chain before any release:

```bash
# 1. Build sdist AND wheel (building wheel from sdist catches missing sdist files!)
rm -rf dist/
uv build   # or: python -m build

# 2. Inspect exact archive contents and metadata rendering
python -m zipfile -l dist/*.whl
tar -tzf dist/*.tar.gz
uvx twine check --strict dist/*
uvx check-wheel-contents dist/*.whl

# 3. Clean-venv install OUTSIDE the repo checkout (so cwd cannot shadow installed pkg)
TMP_VENV=$(mktemp -d)
uv venv "$TMP_VENV/venv"
uv pip install --python "$TMP_VENV/venv/bin/python" dist/*.whl

# 4. Run isolated-mode import, py.typed, resource, and CLI smoke tests from /tmp
(
  cd /tmp
  "$TMP_VENV/venv/bin/python" -I -c "import acme_billing; print(acme_billing.__file__)"
  "$TMP_VENV/venv/bin/acme-billing" --help
)
rm -rf "$TMP_VENV"
```

When debugging *"works in checkout, fails installed"*, diagnose in strict layer order:
(1) archive membership (`zipfile -l`) → (2) `.dist-info/METADATA` & `entry_points.txt` →
(3) installed state (`pip show`, `direct_url.json`) → (4) active `sys.executable` &
`pkg.__file__` → (5) `PATH` script resolution.

## Enterprise GitHub Actions CI Blueprint

Pin `uv` and Python explicitly, fail on stale lockfiles with `--locked`, and gate every PR
on formatting, linting, strict typing, tests, and CVE auditing:

```yaml
name: CI

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true

      - name: Install Python and sync locked dependencies
        run: uv sync --locked

      - name: Ruff format and lint
        run: |
          uv run ruff format --check .
          uv run ruff check .

      - name: Type check
        run: uv run pyright

      - name: Test suite with branch coverage
        run: uv run pytest --cov=src --cov-branch --cov-report=term-missing

      - name: Security audit locked runtime dependencies
        run: uv export --locked --no-hashes --no-dev | uvx pip-audit -r /dev/stdin
```

For multi-version libraries (e.g., supporting Python 3.11–3.14 across Linux/macOS/Windows),
expand `verify` into a GitHub Actions `strategy.matrix` or orchestrate locally with **`nox`**
(using `nox --default-venv-backend uv`) or **`tox-uv`**.

## `pre-commit` vs. Local `.venv` Drift Hygiene

The #1 cause of *"passes locally, fails in CI"* is version drift between `.pre-commit-config.yaml`
pinned hook revisions and the versions locked in `uv.lock`:

- Keep fast, zero-import hooks (`ruff`, `ruff-format`, `gitleaks`, `check-toml`,
  `end-of-file-fixer`) in `.pre-commit-config.yaml` and update them via Dependabot/Renovate
  in lockstep with `pyproject.toml`.
- Run project-environment-dependent checks (`pyright`, `mypy`, `pytest`) via `uv run` in
  CI (or local `repo: local` hooks invoking `uv run --frozen ...`) so they always resolve
  your exact installed dependencies instead of an isolated hook venv.

## Secure Publishing: OIDC Trusted Publishing & PEP 740 Attestations

Never store long-lived PyPI API tokens (`PYPI_API_TOKEN`) in CI secrets:

- **Configure PyPI Trusted Publishing (OIDC):** Register your GitHub repository, workflow
  filename (`release.yml`), and protected GitHub Environment (`pypi` / `testpypi`) directly
  on PyPI and TestPyPI.
- **Release workflow discipline:**
  1. Trigger only on signed version tags (`v*`) after all CI checks pass.
  2. Dry-run to **TestPyPI** first (or on release candidates) and clean-install from
     TestPyPI to confirm metadata and dependencies.
  3. Publish from a dedicated job with `permissions: { id-token: write }` using
     `pypa/gh-action-pypi-publish@release/v1` (which automatically generates and uploads
     **PEP 740 cryptographic attestations**) or `uv publish --trusted-publishing always`.
- **Yank, never delete:** If a broken release reaches PyPI, **yank** it (so existing
  lockfiles continue resolving while new installs skip it) and publish a fixed patch
  release — PyPI permanently forbids re-uploading a deleted filename.
