"""Unit tests for bounded symlink-safe OpenCode V2 filesystem scanning."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

from lib.skill_catalog import (
    MAX_NESTING_DEPTH,
    PrecedenceKey,
    SearchRootError,
    SkillFormat,
    SkillSource,
    SourceScope,
    SourceTier,
    scan_skill_root,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _make_source(
    root: Path,
    *,
    label: str = "project",
    scope: SourceScope = SourceScope.OPENCODE_PROJECT,
    precedence: PrecedenceKey | None = None,
) -> SkillSource:
    return SkillSource(
        root=root,
        scope=scope,
        source_label=label,
        precedence=precedence or PrecedenceKey(SourceTier.PROJECT_OPENCODE, 1, 0),
    )


def test_scan_skill_root_layouts_nesting_and_max_depth_truncation(
    tmp_path: Path,
) -> None:
    root = tmp_path / "skills"
    root.mkdir()

    (root / "review.md").write_text("# Review\n", encoding="utf-8")
    (root / "SKILL.md").write_text("# Ignored root SKILL\n", encoding="utf-8")
    (root / "notes.txt").write_text("ignored\n", encoding="utf-8")

    (root / ".hidden").mkdir()
    (root / ".hidden" / "SKILL.md").write_text("# Hidden\n", encoding="utf-8")
    (root / "node_modules" / "pkg").mkdir(parents=True)
    (root / "node_modules" / "pkg" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )
    (root / "__pycache__" / "mod").mkdir(parents=True)
    (root / "__pycache__" / "mod" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    os.mkfifo(root / "event-pipe")

    top_skill = root / "git-release"
    (top_skill / "nested-child").mkdir(parents=True)
    (top_skill / "SKILL.md").write_text("# Top\n", encoding="utf-8")
    (top_skill / "nested-child" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    nested_skill = root / "teams" / "release"
    nested_skill.mkdir(parents=True)
    (root / "teams" / "not-standalone.md").write_text("# Ignored\n", encoding="utf-8")
    (nested_skill / "SKILL.md").write_text("# Release\n", encoding="utf-8")

    assert MAX_NESTING_DEPTH == 6
    depth6_skill = root / "d1" / "d2" / "d3" / "d4" / "d5" / "at-six"
    depth6_skill.mkdir(parents=True)
    (depth6_skill / "SKILL.md").write_text("# Depth 6\n", encoding="utf-8")

    depth7_skill = root / "e1" / "e2" / "e3" / "e4" / "e5" / "e6" / "at-seven"
    depth7_skill.mkdir(parents=True)
    (depth7_skill / "SKILL.md").write_text("# Depth 7\n", encoding="utf-8")

    result = scan_skill_root(_make_source(root))
    assert result.errors == ()
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert set(by_id) == {"review", "git-release", "release", "at-six"}
    assert by_id["review"].skill_format is SkillFormat.STANDALONE
    assert by_id["git-release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["at-six"].skill_format is SkillFormat.DIRECTORY
    assert len(result.diagnostics) == 1
    assert f"max depth ({MAX_NESTING_DEPTH})" in result.diagnostics[0]


def test_scan_skill_root_symlinked_root_preserves_logical_path(
    tmp_path: Path,
) -> None:
    real_root = tmp_path / "real-skills"
    (real_root / "deploy").mkdir(parents=True)
    (real_root / "deploy" / "SKILL.md").write_text("# Deploy\n", encoding="utf-8")
    (real_root / "quick.md").write_text("# Quick\n", encoding="utf-8")

    link_root = tmp_path / "linked-skills"
    link_root.symlink_to(real_root)

    result = scan_skill_root(_make_source(link_root))
    assert result.errors == ()
    assert result.diagnostics == ()
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert by_id["deploy"].logical_path == link_root / "deploy" / "SKILL.md"
    assert by_id["deploy"].path == (real_root / "deploy" / "SKILL.md").resolve()
    assert by_id["quick"].logical_path == link_root / "quick.md"
    assert by_id["quick"].path == (real_root / "quick.md").resolve()


def test_scan_skill_root_symlinks_cycles_and_broken_entries(tmp_path: Path) -> None:
    external = tmp_path / "external"
    ext_dir = external / "real-skill"
    ext_dir.mkdir(parents=True)
    (ext_dir / "SKILL.md").write_text("# External\n", encoding="utf-8")
    ext_md = external / "standalone.md"
    ext_md.write_text("# Standalone\n", encoding="utf-8")

    root = tmp_path / "skills"
    root.mkdir()

    (root / "linked-a").symlink_to(ext_dir)
    (root / "linked-b").symlink_to(ext_dir)
    (root / "linked-doc.md").symlink_to(ext_md)

    (root / "broken-child").symlink_to(tmp_path / "missing-target")

    loop_a = root / "loop-a"
    loop_b = root / "loop-b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)

    group = root / "group"
    group.mkdir()
    (group / "back-to-root").symlink_to(root)

    broken_md_dir = root / "broken-skill-md"
    broken_md_dir.mkdir()
    (broken_md_dir / "SKILL.md").symlink_to(tmp_path / "missing-skill-md")

    dir_as_md = root / "dir-as-skill-md"
    (dir_as_md / "SKILL.md").mkdir(parents=True)

    result = scan_skill_root(_make_source(root))
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert set(by_id) == {"linked-a", "linked-b", "linked-doc"}

    reasons = [str(err) for err in result.errors]
    assert any("broken-child" in r for r in reasons)
    assert any("loop-a" in r for r in reasons)
    assert any("symlink cycle detected" in r for r in reasons)
    assert any("broken-skill-md" in r for r in reasons)
    assert any("SKILL.md is not a regular file" in r for r in reasons)


def test_scan_skill_root_root_level_errors_and_unreadable_directory(
    tmp_path: Path,
) -> None:
    builtin = scan_skill_root(_make_source(tmp_path, label="builtin"))
    assert len(builtin.errors) == 1
    assert isinstance(builtin.errors[0], SearchRootError)
    assert "built-in" in builtin.errors[0].reason

    loop_root_a = tmp_path / "loop-root-a"
    loop_root_b = tmp_path / "loop-root-b"
    loop_root_a.symlink_to(loop_root_b)
    loop_root_b.symlink_to(loop_root_a)
    loop_res = scan_skill_root(_make_source(loop_root_a))
    assert len(loop_res.errors) == 1
    assert "cannot resolve path" in str(loop_res.errors[0])

    broken_root = tmp_path / "broken-root"
    broken_root.symlink_to(tmp_path / "nowhere")
    broken_res = scan_skill_root(_make_source(broken_root))
    assert len(broken_res.errors) == 1
    assert "broken symlink" in str(broken_res.errors[0])

    missing = scan_skill_root(_make_source(tmp_path / "absent"))
    assert missing.entries == ()
    assert missing.errors == ()
    assert len(missing.diagnostics) == 1
    assert "does not exist" in missing.diagnostics[0]

    reg_file = tmp_path / "not-a-dir.txt"
    reg_file.write_text("hello\n", encoding="utf-8")
    file_res = scan_skill_root(_make_source(reg_file))
    assert len(file_res.errors) == 1
    assert "not a directory" in str(file_res.errors[0])

    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o000)
    try:
        locked_res = scan_skill_root(_make_source(locked))
    finally:
        locked.chmod(0o755)
    assert len(locked_res.errors) == 1
    assert "cannot read search root" in str(locked_res.errors[0])
