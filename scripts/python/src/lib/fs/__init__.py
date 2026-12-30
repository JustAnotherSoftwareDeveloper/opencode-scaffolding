"""Safe filesystem I/O, path containment, streaming digests, and clock protocols.

Exports FileBoundaryError, FileReadError, and FsError for failure handling; is_within,
contain_path, resolve_path, and display_relative for path safety; read_utf8_text,
atomic_write_bytes, atomic_write_text, create_exclusive_text, and sha256_file for
deterministic I/O; and Clock and SystemClock for injectable time sources.
"""

from __future__ import annotations

from .errors import FileBoundaryError as FileBoundaryError
from .errors import FileReadError as FileReadError
from .errors import FsError as FsError
from .io import DEFAULT_MAX_READ_BYTES as DEFAULT_MAX_READ_BYTES
from .io import atomic_write_bytes as atomic_write_bytes
from .io import atomic_write_text as atomic_write_text
from .io import create_exclusive_text as create_exclusive_text
from .io import read_utf8_text as read_utf8_text
from .io import sha256_file as sha256_file
from .paths import contain_path as contain_path
from .paths import display_relative as display_relative
from .paths import is_within as is_within
from .paths import resolve_path as resolve_path
from .protocols import Clock as Clock
from .protocols import SystemClock as SystemClock

__all__ = [
    "DEFAULT_MAX_READ_BYTES",
    "Clock",
    "FileBoundaryError",
    "FileReadError",
    "FsError",
    "SystemClock",
    "atomic_write_bytes",
    "atomic_write_text",
    "contain_path",
    "create_exclusive_text",
    "display_relative",
    "is_within",
    "read_utf8_text",
    "resolve_path",
    "sha256_file",
]
