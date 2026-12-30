"""Unit tests for lib.skill_catalog orchestration and cli.collect_skills."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cli.collect_skills import _default_config_dir
from cli.collect_skills import main as collect_main
from lib.skill_catalog import (
    CatalogDiscoveryError,
    SkillCollisionError,
    SkillIndex,
    UnresolvedSupportError,
    collect_skills,
    discover_all_skills,
    discover_skills_from_root,
)

pytestmark = pytest.mark.unit


def _write_classified(
    root: Path,
    rel_dir: str,
    *,
    name: str | None = None,
    skill_class: str = "operation",
    supports: list[str] | None = None,
    version: str = "",
) -> Path:
    skill_dir = root / rel_dir
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_name = name or skill_dir.name
    lines = [
        "---",
        f"name: {skill_name}",
        f"description: Skill {skill_name}.",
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
    lines.extend(["---", f"# {skill_name}", ""])
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text("\n".join(lines), encoding="utf-8")
    return skill_file


def test_discover_all_skills_v2_precedence_and_third_party_coexistence(
    tmp_path: Path,
) -> None:
    """Verify full V2 precedence, ancestor overrides, and third-party skills."""
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    system = tmp_path / "etc" / "opencode"
    repo = home / "work" / "repo"
    pkg = repo / "packages" / "api"
    cfg_skills = tmp_path / "cfg-skills"

    # Precedence chain for 'shared':
    # ~/.claude < proj/.claude < ~/.agents < ~/.config/opencode < proj/.opencode
    _write_classified(home / ".claude" / "skills", "shared", version="1")
    _write_classified(repo / ".claude" / "skills", "shared", version="2")
    _write_classified(home / ".agents" / "skills", "shared", version="3")
    _write_classified(cfg / "skills", "shared", version="4")
    _write_classified(repo / ".opencode" / "skills", "shared", version="5")
    _write_classified(pkg / ".opencode" / "skills", "shared", version="6")

    # Config-declared skill overrides project .opencode/skills.
    _write_classified(pkg / ".opencode" / "skills", "cfg-win", version="1")
    _write_classified(cfg_skills, "cfg-win", version="2")
    (pkg / "opencode.jsonc").write_text(
        json.dumps({"skills": [str(cfg_skills)]}), encoding="utf-8"
    )

    # Third-party uncategorized standalone skill in ~/.agents/skills.
    (home / ".agents" / "skills" / "third-party.md").write_text(
        "---\nname: Third Party\ndescription: External.\n---\n# Ext\n",
        encoding="utf-8",
    )

    # Archive skill included only when include_archive=True.
    _write_classified(cfg / "archive" / "skills", "archived-op")

    out = collect_skills(
        project_root=pkg,
        config_dir=cfg,
        include_archive=True,
        home_dir=home,
        system_dir=system,
    )
    by_id = {skill.id: skill for skill in out.skills}
    assert by_id["shared"].version == "6"
    assert by_id["cfg-win"].version == "2"
    assert by_id["third-party"].class_ is None
    assert by_id["third-party"].name == "Third Party"
    assert "archived-op" in by_id
    assert out.warnings

    # --class filtering excludes uncategorized third-party skills cleanly.
    ops = collect_skills(
        project_root=pkg,
        config_dir=cfg,
        home_dir=home,
        system_dir=system,
        class_filters=("operation",),
    )
    assert [s.id for s in ops.skills] == ["cfg-win", "shared"]


def test_same_root_nested_collision_extra_collision_and_bad_supports(
    tmp_path: Path,
) -> None:
    """Fail closed on same-root ID collisions, extra ties, and bad supports."""
    home = tmp_path / "home"
    cfg = tmp_path / "empty-cfg"
    sys_dir = tmp_path / "empty-sys"

    # Two nested dirs in one root derive identical id 'release'.
    same_root = tmp_path / "same-root"
    _write_classified(same_root, "teams/a/release")
    _write_classified(same_root, "teams/b/release")
    with pytest.raises(SkillCollisionError, match="release"):
        discover_all_skills(
            SkillIndex(),
            project_root=tmp_path / "empty-proj",
            config_dir=cfg,
            extra_paths=[same_root],
            home_dir=home,
            system_dir=sys_dir,
        )

    # Equal-precedence --extra-paths collision.
    dup1 = tmp_path / "extra1"
    dup2 = tmp_path / "extra2"
    _write_classified(dup1, "dup-skill")
    _write_classified(dup2, "dup-skill")
    with pytest.raises(SkillCollisionError, match="dup-skill"):
        discover_all_skills(
            SkillIndex(),
            project_root=tmp_path / "empty-proj",
            config_dir=cfg,
            extra_paths=[dup1, dup2],
            home_dir=home,
            system_dir=sys_dir,
        )

    # Broken symlink in opencode.json fails closed via SearchRootError.
    broken_proj = tmp_path / "broken-cfg-proj"
    broken_proj.mkdir()
    broken_link = broken_proj / "broken-skills-link"
    broken_link.symlink_to(tmp_path / "does-not-exist")
    (broken_proj / "opencode.json").write_text(
        json.dumps({"skills": ["./broken-skills-link"]}), encoding="utf-8"
    )
    with pytest.raises(CatalogDiscoveryError, match="broken symlink"):
        discover_all_skills(
            SkillIndex(),
            project_root=broken_proj,
            config_dir=cfg,
            home_dir=home,
            system_dir=sys_dir,
        )

    # Unresolved supports target.
    bad_sup = tmp_path / "bad-sup"
    _write_classified(bad_sup, "orphan", supports=["nonexistent"])
    with pytest.raises(UnresolvedSupportError, match="nonexistent"):
        discover_all_skills(
            SkillIndex(),
            project_root=tmp_path / "empty-proj",
            config_dir=cfg,
            extra_paths=[bad_sup],
            home_dir=home,
            system_dir=sys_dir,
        )


def test_discover_skills_from_root_string_label_and_parse_error(
    tmp_path: Path,
) -> None:
    """Exercise string-label coercion and malformed skill aggregation."""
    root = tmp_path / "skills"
    (root / "broken").mkdir(parents=True)
    (root / "broken" / "SKILL.md").write_text(
        "---\nname: [broken\n---\n", encoding="utf-8"
    )
    index = SkillIndex()
    diags: list[str] = []
    discover_skills_from_root(root, "extra", index, diagnostics=diags)
    assert len(index.errors) == 1
    with pytest.raises(CatalogDiscoveryError, match="invalid skill metadata"):
        index.finalize()


def test_collect_skills_cli_callback_stdout_file_and_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise cli.collect_skills callback directly for stdout/file/errors."""
    assert collect_main.callback is not None
    home = tmp_path / "home"
    proj = home / "proj"
    cfg = home / ".config" / "opencode"
    _write_classified(proj / ".opencode" / "skills", "alpha")
    _write_classified(cfg / "skills", "alpha")
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
    assert _default_config_dir() == cfg

    collect_main.callback(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(tmp_path / "absent-extra",),
        include_archive=False,
        no_config_sources=False,
        class_filters=("operation",),
        verbose=True,
        output=None,
    )
    cap = capsys.readouterr()
    payload = json.loads(cap.out)
    assert payload[0]["id"] == "alpha"
    assert "[collect-skills] Warning:" in cap.err
    assert "Warning: Shadowing" in cap.err

    dest = tmp_path / "out.json"
    collect_main.callback(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(),
        include_archive=False,
        no_config_sources=True,
        class_filters=(),
        verbose=False,
        output=dest,
    )
    assert json.loads(dest.read_text(encoding="utf-8"))[0]["id"] == "alpha"

    with pytest.raises(SystemExit) as exc:
        collect_main.callback(
            project_root=proj,
            config_dir=cfg,
            extra_paths=(dest,),
            include_archive=False,
            no_config_sources=False,
            class_filters=(),
            verbose=False,
            output=None,
        )
    assert exc.value.code == 1
    assert "Error:" in capsys.readouterr().err
