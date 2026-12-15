"""Unit tests for lib.skill_catalog and cli.collect_skills callback."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from cli.collect_skills import main as collect_main
from lib.skill_catalog import (
    CatalogDiscoveryError,
    Skill,
    SkillClass,
    SkillIndex,
    collect_skills,
    discover_all_skills,
    discover_skills_from_root,
    extract_frontmatter,
    parse_skill_md,
)

pytestmark = pytest.mark.unit


def _write_skill(
    root: Path,
    name: str,
    *,
    skill_class: str = "operation",
    supports: list[str] | None = None,
    version: str = "",
) -> Path:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        f"name: {name}",
        f"description: Skill {name}.",
        "selection:",
        "  role: owner",
        "  tags:",
        "    actions: [run]",
    ]
    if supports:
        lines.append(f"  supports: [{', '.join(supports)}]")
    lines.append(f"class: {skill_class}")
    if version:
        lines.append(f'version: "{version}"')
    lines.extend(["---", f"# {name}", ""])
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text("\n".join(lines), encoding="utf-8")
    return skill_file


def test_skill_class_enum_and_skill_index_precedence() -> None:
    """Enforce five skill classes and deterministic shadowing warnings."""
    assert {c.value for c in SkillClass} == {
        "operation",
        "delegated",
        "inline",
        "planning",
        "documentation",
    }

    index = SkillIndex()
    low = Skill(
        name="alpha",
        description="Low",
        class_="operation",
        path="/cfg/.agents/skills/alpha/SKILL.md",
        source="global",
        version="1.0",
        metadata={"k": "v"},
    )
    high = Skill(
        name="alpha",
        description="High",
        class_="operation",
        path="/proj/.opencode/skills/alpha/SKILL.md",
        source="project",
    )
    index.add(low)
    index.add(high)
    index.add(low)
    assert len(index.warnings) == 2
    assert index.resolve() == [high]
    assert low.to_dict()["version"] == "1.0"
    assert low.to_dict()["metadata"] == {"k": "v"}
    assert json.loads(index.to_json(("operation",)))[0]["name"] == "alpha"
    assert json.loads(index.to_json(("documentation",))) == []


def test_extract_frontmatter_and_parse_skill_md_edge_cases(
    tmp_path: Path,
) -> None:
    """Handle missing fences, empty YAML, non-mapping YAML, and valid files."""
    no_fence = tmp_path / "a.md"
    no_fence.write_text("# Title\n", encoding="utf-8")
    assert extract_frontmatter(no_fence) is None
    assert parse_skill_md(no_fence, "extra") is None

    unclosed = tmp_path / "b.md"
    unclosed.write_text("---\nname: x\n", encoding="utf-8")
    assert extract_frontmatter(unclosed) is None

    empty_fm = tmp_path / "c.md"
    empty_fm.write_text("---\n---\n", encoding="utf-8")
    assert extract_frontmatter(empty_fm) == {}
    assert parse_skill_md(empty_fm, "extra") is None

    list_fm = tmp_path / "d.md"
    list_fm.write_text("---\n- a\n- b\n---\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a mapping"):
        extract_frontmatter(list_fm)
    assert parse_skill_md(list_fm, "extra") is None

    good = _write_skill(tmp_path / "s", "good-skill", version="2.0")
    parsed = parse_skill_md(good, "project")
    assert parsed is not None
    assert parsed.name == "good-skill"
    assert parsed.version == "2.0"


def test_discover_skills_from_root_errors_and_symlink_containment(
    tmp_path: Path,
) -> None:
    """Reject builtin, non-dir, escaping symlinks, and unreadable roots."""
    index = SkillIndex()
    diags: list[str] = []

    discover_skills_from_root(tmp_path, "builtin", index, diagnostics=diags)
    discover_skills_from_root(
        tmp_path / "missing", "extra", index, diagnostics=diags
    )
    assert any("does not exist" in d for d in diags)

    plain_file = tmp_path / "not-a-dir"
    plain_file.write_text("hi", encoding="utf-8")
    discover_skills_from_root(plain_file, "extra", index)

    root = tmp_path / "skills"
    root.mkdir()
    (root / ".hidden").mkdir()
    (root / "stray.txt").write_text("x", encoding="utf-8")
    (root / "empty-dir").mkdir()

    # Broken dir symlink
    (root / "broken-link").symlink_to(tmp_path / "does-not-exist")
    # Escaping dir symlink
    outside = tmp_path / "outside-skill"
    outside.mkdir()
    (root / "escape-dir").symlink_to(outside)
    # Symlink to a plain file inside root (not a dir)
    inner_file = root / "inner.txt"
    inner_file.write_text("x", encoding="utf-8")
    (root / "link-to-file").symlink_to(inner_file)
    # Broken SKILL.md symlink
    broken_skill = root / "broken-md"
    broken_skill.mkdir()
    (broken_skill / "SKILL.md").symlink_to(tmp_path / "missing-md")
    # Escaping SKILL.md symlink
    outside_md = tmp_path / "outside.md"
    outside_md.write_text("---\nname: x\n---\n", encoding="utf-8")
    escape_md = root / "escape-md"
    escape_md.mkdir()
    (escape_md / "SKILL.md").symlink_to(outside_md)
    # Missing frontmatter
    no_fm = root / "no-fm"
    no_fm.mkdir()
    (no_fm / "SKILL.md").write_text("# No frontmatter\n", encoding="utf-8")

    discover_skills_from_root(root, "extra", index)
    errs = " | ".join(index.errors)
    assert "built-in" in errs
    assert "not a directory" in errs
    assert "cannot resolve" in errs
    assert "escapes search root" in errs
    assert "invalid symlink" in errs
    assert "missing frontmatter" in errs

    with patch.object(Path, "iterdir", side_effect=OSError("blocked")):
        err_index = SkillIndex()
        discover_skills_from_root(root, "extra", err_index)
        assert any("cannot read search root" in e for e in err_index.errors)


def test_discover_all_skills_precedence_archive_and_finalization(
    tmp_path: Path,
) -> None:
    """Resolve project/global/archive roots and fail on ties or bad supports."""
    proj = tmp_path / "proj"
    cfg = tmp_path / "cfg"
    _write_skill(proj / ".opencode" / "skills", "alpha")
    _write_skill(cfg / "skills", "alpha")
    _write_skill(cfg / "archive" / "skills", "archived-one")

    out = collect_skills(
        project_root=proj,
        config_dir=cfg,
        include_archive=True,
    )
    assert [s.name for s in out.skills] == ["alpha", "archived-one"]
    assert out.warnings

    # Equal-precedence collision fails finalization.
    dup1 = tmp_path / "extra1"
    dup2 = tmp_path / "extra2"
    _write_skill(dup1, "dup-skill")
    _write_skill(dup2, "dup-skill")
    with pytest.raises(CatalogDiscoveryError, match="equal-precedence"):
        discover_all_skills(
            SkillIndex(),
            project_root=tmp_path / "empty-proj",
            config_dir=tmp_path / "empty-cfg",
            extra_paths=[dup1, dup2],
        )

    # Unresolved supports target fails finalization.
    bad_sup = tmp_path / "bad-sup"
    _write_skill(bad_sup, "orphan", supports=["nonexistent-skill"])
    with pytest.raises(CatalogDiscoveryError, match="unresolved skill"):
        discover_all_skills(
            SkillIndex(),
            project_root=tmp_path / "empty-proj",
            config_dir=tmp_path / "empty-cfg",
            extra_paths=[bad_sup],
        )


def test_collect_skills_cli_callback_stdout_file_and_verbose(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exercise cli.collect_skills callback directly for stdout/file/errors."""
    assert collect_main.callback is not None
    proj = tmp_path / "proj"
    cfg = tmp_path / "cfg"
    _write_skill(proj / ".opencode" / "skills", "alpha")
    _write_skill(cfg / "skills", "alpha")

    collect_main.callback(
        project_root=str(proj),
        config_dir=str(cfg),
        extra_paths=(str(tmp_path / "absent-extra"),),
        include_archive=False,
        class_filters=("operation",),
        verbose=True,
        output=None,
    )
    cap = capsys.readouterr()
    assert json.loads(cap.out)[0]["name"] == "alpha"
    assert "[collect-skills] Warning:" in cap.err
    assert "Warning: Shadowing" in cap.err

    dest = tmp_path / "out.json"
    collect_main.callback(
        project_root=str(proj),
        config_dir=str(cfg),
        extra_paths=(),
        include_archive=False,
        class_filters=(),
        verbose=False,
        output=str(dest),
    )
    assert json.loads(dest.read_text(encoding="utf-8"))[0]["name"] == "alpha"

    with pytest.raises(SystemExit) as exc:
        collect_main.callback(
            project_root=str(proj),
            config_dir=str(cfg),
            extra_paths=(str(dest),),
            include_archive=False,
            class_filters=(),
            verbose=False,
            output=None,
        )
    assert exc.value.code == 1
    assert "Error:" in capsys.readouterr().err
