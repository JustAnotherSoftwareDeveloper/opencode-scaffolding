"""Classification and normalization of Markdown link destinations."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path
from urllib.parse import unquote

from .models import IgnoredTargetReason

_URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_IMAGE_SUFFIXES = frozenset(
    {
        ".avif",
        ".bmp",
        ".gif",
        ".ico",
        ".jpeg",
        ".jpg",
        ".png",
        ".svg",
        ".tif",
        ".tiff",
        ".webp",
    }
)


def ignored_target_reason(raw: str) -> IgnoredTargetReason | None:
    """Classify why a link target is not a local file path, or return None if it is.

    Args:
        raw: Raw link destination string.

    Returns:
        IgnoredTargetReason when the target is empty, fragment-only, a URI, absolute,
        or an image file; None when it points to a local non-image relative file.
    """
    value = raw.strip()
    if not value:
        return IgnoredTargetReason.EMPTY
    if value.startswith("#"):
        return IgnoredTargetReason.FRAGMENT
    if _URI_SCHEME.match(value):
        return IgnoredTargetReason.URI
    if value.startswith(("/", "\\", "~")):
        return IgnoredTargetReason.ABSOLUTE
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return IgnoredTargetReason.FRAGMENT
    if Path(path_part).suffix.lower() in _IMAGE_SUFFIXES:
        return IgnoredTargetReason.IMAGE
    return None


def local_relative_path(raw: str) -> Path | None:
    """Decode a local relative link target into a Path, or return None if ignored.

    Args:
        raw: Raw link destination string.

    Returns:
        URL-decoded relative Path for local non-image targets, or None when ignored or
        containing NUL bytes.
    """
    if ignored_target_reason(raw) is not None:
        return None
    value = raw.strip()
    path_part = value.split("#", 1)[0].split("?", 1)[0]
    decoded = unquote(path_part)
    if not decoded or "\x00" in decoded:
        return None
    return Path(decoded)


def normalize_relative_link(raw: str) -> str | None:
    """Normalize a local Markdown link relative to a workspace directory.

    Three-way return convention:
    - Returns None for external URIs, `mailto:`, empty links, and fragment-only links.
    - Returns `""` (empty string) when a link attempts unsafe absolute or `..` escape.
    - Returns the normalized POSIX relative path for safe internal links.

    Args:
        raw: Raw link target string.

    Returns:
        Normalized POSIX relative path, `""` on unsafe escape, or None when ignored.
    """
    target = raw.strip().split("#", 1)[0].split("?", 1)[0].strip()
    if not target or _URI_SCHEME.match(target):
        return None
    if target.startswith(("/", "\\")):
        return ""
    norm = posixpath.normpath(target.replace("\\", "/"))
    if norm in {"", "."} or norm == ".." or norm.startswith("../"):
        return ""
    return norm
