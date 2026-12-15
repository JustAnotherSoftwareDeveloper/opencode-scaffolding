"""Filesystem, path-containment, atomic-write, and hashing primitives."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import Any


def resolve_path(path_str: str, base: Path | None = None) -> Path:
    """Resolve *path_str* to an absolute :class:`Path`."""
    path = Path(path_str)
    if not path.is_absolute():
        path = base / path if base is not None else Path.cwd() / path
    return path.resolve()


def is_within(candidate: Path, root: Path) -> bool:
    """Return whether *candidate* resolves inside *root*."""
    try:
        return candidate.resolve().is_relative_to(root.resolve())
    except OSError:
        return False


def contain_path(root: Path, candidate: Path) -> Path:
    """Resolve *candidate* relative to *root* and reject escapes."""
    resolved_root = root.resolve()
    raw = candidate if candidate.is_absolute() else resolved_root / candidate
    resolved = raw.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"Path escapes root {resolved_root}: {candidate}")
    return resolved


def read_text(path: Path, encoding: str = "utf-8") -> str:
    """Read UTF-8 text from *path*, raising FileNotFoundError if absent."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return path.read_text(encoding=encoding)


def atomic_write_bytes(
    dest: Path, data: bytes, *, create_parents: bool = True
) -> None:
    """Atomically write *data* to *dest* via a same-directory temp file."""
    if create_parents:
        dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{dest.name}.", suffix=".tmp", dir=dest.parent
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, dest)
    except BaseException:
        with suppress(OSError):
            tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_text(
    dest: Path, content: str, encoding: str = "utf-8"
) -> None:
    """Atomically write text to *dest* using UTF-8 and LF newlines."""
    normalized = content.replace("\r\n", "\n")
    atomic_write_bytes(dest, normalized.encode(encoding))


def create_exclusive_text(
    dest: Path, content: str, encoding: str = "utf-8"
) -> None:
    """Atomically create a new file at *dest*, failing if it already exists."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{dest.name}.", suffix=".tmp", dir=dest.parent
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(tmp_path, dest)
        except FileExistsError as exc:
            raise FileExistsError(f"output already exists: {dest}") from exc
    finally:
        with suppress(OSError):
            tmp_path.unlink(missing_ok=True)


def sha256_bytes(data: bytes) -> str:
    """Return the lowercase hex SHA-256 digest of *data*."""
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: Any) -> str:
    """Return the canonical SHA-256 hex digest of JSON-serializable *value*."""
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return sha256_bytes(raw)
