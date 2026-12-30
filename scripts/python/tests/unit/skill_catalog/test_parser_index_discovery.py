"""Unit tests for skill parsing, domain models, SkillIndex, and discovery."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import MappingProxyType

import pytest

from lib.skill_catalog import (
    CatalogDiscoveryError,
    DiscoveredSkillFile,
    MalformedSkillError,
    PrecedenceKey,
    Skill,
    SkillClass,
    SkillCollisionError,
    SkillFormat,
    SkillIndex,
    SkillSource,
    SourceScope,
    SourceTier,
    UnresolvedSupportError,
    collect_skills,
    default_precedence_for_scope,
    discover_all_skills,
    discover_skills_from_root,
    extract_frontmatter,
    parse_discovered_skill,
    parse_skill_md,
    parse_skill_text,
    scope_for_source_label,
    serialize_skill,
)
from lib.skill_metadata import SelectionProfile, SelectionTags, SkillRole

pytestmark = pytest.mark.unit


def _strict_skill_md(
    *,
    name: str,
    description: str = "Execute a scoped operation.",
    skill_class: str = "operation",
    role: str = "owner",
    supports: list[str] | None = None,
    extra_frontmatter: str = "",
) -> str:
    supports_block = ""
    if supports:
        items = "\n".join(f"    - {target}" for target in supports)
        supports_block = f"  supports:\n{items}\n"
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
        f"{supports_block}"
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
        precedence=precedence or default_precedence_for_scope(scope),
    )


def test_models_scope_precedence_immutability_and_serialization() -> None:
    for scope in SourceScope:
        key = default_precedence_for_scope(scope)
        assert isinstance(key, PrecedenceKey)

    assert scope_for_source_label("global") is SourceScope.OPENCODE_GLOBAL
    assert scope_for_source_label("project") is SourceScope.OPENCODE_PROJECT
    assert scope_for_source_label("unknown-label") is SourceScope.EXTRA

    # Plain dict metadata is frozen; existing MappingProxyType is kept as-is.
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

    # Minimal external skill omits default/empty optional keys.
    skill_min = Skill(
        id="ext-skill",
        name="External Skill",
        metadata=MappingProxyType({}),
    )
    min_payload = skill_min.to_dict()
    assert min_payload == {
        "id": "ext-skill",
        "name": "External Skill",
        "description": "",
        "selection": {},
        "class": "",
        "path": "",
        "source": "",
    }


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

    # Strict repo skill with optional fields and autoinvoke=False via metadata.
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

    # External V2 skill with disable-model-invocation and scalar optional fields.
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

    # External V2 skill with no frontmatter at all defaults gracefully.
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

    # Unreadable/missing file raises MalformedSkillError.
    missing_entry = _make_entry(tmp_path / "missing" / "SKILL.md", skill_id="missing")
    with pytest.raises(MalformedSkillError):
        parse_discovered_skill(missing_entry, source)

    # parse_skill_md handles directory SKILL.md, standalone .md, and invalid files.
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

    # Invalid file returns None instead of raising.
    bad_file = tmp_path / "broken.md"
    bad_file.write_bytes(b"\xff\xfe")
    assert parse_skill_md(bad_file, "project") is None

    # Trigger OSError inside Path.resolve() via a removed working directory.
    orig_cwd = Path.cwd()
    vanished = tmp_path / "vanished-cwd"
    vanished.mkdir()
    os.chdir(vanished)
    vanished.rmdir()
    try:
        assert parse_skill_md(Path("SKILL.md"), "project") is None
    finally:
        os.chdir(orig_cwd)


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

    # Default precedence (precedence=None) and explicit shadowing in both directions.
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

    all_json = json.loads(index.to_json())
    assert [item["id"] for item in all_json] == ["alpha", "beta"]
    filtered_json = json.loads(index.to_json(("operation",)))
    assert [item["id"] for item in filtered_json] == ["alpha"]

    # All supports resolve and no top-rank collision -> finalize passes.
    index.finalize()


def test_skill_index_finalize_collision_unresolved_support_and_aggregation() -> None:
    # Single equal-precedence collision (with a 3rd lower-precedence candidate).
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

    # Single unresolved support error.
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

    # Multiple errors aggregate into one CatalogDiscoveryError.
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

    # discover_skills_from_root with string label + scan/parse error handling.
    bad_root = tmp_path / "bad-root"
    bad_root.mkdir()
    (bad_root / "broken-link").symlink_to(tmp_path / "nowhere")
    (bad_root / "malformed.md").write_text("---\nname: 999\n---\n", encoding="utf-8")
    err_index = SkillIndex()
    discover_skills_from_root(bad_root, "extra", err_index)
    assert len(err_index.errors) == 2

    # collect_skills with sequential --extra-paths precedence and class filtering.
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

    # discover_all_skills default project_root=None & config_dir=None.
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(proj)
    default_index = SkillIndex()
    discover_all_skills(
        default_index,
        include_config_sources=False,
        system_dir=tmp_path / "no-sys",
    )
    assert [s.id for s in default_index.resolve()] == ["op-one"]
