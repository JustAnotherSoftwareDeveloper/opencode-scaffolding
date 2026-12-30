"""Unit tests for skill_catalog errors, models, enums, and SkillIndex."""

from __future__ import annotations

import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from lib.skill_catalog import (
    CatalogDiscoveryError,
    ConfigSourceError,
    MalformedSkillError,
    PrecedenceKey,
    SearchRootError,
    Skill,
    SkillClass,
    SkillCollisionError,
    SkillFormat,
    SkillIndex,
    SourceScope,
    UnresolvedSupportError,
    default_precedence_for_scope,
)
from lib.skill_metadata import SelectionProfile, SelectionTags

pytestmark = pytest.mark.unit


def test_exception_hierarchy_and_attributes() -> None:
    """Verify every domain exception derives from CatalogDiscoveryError."""
    root_err = SearchRootError(Path("/bad"), "unreadable")
    cfg_err = ConfigSourceError(Path("/opencode.json"), "bad json")
    skill_err = MalformedSkillError(Path("/a/SKILL.md"), "bad yaml")
    col_err = SkillCollisionError("dup", ("/a/SKILL.md", "/b/SKILL.md"))
    sup_err = UnresolvedSupportError("doc", "missing")

    for err in (root_err, cfg_err, skill_err, col_err, sup_err):
        assert isinstance(err, CatalogDiscoveryError)
        assert isinstance(err, ValueError)

    assert root_err.root == Path("/bad")
    assert root_err.reason == "unreadable"
    assert cfg_err.config_path == Path("/opencode.json")
    assert skill_err.skill_path == Path("/a/SKILL.md")
    assert col_err.skill_id == "dup"
    assert col_err.paths == ("/a/SKILL.md", "/b/SKILL.md")
    assert sup_err.skill_id == "doc"
    assert sup_err.target == "missing"


def test_skill_model_immutability_and_serialization() -> None:
    """Verify frozen Skill records, MappingProxyType metadata, and to_dict."""
    assert {member.value for member in SkillClass} == {
        "operation",
        "delegated",
        "inline",
        "planning",
        "documentation",
    }

    profile = SelectionProfile(
        role="owner",
        tags=SelectionTags(actions=("run",)),
    )
    classified = Skill(
        id="git-release",
        name="Git Release",
        description="Prepare releases.",
        selection=profile,
        class_=SkillClass.OPERATION,
        path="/repo/.opencode/skills/git-release/SKILL.md",
        source="project",
        scope=SourceScope.OPENCODE_PROJECT,
        skill_format=SkillFormat.DIRECTORY,
        autoinvoke=False,
        version="1.2",
        license="MIT",
        compatibility="opencode",
        permission="allow",
        metadata={"opencode/autoinvoke": False},
    )

    with pytest.raises(FrozenInstanceError):
        classified.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        classified.metadata["x"] = "y"  # type: ignore[index]

    payload = classified.to_dict()
    assert payload["id"] == "git-release"
    assert payload["name"] == "Git Release"
    assert payload["class"] == "operation"
    assert payload["autoinvoke"] is False
    assert payload["version"] == "1.2"
    assert payload["license"] == "MIT"
    assert payload["compatibility"] == "opencode"
    assert payload["permission"] == "allow"
    assert payload["metadata"] == {"opencode/autoinvoke": False}
    assert json.loads(json.dumps(payload))["id"] == "git-release"

    uncategorized = Skill(
        id="review",
        name="review",
        description="Standalone review.",
        path="/home/u/.claude/skills/review.md",
        source="global",
        scope=SourceScope.CLAUDE_GLOBAL,
        skill_format=SkillFormat.STANDALONE,
    )
    uncat_payload = uncategorized.to_dict()
    assert uncat_payload["id"] == "review"
    assert uncat_payload["class"] == ""
    assert uncat_payload["selection"] == {}
    assert "autoinvoke" not in uncat_payload
    assert "metadata" not in uncat_payload


def test_precedence_key_order_matches_opencode_v2() -> None:
    """Confirm V2 scope precedence fixes all three legacy inversions."""
    ordered = [
        SourceScope.ARCHIVE,
        SourceScope.CLAUDE_GLOBAL,
        SourceScope.CLAUDE_PROJECT,
        SourceScope.AGENTS_GLOBAL,
        SourceScope.AGENTS_PROJECT,
        SourceScope.SYSTEM,
        SourceScope.OPENCODE_GLOBAL,
        SourceScope.OPENCODE_PROJECT,
        SourceScope.CONFIG,
        SourceScope.EXTRA,
    ]
    ranks = [default_precedence_for_scope(scope) for scope in ordered]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranks)


def test_skill_index_precedence_filtering_and_finalization() -> None:
    """Test ID-keyed shadowing, class filtering, collisions, and supports."""
    index = SkillIndex()
    low = Skill(
        id="alpha",
        name="Alpha Low",
        class_=SkillClass.OPERATION,
        path="/home/u/.claude/skills/alpha/SKILL.md",
        source="global",
        scope=SourceScope.CLAUDE_GLOBAL,
    )
    high = Skill(
        id="alpha",
        name="Alpha High",
        class_=SkillClass.OPERATION,
        path="/proj/.opencode/skills/alpha/SKILL.md",
        source="project",
        scope=SourceScope.OPENCODE_PROJECT,
    )
    uncat = Skill(
        id="external",
        name="External Skill",
        path="/home/u/.agents/skills/external/SKILL.md",
        source="global",
        scope=SourceScope.AGENTS_GLOBAL,
    )

    index.add(low)
    index.add(high)
    index.add(low)
    index.add(uncat)

    assert len(index.warnings) == 2
    assert [s.id for s in index.resolve()] == ["alpha", "external"]
    assert len(index.candidates["alpha"]) == 3
    assert [s.id for s in index.filter_by_classes(("operation",))] == ["alpha"]
    assert json.loads(index.to_json(("operation",)))[0]["id"] == "alpha"
    assert len(json.loads(index.to_json())) == 2
    index.finalize()

    # Single string error and typed error aggregation.
    err_index = SkillIndex()
    err_index.add_error("plain failure")
    assert err_index.errors == ["plain failure"]
    with pytest.raises(CatalogDiscoveryError, match="plain failure"):
        err_index.finalize()

    # Equal-precedence collision raises SkillCollisionError.
    col_index = SkillIndex()
    tie = PrecedenceKey(50, 1, 1)
    col_index.add(
        Skill(id="release", name="r1", path="/a/release/SKILL.md"),
        precedence=tie,
    )
    col_index.add(
        Skill(id="release", name="r2", path="/b/release/SKILL.md"),
        precedence=tie,
    )
    with pytest.raises(SkillCollisionError, match="release"):
        col_index.finalize()

    # Unresolved supports target raises UnresolvedSupportError.
    sup_index = SkillIndex()
    sup_index.add(
        Skill(
            id="doc-skill",
            name="doc-skill",
            class_=SkillClass.DOCUMENTATION,
            selection=SelectionProfile(
                role="reference",
                tags=SelectionTags(topics=("python",)),
                supports=("missing-owner",),
            ),
            path="/cfg/skills/doc-skill/SKILL.md",
        )
    )
    with pytest.raises(UnresolvedSupportError, match="missing-owner"):
        sup_index.finalize()

    # Multiple failures aggregate into a single CatalogDiscoveryError.
    multi = SkillIndex()
    multi.add_error(SearchRootError(Path("/x"), "bad root"))
    multi.add_error("second failure")
    with pytest.raises(CatalogDiscoveryError, match="bad root.*second failure"):
        multi.finalize()
