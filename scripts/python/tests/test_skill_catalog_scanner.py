"""Unit tests for bounded recursive scanning and symlink safety."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from lib.skill_catalog import (
    MAX_NESTING_DEPTH,
    PrecedenceKey,
    SkillFormat,
    SkillSource,
    SourceScope,
    scan_skill_root,
)

pytestmark = pytest.mark.unit


def _source(root: Path, label: str = "project") -> SkillSource:
    return SkillSource(
        root=root,
        scope=SourceScope.OPENCODE_PROJECT,
        source_label=label,
        precedence=PrecedenceKey(50, 1, 1),
    )


def test_scan_supports_standalone_nested_depth_and_stops_inside_skill(
    tmp_path: Path,
) -> None:
    """Scan root *.md, nested SKILL.md up to depth 6, and stop at depth 7."""
    root = tmp_path / "skills"
    root.mkdir()

    # Standalone root markdown + ignored SKILL.md at root + ignored txt/hidden.
    (root / "review.md").write_text("# Review\n", encoding="utf-8")
    (root / "SKILL.md").write_text("# Ignored root SKILL\n", encoding="utf-8")
    (root / "notes.txt").write_text("ignored\n", encoding="utf-8")
    (root / ".hidden").mkdir()
    (root / ".hidden" / "SKILL.md").write_text("# Hidden\n", encoding="utf-8")
    (root / "node_modules" / "pkg").mkdir(parents=True)
    (root / "node_modules" / "pkg" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    # Skill dir with nested child SKILL.md that must NOT be scanned.
    top_skill = root / "git-release"
    (top_skill / "nested-ignored").mkdir(parents=True)
    (top_skill / "SKILL.md").write_text("# Top\n", encoding="utf-8")
    (top_skill / "nested-ignored" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    # Grouping directory containing ignored nested standalone .md and a skill.
    group = root / "teams" / "release"
    group.mkdir(parents=True)
    (root / "teams" / "not-a-skill.md").write_text(
        "# Ignore\n", encoding="utf-8"
    )
    (group / "SKILL.md").write_text("# Release\n", encoding="utf-8")

    # Depth 6 (a/b/c/d/e/f/SKILL.md) discovered; depth 7 ignored.
    assert MAX_NESTING_DEPTH == 6
    depth6 = root / "d1" / "d2" / "d3" / "d4" / "d5" / "at-six"
    depth6.mkdir(parents=True)
    (depth6 / "SKILL.md").write_text("# Depth 6\n", encoding="utf-8")

    depth7 = root / "e1" / "e2" / "e3" / "e4" / "e5" / "e6" / "at-seven"
    depth7.mkdir(parents=True)
    (depth7 / "SKILL.md").write_text("# Depth 7\n", encoding="utf-8")

    result = scan_skill_root(_source(root))
    assert result.errors == ()
    assert result.diagnostics == ()
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert set(by_id) == {"review", "git-release", "release", "at-six"}
    assert by_id["review"].skill_format is SkillFormat.STANDALONE
    assert by_id["git-release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["at-six"].skill_format is SkillFormat.DIRECTORY


def test_scan_follows_valid_external_symlinks_and_detects_cycles(
    tmp_path: Path,
) -> None:
    """Allow external skill symlinks, shared targets, and reject cycles."""
    external = tmp_path / "external"
    ext_dir = external / "real-skill"
    ext_dir.mkdir(parents=True)
    (ext_dir / "SKILL.md").write_text("# External\n", encoding="utf-8")
    ext_md = external / "real-standalone.md"
    ext_md.write_text("# Standalone\n", encoding="utf-8")

    root = tmp_path / "skills"
    root.mkdir()
    (root / "linked-a").symlink_to(ext_dir)
    (root / "linked-b").symlink_to(ext_dir)
    (root / "linked-doc.md").symlink_to(ext_md)

    # Grouping symlink loop back to root.
    loop_group = root / "group"
    loop_group.mkdir()
    (loop_group / "back-to-root").symlink_to(root)

    result = scan_skill_root(_source(root))
    ids = {entry.skill_id for entry in result.entries}
    assert ids == {"linked-a", "linked-b", "linked-doc"}
    assert any("symlink cycle" in str(err) for err in result.errors)


def test_scan_root_and_entry_error_conditions(tmp_path: Path) -> None:
    """Report builtin, missing, broken symlink, non-dir, and read errors."""
    builtin = scan_skill_root(_source(tmp_path, label="builtin"))
    assert any("built-in" in str(err) for err in builtin.errors)

    missing = scan_skill_root(_source(tmp_path / "absent"))
    assert missing.errors == ()
    assert any("does not exist" in d for d in missing.diagnostics)

    broken_root = tmp_path / "broken-root"
    broken_root.symlink_to(tmp_path / "nowhere")
    broken_res = scan_skill_root(_source(broken_root))
    assert any("broken symlink" in str(err) for err in broken_res.errors)

    plain_file = tmp_path / "file.txt"
    plain_file.write_text("hi", encoding="utf-8")
    not_dir = scan_skill_root(_source(plain_file))
    assert any("not a directory" in str(err) for err in not_dir.errors)

    root = tmp_path / "skills"
    root.mkdir()
    (root / "broken-child").symlink_to(tmp_path / "missing-child")
    bad_md_dir = root / "bad-md-link"
    bad_md_dir.mkdir()
    (bad_md_dir / "SKILL.md").symlink_to(tmp_path / "missing-skill-md")
    dir_as_md = root / "dir-as-skill-md"
    (dir_as_md / "SKILL.md").mkdir(parents=True)

    scan_res = scan_skill_root(_source(root))
    joined = " | ".join(str(err) for err in scan_res.errors)
    assert "cannot resolve path" in joined
    assert "not a regular file" in joined

    with patch.object(Path, "iterdir", side_effect=OSError("blocked")):
        unreadable = scan_skill_root(_source(root))
        assert any(
            "cannot read search root" in str(e) for e in unreadable.errors
        )
