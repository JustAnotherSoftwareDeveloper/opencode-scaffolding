"""Unit tests for skill Markdown frontmatter parsing and classification."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from lib.skill_catalog import (
    DiscoveredSkillFile,
    MalformedSkillError,
    SkillClass,
    SkillFormat,
    SkillSource,
    SourceScope,
    default_precedence_for_scope,
    extract_frontmatter,
    parse_discovered_skill,
    parse_skill_md,
    parse_skill_text,
)

pytestmark = pytest.mark.unit


def _strict_skill_md(
    *,
    name: str,
    description: str = "Execute a scoped operation.",
    skill_class: str = "operation",
    role: str = "owner",
    extra_frontmatter: str = "",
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
        f"{extra_frontmatter}"
        "---\n"
        f"# {name}\n"
    )


def _make_entry(
    path: Path,
    *,
    skill_id: str = "demo-skill",
    skill_format: SkillFormat = SkillFormat.DIRECTORY,
) -> DiscoveredSkillFile:
    return DiscoveredSkillFile(
        skill_id=skill_id,
        path=path,
        logical_path=path,
        skill_format=skill_format,
    )


def _make_source(root: Path) -> SkillSource:
    scope = SourceScope.OPENCODE_PROJECT
    return SkillSource(
        root=root,
        scope=scope,
        source_label="project",
        precedence=default_precedence_for_scope(scope),
    )


def test_extract_frontmatter_and_parse_skill_text_strict_and_external(
    tmp_path: Path,
) -> None:
    md_with_fm = tmp_path / "with-fm.md"
    md_with_fm.write_text("---\nname: alpha\n---\n# Alpha\n", encoding="utf-8")
    assert extract_frontmatter(md_with_fm) == {"name": "alpha"}

    md_plain = tmp_path / "plain.md"
    md_plain.write_text("# Plain Markdown\n", encoding="utf-8")
    assert extract_frontmatter(md_plain) is None

    source = _make_source(tmp_path)
    entry = _make_entry(tmp_path / "repo-op" / "SKILL.md", skill_id="repo-op")

    strict_text = _strict_skill_md(
        name="repo-op",
        extra_frontmatter=(
            "version: '2.0.0'\n"
            "license: Apache-2.0\n"
            "compatibility: python>=3.12\n"
            "permission: workspace-read\n"
            "metadata:\n"
            "  opencode/autoinvoke: false\n"
            "  team: core\n"
        ),
    )
    strict_skill = parse_skill_text(strict_text, entry=entry, source=source)
    assert strict_skill.id == "repo-op"
    assert strict_skill.class_ is SkillClass.OPERATION
    assert strict_skill.selection is not None
    assert strict_skill.autoinvoke is False
    assert strict_skill.version == "2.0.0"
    assert strict_skill.license == "Apache-2.0"
    assert strict_skill.compatibility == "python>=3.12"
    assert strict_skill.permission == "workspace-read"
    assert strict_skill.metadata["team"] == "core"

    ext_entry = _make_entry(
        tmp_path / "ext-helper.md",
        skill_id="ext-helper",
        skill_format=SkillFormat.STANDALONE,
    )
    ext_text = (
        "---\n"
        "description: Helpful external skill.\n"
        "disable-model-invocation: true\n"
        "version: 3\n"
        "license: BSD-3-Clause\n"
        "compatibility: any\n"
        "permission: none\n"
        "metadata:\n"
        "  author: external\n"
        "---\n"
        "# Body\n"
    )
    ext_skill = parse_skill_text(ext_text, entry=ext_entry, source=source)
    assert ext_skill.id == "ext-helper"
    assert ext_skill.name == "ext-helper"
    assert ext_skill.description == "Helpful external skill."
    assert ext_skill.class_ is None
    assert ext_skill.selection is None
    assert ext_skill.autoinvoke is False
    assert ext_skill.version == "3"
    assert ext_skill.license == "BSD-3-Clause"
    assert ext_skill.metadata == {"author": "external"}

    bare = parse_skill_text("# Bare skill\n", entry=ext_entry, source=source)
    assert bare.name == "ext-helper"
    assert bare.description == ""
    assert bare.autoinvoke is True


@pytest.mark.parametrize(
    ("bad_text", "match"),
    [
        ("---\n: invalid: [yaml\n---\n", "frontmatter"),
        (
            "---\nmetadata:\n  opencode/autoinvoke: 'yes'\n---\n",
            "opencode/autoinvoke",
        ),
        ("---\ndisable-model-invocation: 'yes'\n---\n", "disable-model-invocation"),
        ("---\nclass: operation\n---\n", "invalid skill metadata"),
        ("---\nname: 123\n---\n", "'name' must be a string"),
        ("---\ndescription: ['a']\n---\n", "'description' must be a string"),
        ("---\nmetadata:\n  - list-item\n---\n", "'metadata' must be a mapping"),
        (
            "---\nmetadata:\n  1: non-string-key\n---\n",
            "'metadata' keys must be strings",
        ),
    ],
)
def test_parse_skill_text_malformed_errors(
    tmp_path: Path,
    bad_text: str,
    match: str,
) -> None:
    entry = _make_entry(tmp_path / "bad" / "SKILL.md", skill_id="bad")
    source = _make_source(tmp_path)
    with pytest.raises(MalformedSkillError, match=match) as exc_info:
        parse_skill_text(bad_text, entry=entry, source=source)
    assert exc_info.value.skill_path == entry.path


def test_parse_discovered_skill_and_parse_skill_md(tmp_path: Path) -> None:
    source = _make_source(tmp_path)

    missing_entry = _make_entry(tmp_path / "missing" / "SKILL.md", skill_id="missing")
    with pytest.raises(MalformedSkillError):
        parse_discovered_skill(missing_entry, source)

    dir_skill = tmp_path / "my-dir-skill" / "SKILL.md"
    dir_skill.parent.mkdir()
    dir_skill.write_text(_strict_skill_md(name="my-dir-skill"), encoding="utf-8")
    parsed_dir = parse_skill_md(dir_skill, "project")
    assert parsed_dir is not None
    assert parsed_dir.id == "my-dir-skill"
    assert parsed_dir.skill_format is SkillFormat.DIRECTORY

    standalone = tmp_path / "quick-note.md"
    standalone.write_text("---\nname: Quick Note\n---\n# Note\n", encoding="utf-8")
    parsed_standalone = parse_skill_md(standalone, "extra")
    assert parsed_standalone is not None
    assert parsed_standalone.id == "quick-note"
    assert parsed_standalone.skill_format is SkillFormat.STANDALONE

    bad_file = tmp_path / "broken.md"
    bad_file.write_bytes(b"\xff\xfe")
    assert parse_skill_md(bad_file, "project") is None


def test_parse_skill_md_handles_symlink_loop_and_removed_cwd(tmp_path: Path) -> None:
    # Real ELOOP symlink loop returns None instead of crashing with RuntimeError.
    loop_a = tmp_path / "loop-a.md"
    loop_b = tmp_path / "loop-b.md"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)
    assert parse_skill_md(loop_a, "project") is None

    # OSError inside resolve_path via removed working directory also returns None.
    orig_cwd = Path.cwd()
    vanished = tmp_path / "vanished-cwd"
    vanished.mkdir()
    os.chdir(vanished)
    vanished.rmdir()
    try:
        assert parse_skill_md(Path("SKILL.md"), "project") is None
    finally:
        os.chdir(orig_cwd)
