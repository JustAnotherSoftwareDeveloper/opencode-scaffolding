# Library Selection And Dependencies

Every third-party dependency adds transitive attack surface, upgrade friction, and runtime
footprint. Evaluate dependencies with discipline and match version pinning to whether you
ship a library or an application.

## Stdlib-First Decision Rubric

Before adding any package, check whether the Python 3.11+ standard library (`tomllib`,
`pathlib`, `dataclasses`, `enum`, `asyncio.TaskGroup`, `urllib.parse`, `ipaddress`,
`secrets`, `hmac`, `sqlite3`, `zoneinfo`, `functools`, `itertools`, `logging`, `json`,
`subprocess`) or an already-approved dependency solves the need cleanly.

When a third-party library genuinely pays for itself (e.g., `httpx`, `pydantic`,
`sqlalchemy`, `alembic`, `structlog`, `cryptography`, `click`/`typer`, `tenacity`,
`pytest`), evaluate six concrete criteria:

1. **Functional & typing fit:** Clean Pythonic API, native `py.typed` marker (or well-
   maintained stubs), and explicit support for your `requires-python` range.
2. **Maintenance & bus factor:** Active maintainers, recent security/Python-version
   releases, responsive issue triage, and clear deprecation discipline (stars/downloads
   prompt investigation — they are not proof of health).
3. **Binary wheel & ABI portability:** Does it ship pure-Python `py3-none-any` wheels or
   prebuilt `manylinux`/`musllinux`/`arm64` wheels for every target container/OS? Pulling an
   sdist-only C/Rust extension forces compilers and system headers into CI and Docker builds.
4. **Transitive dependency blast radius:** Inspect `uv tree` (or metadata) — reject tiny
   helper libraries that drag in dozens of heavy transitive packages.
5. **Security posture:** Check OSV / PyPI advisories and publisher provenance (OIDC Trusted
   Publishing / GitHub attestations).
6. **License compatibility:** Confirm SPDX license metadata matches the project's
   distribution obligations (flag copyleft/AGPL/GPL conflicts for owner review).

## Library vs. Application Pinning Strategy

This is the single most consequential rule in Python dependency management:

- **Reusable Libraries (installed by downstream consumers):**
  - Specify **minimum tested lower bounds** in `[project.dependencies]` (e.g.,
    `"httpx>=0.27"`, `"pydantic>=2.7"`).
  - **Avoid speculative upper caps (`<3`, `^2.0`)** unless a known breaking major release
    already exists and fails your tests — upper caps across a dependency graph cause
    unresolvable diamond conflicts for downstream applications.
  - Keep a lockfile (`uv.lock`) for your own CI/dev reproducibility, but never hard-pin
    `==` versions in `[project.dependencies]`.
- **Deployable Applications And Services (end products, Docker images, CLIs):**
  - Pin the **entire resolved dependency graph reproducibly** via `uv.lock` (with
    `--locked` in CI and Docker) or hash-verified `requirements.txt` (`--require-hashes`).
  - Keep `[project.dependencies]` readable with lower bounds (or ranges) while `uv.lock`
    owns exact reproducible versions and SHA-256 hashes.

## PEP 735 `[dependency-groups]` vs. `[project.optional-dependencies]`

Never mix local development tools into consumer-facing extras:

- **`[project.optional-dependencies]` (published extras):** Shipped in wheel/sdist
  `METADATA` (`Provides-Extra`) for end users (`pip install acme-client[postgres]`).
- **`[dependency-groups]` (PEP 735, local only):** Strictly local development, test, lint,
  and docs tooling — **never published** in distribution metadata, and supports group
  composition via `{ include-group = "test" }`:

```toml
[project.optional-dependencies]
postgres = ["asyncpg>=0.30", "sqlalchemy[asyncio]>=2.0"]

[dependency-groups]
test = ["pytest>=8.3", "pytest-asyncio>=1.0", "pytest-cov>=6.0"]
lint = ["ruff>=0.9", "pyright>=1.1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]
```

## PEP 440 / PEP 508 Edge Cases

- **Pre-release exclusion:** Specifiers like `>=2.0` do **not** match `2.0a1` or `2.1rc1`
  unless pre-releases are explicitly opted into or a pre-release version appears in the
  specifier.
- **Compatible release (`~=`):** `~=2.4` means `>=2.4, ==2.*` (matches `2.9`, blocks
  `3.0`); `~=2.4.1` means `>=2.4.1, ==2.4.*` (matches `2.4.9`, blocks `2.5.0`).
- **Environment markers (PEP 508):** Gate OS/Python-specific dependencies cleanly
  (`"uvloop>=0.21; sys_platform != 'win32'"`, `"tomli>=2.0; python_version < '3.11'"`).
  Note `requires-python` itself may **not** contain environment markers.
- **Local version labels (`+local`):** PEP 440 local labels (`1.2.3+internal.1`) are
  forbidden on PyPI and ignored by ordered specifiers (`>=`, `<`).

## Supply-Chain Auditing And SBOMs

Integrate automated vulnerability scanning and SBOM generation in CI:

```bash
# Audit locked dependencies against OSV / PyPI Advisory Database (fail CI on CVEs)
uv export --locked --no-hashes --no-dev | uvx pip-audit -r /dev/stdin

# Or audit with hash verification
uv export --locked --no-dev -o /tmp/reqs.txt && uvx pip-audit --require-hashes -r /tmp/reqs.txt

# Generate a CycloneDX SBOM for compliance and vulnerability tracking
uvx cyclonedx-py environment -o sbom.cdx.json
```

Never pass `--extra-index-url` to `pip` when mixing private and public registries — `pip`
treats `--index-url` and `--extra-index-url` with equal priority and installs whichever
has the highest version number (classic dependency confusion). Use `uv`'s `explicit = true`
indexes or a private proxy registry (Artifactory / Nexus / Cloud Artifact Registry) that
pins upstream namespaces.
