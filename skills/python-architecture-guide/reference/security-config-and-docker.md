# Security, Config, And Docker

Fail-fast typed configuration, OWASP Python security defenses, and production multi-stage
`uv` Dockerfiles grounded in Astral and Hynek Schlawack best practices.

## Fail-Fast Configuration And `secrets_dir`

Validate all configuration once at process startup using `pydantic-settings` so missing or
malformed values crash immediately on boot instead of failing hours later mid-request:

```python
from pathlib import Path
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_",
        secrets_dir="/run/secrets",  # Docker/K8s mounted secret files (not os.environ!)
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    database_url: SecretStr
    api_signing_key: SecretStr
    http_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    log_json: bool = True
```

- **Prefer mounted `secrets_dir` (`/run/secrets`) over environment variables in
  containers:** `os.environ` is inherited by every child subprocess (`putenv()`) and often
  dumped in crash reports or `/proc/<pid>/environ`. `pydantic-settings` reads files under
  `secrets_dir` transparently when present (guarding with `Path("/run/secrets").is_dir()`
  for local dev).
- **`tomllib` (Python 3.11+):** Always open TOML files in binary mode (`"rb"`) and bound
  untrusted file sizes before parsing to prevent memory DoS.

## OWASP Enterprise Python Security Defenses

- **SQL injection:** Use SQLAlchemy 2.0 bound parameters (`select(...).where(...)`,
  `text("... WHERE id = :id").bindparams(id=val)`) exclusively — never f-strings or `%`
  interpolation in SQL.
- **Cryptography and passwords:** Never roll your own crypto and never hash passwords with
  MD5/SHA-256. Use `cryptography` (AEAD: AES-GCM or ChaCha20-Poly1305) for encryption,
  **Argon2id** (`argon2-cffi`) for password hashing, `secrets` (never `random`) for tokens,
  and **`hmac.compare_digest()`** / **`secrets.compare_digest()`** for constant-time
  signature/token verification.
- **SSRF defense on user-supplied URLs:** Allowlist `https` only (block `file://`,
  `gopher://`, `http://` unless required), resolve DNS before connecting, and reject any
  resolved IP where `ip.is_private`, `ip.is_loopback`, `ip.is_link_local` (blocks cloud
  metadata `169.254.169.254`), `ip.is_multicast`, or `ip.is_reserved` using stdlib
  `ipaddress`. Disable unchecked redirects to private IPs.
- **Safe deserialization:** Never unpickle (`pickle`, `shelve`, `marshal`) untrusted bytes
  (arbitrary code execution). Use `yaml.safe_load()` (never `yaml.load()`), and
  `defusedxml` for untrusted XML (prevents XXE and billion-laughs entity expansion).
- **Safe subprocess execution:** Pass explicit `argv` lists with `shell=False` (default),
  insert `--` before user-controlled filenames/args to block flag injection, and always set
  an explicit `timeout=...` and `cwd=...`.
- **Path traversal containment:** Resolve both root and candidate paths and verify
  containment with `Path.is_relative_to()` (never `str(path).startswith(...)`, which
  falsely allows `/app/uploads-evil` inside `/app/uploads`):

```python
def resolve_under(root: Path, user_rel_path: str) -> Path:
    base = root.resolve()
    target = (base / user_rel_path).resolve()
    if not target.is_relative_to(base):
        raise ValueError(f"Path escapes base directory: {user_rel_path}")
    return target
```

- **Safe archive extraction (PEP 706):** Always pass `filter="data"` to
  `tarfile.extractall(dest, filter="data")` (blocking absolute paths, `../` zip-slip,
  device nodes, and escaping symlinks), and validate every member path before extracting
  `zipfile` archives.

## Production Multi-Stage `uv` Dockerfile

Follow Astral's official Docker integration guide and Hynek Schlawack's container
hardening practices:

```dockerfile
# syntax=docker/dockerfile:1

# --- Stage 1: Builder ---
FROM python:3.12-slim-bookworm AS builder

# Pin uv version explicitly in production (e.g., ghcr.io/astral-sh/uv:0.6.x)
COPY --from=ghcr.io/astral-sh/uv:0.6 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_NO_DEV=1

WORKDIR /app

# 1. Install third-party dependencies only (cached unless pyproject.toml / uv.lock change).
# For uv workspaces, use --no-install-workspace and copy member pyproject.toml files first.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-editable

# 2. Copy source and install the project non-editably into /app/.venv
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable

# --- Stage 2: Minimal Runtime ---
FROM python:3.12-slim-bookworm AS runtime

RUN groupadd --system --gid 1001 appgroup \
    && useradd --system --uid 1001 --gid appgroup --no-create-home appuser

WORKDIR /app

# Copy only the self-contained virtual environment (no uv binary, no build headers, no tests)
COPY --from=builder --chown=appuser:appgroup /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER appuser

# Build-time smoke test (Hynek): fail the image build immediately if imports or native libs break
RUN python -Ic "import lib, api"

EXPOSE 8000

# Always use exec-form CMD so PID 1 receives SIGTERM directly (never shell-form `CMD uvicorn ...`)
CMD ["uvicorn", "api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

- **Always ship a `.dockerignore`** excluding `.git`, `.venv`, `__pycache__`, `.pytest_cache`,
  `.ruff_cache`, `.mypy_cache`, `tests/`, `.env*`, and `dist/`.
- **Why `--locked` + `--no-editable` + `UV_PYTHON_DOWNLOADS=never`:** `--locked` fails
  loudly if `uv.lock` drifted from `pyproject.toml`; `--no-editable` installs the real
  package into `.venv/lib/python.../site-packages` so you do not need to ship raw source
  trees or `.git` into the runtime image; `UV_PYTHON_DOWNLOADS=never` guarantees `uv` uses
  the base image's exact audited Python binary.
- **Pin both the base image digest and `uv` tag** in production CI builds.
