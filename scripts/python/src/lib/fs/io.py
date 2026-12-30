"""Safe UTF-8 file reading, atomic writes, exclusive creation, and streaming hashing."""

from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from pathlib import Path

from .errors import FileBoundaryError, FileReadError
from .paths import is_within

DEFAULT_MAX_READ_BYTES = 10 * 1024 * 1024  # 10 MiB safety ceiling for text inputs.


def _read_bounded_bytes(path: Path, max_bytes: int) -> bytes:
    # Open once with O_NONBLOCK so FIFOs fail fast during fstat instead of blocking.
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    fd = -1
    try:
        fd = os.open(path, flags)
        stat_result = os.fstat(fd)
        if not stat.S_ISREG(stat_result.st_mode):
            raise FileReadError(path, "path is not a regular file")
        if stat_result.st_size > max_bytes:
            raise FileReadError(
                path,
                f"file size {stat_result.st_size} exceeds limit {max_bytes} bytes",
            )
        with os.fdopen(fd, "rb") as handle:
            fd = -1  # Ownership transferred to handle; prevent double-close in finally.
            raw = handle.read(max_bytes + 1)
    except OSError as exc:
        raise FileReadError(path, str(exc)) from exc
    finally:
        if fd >= 0:
            os.close(fd)
    if len(raw) > max_bytes:
        raise FileReadError(path, f"file size exceeds limit {max_bytes} bytes")
    return raw


def read_utf8_text(
    path: Path,
    *,
    root: Path | None = None,
    max_bytes: int = DEFAULT_MAX_READ_BYTES,
) -> str:
    """Read a regular UTF-8 text file with optional root containment and size limits.

    Args:
        path: Path to the UTF-8 regular file to read.
        root: Optional enclosing directory that the resolved path must stay within.
        max_bytes: Maximum permitted file size in bytes.

    Returns:
        Decoded UTF-8 text content of the file.

    Raises:
        FileBoundaryError: If root is provided and path resolves outside root.
        FileReadError: If the file is missing, non-regular, oversized, unreadable, or
            contains invalid UTF-8 bytes.
    """
    if root is not None and not is_within(path, root):
        raise FileBoundaryError(path, root)
    raw = _read_bounded_bytes(path, max_bytes)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FileReadError(path, str(exc)) from exc


def atomic_write_bytes(
    dest: Path,
    data: bytes,
    *,
    create_parents: bool = True,
) -> None:
    """Atomically write bytes to dest using a sibling temporary file and os.replace.

    Propagates OSError if directory creation, temporary file I/O, or replacement
    fails, cleaning up any temporary file before re-raising.

    Args:
        dest: Final destination path to create or replace.
        data: Exact bytes to write.
        create_parents: Whether to create missing parent directories first.
    """
    if create_parents:
        dest.parent.mkdir(parents=True, exist_ok=True)
    # Create temp file in dest.parent so os.replace stays on the same filesystem mount.
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=".tmp-")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_path, dest)
    except BaseException:
        # Catch BaseException so KeyboardInterrupt never leaves orphaned temp files.
        tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_text(
    dest: Path,
    content: str,
    *,
    encoding: str = "utf-8",
    create_parents: bool = True,
) -> None:
    """Atomically write LF-normalized text to dest using the specified encoding.

    Propagates OSError if writing or replacing the target file fails.

    Args:
        dest: Final destination path to create or replace.
        content: Text content to encode and write.
        encoding: Text encoding used to serialize content.
        create_parents: Whether to create missing parent directories first.
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    atomic_write_bytes(
        dest,
        normalized.encode(encoding),
        create_parents=create_parents,
    )


def create_exclusive_text(
    dest: Path,
    content: str,
    *,
    encoding: str = "utf-8",
    create_parents: bool = True,
) -> None:
    """Create a new LF-normalized text file atomically without following symlinks.

    Propagates FileExistsError if dest already exists (including symlink targets) and
    OSError if parent creation or writing fails.

    Args:
        dest: Destination path that must not exist yet.
        content: Text content to write with LF line endings.
        encoding: Text encoding used to serialize content.
        create_parents: Whether to create missing parent directories first.
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    if create_parents:
        dest.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(dest, flags, 0o644)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as handle:
            handle.write(normalized)
    except BaseException:
        # Remove the partially written file so failed creation never leaves debris.
        dest.unlink(missing_ok=True)
        raise


def sha256_file(path: Path) -> str:
    """Compute the lowercase hexadecimal SHA-256 digest of a file using streaming I/O.

    Args:
        path: File path to hash.

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.

    Raises:
        FileReadError: If the file cannot be opened or read.
    """
    try:
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()
    except OSError as exc:
        raise FileReadError(path, str(exc)) from exc
