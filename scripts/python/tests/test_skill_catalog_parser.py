"""Unit tests for frontmatter extraction and strict vs V2 skill parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.skill_catalog import (
    DiscoveredSkillFile,
    MalformedSkillError,
    PrecedenceKey,
    SkillClass,
    SkillFormat,
    SkillSource,
    SourceScope,
    extract_frontmatter,
    parse_discovered_skill,
    parse_skill_md,
)

pytestmark = pytest.mark.unit


def _source(root: Path) -> SkillSource:
    return SkillSource(
        root=root,
        scope=SourceScope.OPENCODE_PROJECT,
        source_label="project",
        precedence=PrecedenceKey(50, 1, 1),
    )


def _entry(path: Path, skill_id: str, fmt: SkillFormat) -> DiscoveredSkillFile:
    return DiscoveredSkillFile(
        skill_id=skill_id,
        path=path.resolve(),
        logical_path=path,
        skill_format=fmt,
    )


def test_extract_frontmatter_variants(tmp_path: Path) -> None:
    """Handle missing fences, unclosed fences, empty YAML, and non-mappings."""
    no_fence = tmp_path / "no.md"
    no_fence.write_text("# Heading\n", encoding="utf-8")
    assert extract_frontmatter(no_fence) is None

    unclosed = tmp_path / "unclosed.md"
    unclosed.write_text("---\nname: x\n", encoding="utf-8")
    assert extract_frontmatter(unclosed) is None

    empty = tmp_path / "empty.md"
    empty.write_text("---\n---\n", encoding="utf-8")
    assert extract_frontmatter(empty) == {}

    non_map = tmp_path / "list.md"
    non_map.write_text("---\n- a\n- b\n---\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a mapping"):
        extract_frontmatter(non_map)


def test_parse_classified_and_uncategorized_v2_skills(tmp_path: Path) -> None:
    """Accept strict repo skills and valid uncategorized third-party skills."""
    src = _source(tmp_path)

    # Classified skill with metadata.opencode/autoinvoke.
    classified_md = tmp_path / "deploy" / "SKILL.md"
    classified_md.parent.mkdir()
    classified_md.write_text(
        "---\n"
        "name: deploy\n"
        "description: Deploy service.\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions: [deploy]\n"
        "class: operation\n"
        'version: "2.1"\n'
        "metadata:\n"
        "  opencode/autoinvoke: false\n"
        "---\n# Deploy\n",
        encoding="utf-8",
    )
    classified = parse_discovered_skill(
        _entry(classified_md, "deploy", SkillFormat.DIRECTORY), src
    )
    assert classified.id == "deploy"
    assert classified.class_ is SkillClass.OPERATION
    assert classified.autoinvoke is False
    assert classified.version == "2.1"

    # Third-party skill: opencode/autoinvoke overrides disable-model-invocation.
    override_md = tmp_path / "override.md"
    override_md.write_text(
        "---\n"
        "name: Override\n"
        "disable-model-invocation: true\n"
        "metadata:\n"
        "  opencode/autoinvoke: true\n"
        "---\n# Override\n",
        encoding="utf-8",
    )
    parsed_override = parse_discovered_skill(
        _entry(override_md, "override", SkillFormat.STANDALONE), src
    )
    assert parsed_override.autoinvoke is True

    # Third-party V2 skill with display name != id and disable-model-invocation.
    third_party = tmp_path / "review.md"
    third_party.write_text(
        "---\n"
        "name: Code Review\n"
        "description: Review pull requests.\n"
        "disable-model-invocation: true\n"
        "license: Apache-2.0\n"
        "metadata:\n"
        "  vendor: external\n"
        "---\n# Review\n",
        encoding="utf-8",
    )
    parsed_tp = parse_discovered_skill(
        _entry(third_party, "review", SkillFormat.STANDALONE), src
    )
    assert parsed_tp.id == "review"
    assert parsed_tp.name == "Code Review"
    assert parsed_tp.class_ is None
    assert parsed_tp.selection is None
    assert parsed_tp.autoinvoke is False
    assert parsed_tp.license == "Apache-2.0"
    assert parsed_tp.metadata == {"vendor": "external"}

    # Bare markdown with no frontmatter is valid uncategorized V2 skill.
    bare = tmp_path / "bare.md"
    bare.write_text("# Plain instructions\n", encoding="utf-8")
    parsed_bare = parse_discovered_skill(
        _entry(bare, "bare", SkillFormat.STANDALONE), src
    )
    assert parsed_bare.id == "bare"
    assert parsed_bare.name == "bare"
    assert parsed_bare.description == ""
    assert parsed_bare.autoinvoke is True

    # Compatibility wrapper parse_skill_md.
    assert parse_skill_md(classified_md, "project") is not None
    assert parse_skill_md(bare, "extra") is not None


def test_parse_discovered_skill_fail_closed_validation(tmp_path: Path) -> None:
    """Reject malformed YAML, bad autoinvoke types, and partial repo schemas."""
    src = _source(tmp_path)

    cases = [
        ("bad-yaml.md", "---\nname: [broken\n---\n"),
        (
            "bad-autoinvoke.md",
            "---\nmetadata:\n  opencode/autoinvoke: 'no'\n---\n",
        ),
        ("bad-disable.md", "---\ndisable-model-invocation: 'yes'\n---\n"),
        (
            "class-only.md",
            "---\nname: x\ndescription: d\nclass: operation\n---\n",
        ),
        ("sel-only.md", "---\nname: x\nselection:\n  role: owner\n---\n"),
        ("bad-name.md", "---\nname: [1, 2]\n---\n"),
        ("bad-meta.md", "---\nname: x\nmetadata: not-a-map\n---\n"),
    ]
    for filename, content in cases:
        file_path = tmp_path / filename
        file_path.write_text(content, encoding="utf-8")
        with pytest.raises(MalformedSkillError):
            parse_discovered_skill(
                _entry(file_path, file_path.stem, SkillFormat.STANDALONE), src
            )
        assert parse_skill_md(file_path, "extra") is None
