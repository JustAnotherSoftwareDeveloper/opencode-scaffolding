"""Unit tests for lib.shared.files primitives."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from lib.shared import (
    atomic_write_bytes,
    atomic_write_text,
    contain_path,
    create_exclusive_text,
    is_within,
    read_text,
    resolve_path,
    sha256_bytes,
    sha256_json,
)

pytestmark = pytest.mark.unit


def test_resolve_path_handles_relative_base_cwd_and_absolute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Resolve relative paths against base or cwd and preserve absolute ones."""
    monkeypatch.chdir(tmp_path)
    assert resolve_path("sub/file.txt") == (tmp_path / "sub" / "file.txt")
    assert resolve_path("a.txt", base=tmp_path / "base") == (
        tmp_path / "base" / "a.txt"
    )
    abs_target = tmp_path / "abs.txt"
    assert resolve_path(str(abs_target)) == abs_target


def test_contain_path_and_is_within_reject_escapes(tmp_path: Path) -> None:
    """Allow contained paths and reject parent/sibling traversal escapes."""
    root = tmp_path / "repo"
    root.mkdir()
    inside = root / "nested" / "doc.md"
    inside.parent.mkdir()
    inside.write_text("ok", encoding="utf-8")

    assert contain_path(root, Path("nested/doc.md")) == inside.resolve()
    assert contain_path(root, inside) == inside.resolve()
    assert is_within(inside, root) is True
    assert is_within(tmp_path / "repo-other" / "x.md", root) is False

    with pytest.raises(ValueError, match="Path escapes root"):
        contain_path(root, Path("../outside.md"))

    with patch.object(Path, "resolve", side_effect=OSError("bad link")):
        assert is_within(inside, root) is False


def test_read_text_reads_utf8_and_rejects_missing(tmp_path: Path) -> None:
    """Read UTF-8 files cleanly and raise FileNotFoundError when missing."""
    sample = tmp_path / "unicode.txt"
    sample.write_text("café — ok\n", encoding="utf-8")
    assert read_text(sample) == "café — ok\n"

    with pytest.raises(FileNotFoundError, match="File not found"):
        read_text(tmp_path / "absent.txt")


def test_atomic_write_text_normalizes_crlf_and_cleans_up_on_error(
    tmp_path: Path,
) -> None:
    """Write normalized LF bytes atomically and clean up temp files on error."""
    dest = tmp_path / "sub" / "out.txt"
    atomic_write_text(dest, "line1\r\nline2\r\n")
    assert dest.read_bytes() == b"line1\nline2\n"

    with (
        patch("lib.shared.files.os.replace", side_effect=OSError("disk full")),
        pytest.raises(OSError, match="disk full"),
    ):
        atomic_write_bytes(dest, b"new")
    assert dest.read_bytes() == b"line1\nline2\n"
    assert list(dest.parent.glob(".*.tmp")) == []


def test_create_exclusive_text_refuses_overwrite_and_cleans_temp(
    tmp_path: Path,
) -> None:
    """Create new files atomically and raise FileExistsError on collision."""
    dest = tmp_path / "artifacts" / "packet.json"
    create_exclusive_text(dest, '{"ok": true}\n')
    assert dest.read_text(encoding="utf-8") == '{"ok": true}\n'

    with pytest.raises(FileExistsError, match="output already exists"):
        create_exclusive_text(dest, '{"ok": false}\n')
    assert dest.read_text(encoding="utf-8") == '{"ok": true}\n'
    assert list(dest.parent.glob(".*.tmp")) == []


def test_sha256_helpers_are_deterministic() -> None:
    """Produce stable lowercase digests independent of dict key insertion."""
    assert len(sha256_bytes(b"abc")) == 64
    assert sha256_json({"b": 2, "a": 1}) == sha256_json({"a": 1, "b": 2})
