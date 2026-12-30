"""Unit tests for domain models, serialization, SkillIndex, and discovery."""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest

from lib.skill_catalog import (
    CatalogDiscoveryError,
    PrecedenceKey,
    Skill,
    SkillClass,
    SkillCollisionError,
    SkillFormat,
    SkillIndex,
    SourceScope,
    SourceTier,
    UnresolvedSupportError,
    collect_skills,
    default_precedence_for_scope,
    discover_all_skills,
    discover_skills_from_root,
    scope_for_source_label,
    serialize_skill,
)
from lib.skill_metadata import SelectionProfile, SelectionTags, SkillRole

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _strict_skill_md(
    *,
    name: str,
    description: str = "Execute a scoped operation.",
    skill_class: str = "operation",
    role: str = "owner",
) -> str:
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {description}\n"
        f"class: {skill_class}\n"
        "selection:\n"
        f"  role: {role}\n"
        "  tags:\n"
        "    actions:\n"
        "      - execute\n"
        "---\n"
        f"# {name}\n"
    )


def test_models_scope_precedence_immutability_and_serialization() -> None:
    for scope in SourceScope:
        assert isinstance(default_precedence_for_scope(scope), PrecedenceKey)

    assert scope_for_source_label("global") is SourceScope.OPENCODE_GLOBAL
    assert scope_for_source_label("project") is SourceScope.OPENCODE_PROJECT
    assert scope_for_source_label("unknown-label") is SourceScope.EXTRA

    raw_meta: dict[str, object] = {"owner": "platform"}
    skill_full = Skill(
        id="full-skill",
        name="full-skill",
        description="Full metadata skill.",
        selection=SelectionProfile(
            role=SkillRole.OWNER,
            tags=SelectionTags(actions=("run",)),
        ),
        class_=SkillClass.OPERATION,
        path="/workspace/full-skill/SKILL.md",
        source="project",
        scope=SourceScope.OPENCODE_PROJECT,
        skill_format=SkillFormat.DIRECTORY,
        autoinvoke=False,
        version="1.2.3",
        license="MIT",
        compatibility="opencode>=2",
        permission="read-only",
        metadata=raw_meta,
    )
    assert isinstance(skill_full.metadata, MappingProxyType)
    raw_meta["mutated"] = True
    assert "mutated" not in skill_full.metadata

    payload = skill_full.to_dict()
    assert payload == serialize_skill(skill_full)
    assert payload["id"] == "full-skill"
    assert payload["class"] == "operation"
    assert payload["autoinvoke"] is False
    assert payload["version"] == "1.2.3"
    assert payload["license"] == "MIT"
    assert payload["compatibility"] == "opencode>=2"
    assert payload["permission"] == "read-only"
    assert payload["metadata"] == {"owner": "platform"}

    skill_min = Skill(
        id="ext-skill",
        name="External Skill",
        metadata=MappingProxyType({}),
    )
    assert skill_min.to_dict() == {
        "id": "ext-skill",
        "name": "External Skill",
        "description": "",
        "selection": {},
        "class": "",
        "path": "",
        "source": "",
    }


def test_skill_index_precedence_filtering_json_and_finalize() -> None:
    index = SkillIndex()
    low = Skill(
        id="alpha",
        name="alpha",
        class_=SkillClass.DOCUMENTATION,
        path="/global/alpha/SKILL.md",
        source="global",
        scope=SourceScope.OPENCODE_GLOBAL,
    )
    high = Skill(
        id="alpha",
        name="alpha",
        class_=SkillClass.OPERATION,
        path="/project/alpha/SKILL.md",
        source="project",
        scope=SourceScope.OPENCODE_PROJECT,
    )
    lower_late = Skill(
        id="alpha",
        name="alpha",
        class_=SkillClass.DOCUMENTATION,
        path="/archive/alpha/SKILL.md",
        source="archive",
        scope=SourceScope.ARCHIVE,
    )
    helper = Skill(
        id="beta",
        name="beta",
        selection=SelectionProfile(
            role=SkillRole.SUPPORT,
            tags=SelectionTags(actions=("assist",)),
            supports=("alpha",),
        ),
        class_=SkillClass.PLANNING,
        path="/project/beta/SKILL.md",
        source="project",
        scope=SourceScope.OPENCODE_PROJECT,
    )

    index.add(low)
    index.add(high)
    index.add(lower_late)
    index.add(helper, precedence=PrecedenceKey(SourceTier.PROJECT_OPENCODE, 2, 0))

    assert len(index.warnings) == 2
    assert "replaced by" in index.warnings[0]
    assert "hidden by" in index.warnings[1]
    assert [s.id for s in index.resolve()] == ["alpha", "beta"]
    assert len(index.candidates["alpha"]) == 3
    assert [s.id for s in index.filter_by_classes(["operation"])] == ["alpha"]
    assert [s.id for s in index.filter_by_classes([SkillClass.PLANNING])] == ["beta"]
    assert [item["id"] for item in json.loads(index.to_json())] == ["alpha", "beta"]
    assert [item["id"] for item in json.loads(index.to_json(("operation",)))] == [
        "alpha"
    ]
    index.finalize()


def test_skill_index_finalize_collision_unresolved_support_and_aggregation() -> None:
    collision_idx = SkillIndex()
    tie_rank = PrecedenceKey(SourceTier.PROJECT_OPENCODE, 1, 0)
    collision_idx.add(
        Skill(id="dup", name="dup", path="/a/dup/SKILL.md", source="project"),
        precedence=tie_rank,
    )
    collision_idx.add(
        Skill(id="dup", name="dup", path="/b/dup/SKILL.md", source="project"),
        precedence=tie_rank,
    )
    collision_idx.add(
        Skill(id="dup", name="dup", path="/c/dup/SKILL.md", source="global"),
        precedence=PrecedenceKey(SourceTier.SYSTEM_AND_GLOBAL, 0, 2),
    )
    with pytest.raises(SkillCollisionError) as col_exc:
        collision_idx.finalize()
    assert col_exc.value.skill_id == "dup"
    assert col_exc.value.paths == ("/a/dup/SKILL.md", "/b/dup/SKILL.md")

    support_idx = SkillIndex()
    support_idx.add(
        Skill(
            id="helper",
            name="helper",
            selection=SelectionProfile(
                role=SkillRole.SUPPORT,
                tags=SelectionTags(actions=("assist",)),
                supports=("missing-owner",),
            ),
            class_=SkillClass.PLANNING,
        )
    )
    with pytest.raises(UnresolvedSupportError) as sup_exc:
        support_idx.finalize()
    assert sup_exc.value.skill_id == "helper"
    assert sup_exc.value.target == "missing-owner"

    multi_idx = SkillIndex()
    multi_idx.add_error("raw failure message")
    multi_idx.add_error(CatalogDiscoveryError("typed failure message"))
    assert multi_idx.errors == ["raw failure message", "typed failure message"]
    with pytest.raises(CatalogDiscoveryError) as multi_exc:
        multi_idx.finalize()
    assert "raw failure message; typed failure message" in str(multi_exc.value)


def test_discovery_from_root_all_and_collect_skills(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    proj = tmp_path / "project"
    extra_a = tmp_path / "extra-a"
    extra_b = tmp_path / "extra-b"
    missing_extra = tmp_path / "missing-extra"

    (proj / ".opencode" / "skills" / "op-one").mkdir(parents=True)
    (proj / ".opencode" / "skills" / "op-one" / "SKILL.md").write_text(
        _strict_skill_md(name="op-one", skill_class="operation"),
        encoding="utf-8",
    )
    (extra_a / "shared").mkdir(parents=True)
    (extra_a / "shared" / "SKILL.md").write_text(
        _strict_skill_md(
            name="shared",
            description="From extra A.",
            skill_class="documentation",
            role="reference",
        ),
        encoding="utf-8",
    )
    (extra_b / "shared").mkdir(parents=True)
    (extra_b / "shared" / "SKILL.md").write_text(
        _strict_skill_md(
            name="shared",
            description="From extra B.",
            skill_class="planning",
            role="reference",
        ),
        encoding="utf-8",
    )

    bad_root = tmp_path / "bad-root"
    bad_root.mkdir()
    (bad_root / "broken-link").symlink_to(tmp_path / "nowhere")
    (bad_root / "malformed.md").write_text("---\nname: 999\n---\n", encoding="utf-8")
    err_index = SkillIndex()
    discover_skills_from_root(bad_root, "extra", err_index)
    assert len(err_index.errors) == 2

    output = collect_skills(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(extra_a, extra_b, missing_extra),
        include_config_sources=False,
        home_dir=home,
        system_dir=tmp_path / "no-sys",
    )
    by_id = {skill.id: skill for skill in output.skills}
    assert set(by_id) == {"op-one", "shared"}
    assert by_id["shared"].description == "From extra B."
    assert any("Shadowing 'shared'" in w for w in output.warnings)
    assert any("does not exist" in d for d in output.diagnostics)

    filtered = collect_skills(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(extra_a, extra_b),
        include_config_sources=False,
        home_dir=home,
        system_dir=tmp_path / "no-sys",
        class_filters=("operation",),
    )
    assert [s.id for s in filtered.skills] == ["op-one"]
    assert [item["id"] for item in json.loads(filtered.json_text)] == ["op-one"]

    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(proj)
    default_index = SkillIndex()
    discover_all_skills(
        default_index,
        include_config_sources=False,
        system_dir=tmp_path / "no-sys",
    )
    assert [s.id for s in default_index.resolve()] == ["op-one"]
