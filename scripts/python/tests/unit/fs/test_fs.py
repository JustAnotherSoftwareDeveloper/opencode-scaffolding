"""Unit tests for lib.errors and lib.fs containment, I/O, hashing, and clocks."""

from __future__ import annotations

import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from lib.errors import OpenCodeScriptError
from lib.fs import (
    DEFAULT_MAX_READ_BYTES,
    FileBoundaryError,
    FileReadError,
    FsError,
    SystemClock,
    atomic_write_bytes,
    atomic_write_text,
    contain_path,
    create_exclusive_text,
    display_relative,
    is_within,
    read_utf8_text,
    resolve_path,
    sha256_file,
)

if TYPE_CHECKING:
    from lib.fs import Clock

pytestmark = pytest.mark.unit


def _make_symlink_loop(tmp_path: Path) -> Path:
    loop_a = tmp_path / "loop-a"
    loop_b = tmp_path / "loop-b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)
    return loop_a


def test_error_hierarchy_and_attributes(tmp_path: Path) -> None:
    root = tmp_path / "root"
    escaped = tmp_path / "outside.txt"
    boundary_err = FileBoundaryError(escaped, root)
    read_err = FileReadError(escaped, "missing")

    assert isinstance(boundary_err, FsError)
    assert isinstance(boundary_err, OpenCodeScriptError)
    assert boundary_err.path == escaped
    assert boundary_err.root == root
    assert str(escaped) in str(boundary_err)
    assert str(root) in str(boundary_err)

    assert isinstance(read_err, FsError)
    assert isinstance(read_err, OpenCodeScriptError)
    assert read_err.path == escaped
    assert read_err.reason == "missing"
    assert "missing" in str(read_err)


def test_resolve_path_handles_valid_missing_symlink_and_loop(tmp_path: Path) -> None:
    target = tmp_path / "dir" / "file.txt"
    target.parent.mkdir()
    target.write_text("ok", encoding="utf-8")
    link = tmp_path / "link.txt"
    link.symlink_to(target)
    missing = tmp_path / "dir" / "absent.txt"
    loop_link = _make_symlink_loop(tmp_path)

    assert resolve_path(target) == target.resolve()
    assert resolve_path(link) == target.resolve()
    assert resolve_path(missing) == missing.resolve()

    with pytest.raises(FileReadError) as exc_info:
        resolve_path(loop_link)
    assert exc_info.value.path == loop_link
    assert exc_info.value.reason


def test_is_within_handles_contained_escaped_symlink_and_loop(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    inside = root / "sub" / "file.txt"
    inside.parent.mkdir()
    inside.write_text("ok", encoding="utf-8")

    outside = tmp_path / "outside.txt"
    outside.write_text("nope", encoding="utf-8")
    escaping_link = root / "escape-link"
    escaping_link.symlink_to(outside)

    loop_link = _make_symlink_loop(root)

    assert is_within(root, root) is True
    assert is_within(inside, root) is True
    assert is_within(outside, root) is False
    assert is_within(escaping_link, root) is False
    assert is_within(loop_link, root) is False


def test_contain_path_resolves_inside_and_rejects_escapes_and_loops(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root"
    root.mkdir()
    nested = root / "dir" / "target.txt"
    nested.parent.mkdir()
    nested.write_text("hello", encoding="utf-8")

    assert contain_path(root, Path("dir/target.txt")) == nested.resolve()
    assert contain_path(root, nested) == nested.resolve()

    with pytest.raises(FileBoundaryError) as rel_exc:
        contain_path(root, Path("../outside.txt"))
    assert rel_exc.value.root == root

    outside = tmp_path / "outside.txt"
    outside.write_text("external", encoding="utf-8")
    with pytest.raises(FileBoundaryError):
        contain_path(root, outside)

    escaping_link = root / "link"
    escaping_link.symlink_to(outside)
    with pytest.raises(FileBoundaryError):
        contain_path(root, escaping_link)

    loop_link = _make_symlink_loop(root)
    with pytest.raises(FileBoundaryError):
        contain_path(root, loop_link)


def test_display_relative_inside_outside_and_symlink_loop(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    inside = root / "a" / "b.txt"
    inside.parent.mkdir()
    inside.write_text("x", encoding="utf-8")
    outside = tmp_path / "elsewhere.txt"
    outside.write_text("y", encoding="utf-8")
    loop_link = _make_symlink_loop(root)

    assert display_relative(inside, root) == "a/b.txt"
    assert display_relative(outside, root) == outside.as_posix()
    assert display_relative(loop_link, root) == loop_link.as_posix()


def test_read_utf8_text_success_and_boundary_checks(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    inside = root / "note.txt"
    inside.write_text("hello café\n", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    assert DEFAULT_MAX_READ_BYTES == 10 * 1024 * 1024
    assert read_utf8_text(inside) == "hello café\n"
    assert read_utf8_text(inside, root=root) == "hello café\n"

    with pytest.raises(FileBoundaryError) as boundary_exc:
        read_utf8_text(outside, root=root)
    assert boundary_exc.value.path == outside
    assert boundary_exc.value.root == root


def test_read_utf8_text_rejects_missing_dir_oversized_and_invalid_utf8(
    tmp_path: Path,
) -> None:
    missing = tmp_path / "missing.txt"
    with pytest.raises(FileReadError) as missing_exc:
        read_utf8_text(missing)
    assert missing_exc.value.path == missing

    directory = tmp_path / "subdir"
    directory.mkdir()
    with pytest.raises(FileReadError, match="not a regular file"):
        read_utf8_text(directory)

    large = tmp_path / "large.txt"
    large.write_text("0123456789", encoding="utf-8")
    assert read_utf8_text(large, max_bytes=10) == "0123456789"
    with pytest.raises(FileReadError, match="exceeds limit"):
        read_utf8_text(large, max_bytes=5)

    loop_link = _make_symlink_loop(tmp_path)
    with pytest.raises(FileReadError) as loop_exc:
        read_utf8_text(loop_link)
    assert loop_exc.value.path == loop_link

    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "pipe.fifo"
        os.mkfifo(fifo)
        with pytest.raises(FileReadError, match="not a regular file"):
            read_utf8_text(fifo)

    if os.geteuid() != 0:
        unreadable = tmp_path / "unreadable.txt"
        unreadable.write_text("secret", encoding="utf-8")
        unreadable.chmod(0o000)
        try:
            with pytest.raises(FileReadError) as perm_exc:
                read_utf8_text(unreadable)
            assert perm_exc.value.path == unreadable
        finally:
            unreadable.chmod(0o644)

    bad_utf8 = tmp_path / "bad.bin"
    bad_utf8.write_bytes(b"\xff\xfe\x80")
    with pytest.raises(FileReadError) as decode_exc:
        read_utf8_text(bad_utf8)
    assert decode_exc.value.path == bad_utf8


def test_read_utf8_text_enforces_post_read_byte_limit() -> None:
    proc_version = Path("/proc/version")
    if not proc_version.exists():
        pytest.skip("procfs virtual file not available on this platform")

    with pytest.raises(FileReadError, match="exceeds limit 4 bytes") as exc_info:
        read_utf8_text(proc_version, max_bytes=4)
    assert exc_info.value.path == proc_version


def test_atomic_write_bytes_and_text_behavior_and_failure_cleanup(
    tmp_path: Path,
) -> None:
    nested = tmp_path / "a" / "b" / "data.bin"
    atomic_write_bytes(nested, b"\x00\x01\x02", create_parents=True)
    assert nested.read_bytes() == b"\x00\x01\x02"

    # Overwrite with create_parents=False when parent exists.
    atomic_write_bytes(nested, b"updated", create_parents=False)
    assert nested.read_bytes() == b"updated"

    # Missing parent fails when create_parents=False.
    missing_parent_dest = tmp_path / "no-such-dir" / "file.bin"
    with pytest.raises(FileNotFoundError):
        atomic_write_bytes(missing_parent_dest, b"x", create_parents=False)

    # Replacing an existing directory fails on os.replace and cleans up temp file.
    dir_dest = tmp_path / "occupied-dir"
    dir_dest.mkdir()
    with pytest.raises(IsADirectoryError):
        atomic_write_bytes(dir_dest, b"payload", create_parents=False)
    leftover_tmps = list(tmp_path.glob(".tmp-*"))
    assert leftover_tmps == []

    # atomic_write_text normalizes CRLF and CR to LF.
    text_dest = tmp_path / "text" / "lines.txt"
    atomic_write_text(text_dest, "one\r\ntwo\rthree\n", create_parents=True)
    assert text_dest.read_bytes() == b"one\ntwo\nthree\n"


def test_create_exclusive_text_semantics_and_failure_cleanup(tmp_path: Path) -> None:
    dest = tmp_path / "exclusive" / "created.txt"
    create_exclusive_text(dest, "first\r\nsecond\rthird\n", create_parents=True)
    assert dest.read_bytes() == b"first\nsecond\nthird\n"

    with pytest.raises(FileExistsError):
        create_exclusive_text(dest, "second\n", create_parents=False)
    assert dest.read_bytes() == b"first\nsecond\nthird\n"

    # Symlinks (both valid and dangling) must never be followed or overwritten.
    valid_link = dest.parent / "existing-link.txt"
    valid_link.symlink_to(dest)
    with pytest.raises(FileExistsError):
        create_exclusive_text(valid_link, "overwrite\n", create_parents=False)
    assert dest.read_bytes() == b"first\nsecond\nthird\n"

    dangling_target = dest.parent / "never-created.txt"
    dangling_link = dest.parent / "dangling-link.txt"
    dangling_link.symlink_to(dangling_target)
    with pytest.raises(FileExistsError):
        create_exclusive_text(dangling_link, "escape\n", create_parents=False)
    assert not dangling_target.exists()

    sibling = dest.parent / "sibling.txt"
    create_exclusive_text(sibling, "ok\n", create_parents=False)
    assert sibling.read_text(encoding="utf-8") == "ok\n"

    # Encoding failure during write unlinks the partially created file.
    failing = tmp_path / "fail-encode.txt"
    with pytest.raises(UnicodeEncodeError):
        create_exclusive_text(failing, "café", encoding="ascii", create_parents=False)
    assert not failing.exists()


def test_sha256_file_valid_and_missing(tmp_path: Path) -> None:
    payload = b"deterministic-hash-payload\n" * 100
    target = tmp_path / "digest.bin"
    target.write_bytes(payload)

    expected = hashlib.sha256(payload).hexdigest()
    assert sha256_file(target) == expected

    missing = tmp_path / "absent.bin"
    with pytest.raises(FileReadError) as exc_info:
        sha256_file(missing)
    assert exc_info.value.path == missing


def test_system_clock_provides_utc_datetime_and_epoch_ms() -> None:
    clock: Clock = SystemClock()
    before = datetime.now(UTC)
    now_dt = clock.now_utc()
    epoch_ms = clock.now_epoch_ms()
    after = datetime.now(UTC)

    assert now_dt.tzinfo == UTC
    assert before <= now_dt <= after
    assert isinstance(epoch_ms, int)
    assert abs(epoch_ms - int(now_dt.timestamp() * 1000)) < 5_000
