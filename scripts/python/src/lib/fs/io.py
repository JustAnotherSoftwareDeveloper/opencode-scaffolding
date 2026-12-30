"""Safe UTF-8 file reading, atomic writes, exclusive creation, and streaming hashing."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from .errors import FileBoundaryError, FileReadError
from .paths import is_within

DEFAULT_MAX_READ_BYTES = 10 * 1024 * 1024  # 10 MiB safety ceiling for text inputs.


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
    try:
        stat_result = path.stat()
    except OSError as exc:
        raise FileReadError(path, str(exc)) from exc
    if not path.is_file():
        raise FileReadError(path, "path is not a regular file")
    if stat_result.st_size > max_bytes:
        raise FileReadError(
            path,
            f"file size {stat_result.st_size} exceeds limit {max_bytes} bytes",
        )
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FileReadError(path, str(exc)) from exc


def atomic_write_bytes(
    dest: Path,
    data: bytes,
    *,
    create_parents: bool = True,
) -> None:
    """Atomically write bytes to dest using a sibling temporary file and os.replace.

    Args:
        dest: Final destination path to create or replace.
        data: Exact bytes to write.
        create_parents: Whether to create missing parent directories first.

    Raises:
        OSError: If directory creation, temporary file I/O, or replacement fails.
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

    Args:
        dest: Final destination path to create or replace.
        content: Text content to encode and write.
        encoding: Text encoding used to serialize content.
        create_parents: Whether to create missing parent directories first.

    Raises:
        OSError: If writing or replacing the target file fails.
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
    """Create a new text file atomically and fail if dest already exists.

    Args:
        dest: Destination path that must not exist yet.
        content: Text content to write with LF line endings.
        encoding: Text encoding used to serialize content.
        create_parents: Whether to create missing parent directories first.

    Raises:
        FileExistsError: If dest already exists at creation time.
        OSError: If parent creation or writing fails.
    """
    if create_parents:
        dest.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(dest, flags, 0o644)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as handle:
            handle.write(content)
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
