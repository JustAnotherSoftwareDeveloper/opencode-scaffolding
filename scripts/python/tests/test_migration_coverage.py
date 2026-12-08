"""Contract and failure-path coverage for the direct-selection migration."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.evaluate_semantic_selection import main as evaluate_main
from cli.validate_skill_meta import main as meta_main
from lib.collect_skills.discovery import (
    discover_all_skills,
    discover_skills_from_root,
    find_git_root,
    get_standard_search_roots,
)
from lib.collect_skills.models import Skill, SkillIndex
from lib.collect_skills.parser import extract_frontmatter
from lib.collect_skills.skill_md import parse_skill_md
from lib.semantic_selection_evaluation.core import (
    EvaluationError,
    evaluate_fixture,
    load_fixture,
    load_responses,
)
from lib.skill_validator.canonical import validate_skill_workspace
from lib.validate_skill_meta.core import (
    _extract_frontmatter,
    validate_frontmatter,
    validate_skill_file,
)


def profile(name: str = "demo-skill", **extra: object) -> dict[str, object]:
    """Build a skill metadata profile for migration tests."""
    value: dict[str, object] = {
        "name": name,
        "description": "Use when testing direct selection",
        "selection": {"role": "owner", "tags": {"actions": ["test"]}},
        "class": "operation",
    }
    value.update(extra)
    return value


def write_skill(
    root: Path, name: str = "demo-skill", **changes: object
) -> Path:
    """Write a skill Markdown fixture and return its path."""
    data = profile(name, **changes)
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        *[f"{key}: {json.dumps(value)}" for key, value in data.items()],
        "---",
        "# Demo",
        "Use it.",
        "## Docs",
        "Documentation.",
    ]
    path = directory / "SKILL.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.unit
def test_models_parser_and_skill_md_edges(tmp_path: Path) -> None:
    """Verify parser and skill Markdown handling for valid frontmatter."""
    skill = write_skill(tmp_path)
    parsed = extract_frontmatter(skill)
    assert parsed is not None and parsed["name"] == "demo-skill"


@pytest.mark.parametrize(
    "change",
    [
        {"description": ""},
        {"name": "Bad Name"},
        {"class": "unknown"},
        {"selection": {"role": "owner", "tags": {"unknown": ["x"]}}},
        {"selection": {"role": "owner", "tags": {"actions": ["x", "x"]}}},
    ],
)
@pytest.mark.unit
def test_metadata_rejects_scalar_and_selection_edges(
    change: dict[str, object],
) -> None:
    """Verify metadata normalization rejects invalid selection values."""
    from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

    with pytest.raises(SkillMetadataError):
        normalize_skill_metadata({**profile(), **change})


@pytest.mark.unit
def test_metadata_rejects_invalid_role_and_optional_metadata() -> None:
    """Verify invalid selection roles and metadata are rejected."""
    from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

    with pytest.raises(SkillMetadataError):
        normalize_skill_metadata(
            {
                **profile(),
                "selection": {"role": "bad", "tags": {"actions": ["x"]}},
            }
        )
    with pytest.raises(SkillMetadataError):
        normalize_skill_metadata({**profile(), "metadata": "not an object"})


@pytest.mark.unit
def test_parser_and_skill_md_malformed_inputs(tmp_path: Path) -> None:
    """Verify malformed frontmatter and skill metadata fail closed."""
    no_front = tmp_path / "none.md"
    no_front.write_text("body", encoding="utf-8")
    assert extract_frontmatter(no_front) is None
    incomplete = tmp_path / "incomplete.md"
    incomplete.write_text("---\nname: x\n", encoding="utf-8")
    assert extract_frontmatter(incomplete) is None
    scalar = tmp_path / "scalar.md"
    scalar.write_text("---\n- x\n---\n", encoding="utf-8")
    with pytest.raises(ValueError):
        extract_frontmatter(scalar)
    assert parse_skill_md(no_front, "extra") is None
    bad = tmp_path / "bad.md"
    bad.write_text("---\nname: bad name\n---\n", encoding="utf-8")
    assert parse_skill_md(bad, "extra") is None
    from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

    with pytest.raises(SkillMetadataError, match="name must be a trimmed"):
        normalize_skill_metadata({})
    # The retired collector helper enforced a description prefix; the canonical
    # contract does not, so a trimmed single-line description is accepted.
    assert (
        normalize_skill_metadata(
            {**profile("x"), "description": "wrong"}
        ).description
        == "wrong"
    )


@pytest.mark.unit
def test_index_projection_and_precedence() -> None:
    """Verify skill index projection and source precedence."""
    index = SkillIndex()
    first = Skill(
        "same",
        class_="operation",
        source="global",
        path="/.claude/skills/SKILL.md",
        version="1",
        metadata={"x": 1},
    )
    project = Skill(
        "same",
        class_="operation",
        source="project",
        path="/.opencode/skills/SKILL.md",
    )
    index.add(first)
    index.add(project)
    index.add(
        Skill(
            "same",
            class_="operation",
            source="archive",
            path="/archive/SKILL.md",
        )
    )
    assert index.resolve()[0] is project
    assert index.warnings
    assert index.filter_by_classes(("operation",))
    assert json.loads(index.to_json())[0]["source"] == "project"


@pytest.mark.unit
def test_discovery_roots_and_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify skill discovery across configured roots and archives."""
    project = tmp_path / "project"
    config = tmp_path / "config"
    write_skill(project / ".opencode" / "skills")
    write_skill(
        project / ".claude" / "skills",
        "doc",
        **{"class": "documentation", "description": "Use when reading docs"},
    )
    write_skill(project / ".opencode" / "archive" / "skills", "arch")
    extra = tmp_path / "extra"
    write_skill(extra, "extra-skill")
    assert get_standard_search_roots(project, config)
    index = SkillIndex()
    discover_all_skills(
        index,
        project_root=project,
        config_dir=config,
        extra_paths=[extra],
        include_archive=True,
    )
    assert {item.name for item in index.resolve()} == {
        "demo-skill",
        "doc",
        "arch",
        "extra-skill",
    }
    original_is_dir = Path.is_dir

    def isolated_is_dir(path: Path) -> bool:
        if path.name == ".git" and path.parent != tmp_path:
            return False
        return original_is_dir(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "is_dir", isolated_is_dir)
        assert find_git_root(tmp_path) is None
    git = tmp_path / "git"
    (git / ".git").mkdir(parents=True)
    assert find_git_root(git / "child") == git


@pytest.mark.unit
def test_discovery_failure_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify discovery reports invalid roots, files, and symlinks."""
    index = SkillIndex()
    discover_skills_from_root(
        tmp_path / "missing", "extra", index, verbose=True
    )
    discover_skills_from_root(tmp_path / "file", "extra", index)
    (tmp_path / "file").write_text("x", encoding="utf-8")
    discover_skills_from_root(tmp_path / "file", "extra", index, verbose=True)
    discover_skills_from_root(tmp_path, "builtin", index, verbose=True)
    assert vars(index).get("_discovery_errors")
    assert "Error" in capsys.readouterr().err
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "SKILL.md").write_text("body", encoding="utf-8")
    discover_skills_from_root(tmp_path, "extra", index)
    dangling = tmp_path / "dangling"
    dangling.mkdir()
    (dangling / "SKILL.md").symlink_to(tmp_path / "missing-skill.md")
    discover_skills_from_root(tmp_path, "extra", index)
    assert any(
        "invalid symlink" in item for item in vars(index)["_discovery_errors"]
    )


@pytest.mark.unit
def test_semantic_loaders_and_contract_errors(tmp_path: Path) -> None:
    """Verify fixture loaders and semantic contracts reject invalid inputs."""
    missing = tmp_path / "missing.json"
    with pytest.raises(EvaluationError):
        load_fixture(missing)
    missing.write_text("[]", encoding="utf-8")
    with pytest.raises(EvaluationError):
        load_fixture(missing)
    missing.write_text("{}", encoding="utf-8")
    assert load_responses(missing) == {}
    root_file = tmp_path / "skill.md"
    root_file.write_text("x", encoding="utf-8")
    base = {"inventory": [{"name": "a", "path": "skill.md"}], "cases": []}
    with pytest.raises(EvaluationError):
        evaluate_fixture(base, root=tmp_path, mode="bad")
    duplicate = {
        "inventory": [
            {"name": "a", "path": "skill.md"},
            {"name": "a", "path": "skill.md"},
        ],
        "cases": [],
    }
    with pytest.raises(EvaluationError, match="duplicate"):
        evaluate_fixture(duplicate, root=tmp_path)
    bad_case = {
        "inventory": [{"name": "a", "path": "skill.md"}],
        "cases": [{"id": "x", "expected": {"names": ["a"], "paths": []}}],
    }
    with pytest.raises(EvaluationError, match="differ"):
        evaluate_fixture(bad_case, root=tmp_path)


@pytest.mark.integration
def test_evaluation_cli(tmp_path: Path) -> None:
    """Verify semantic evaluation CLI success and error responses."""
    fixture = tmp_path / "fixture.json"
    fixture.write_text(
        json.dumps({"inventory": [], "cases": []}), encoding="utf-8"
    )
    result = CliRunner().invoke(
        evaluate_main, [str(fixture), "--root", str(tmp_path)]
    )
    assert result.exit_code == 0 and '"passed": true' in result.output
    bad = CliRunner().invoke(evaluate_main, [str(tmp_path / "bad.json")])
    assert bad.exit_code != 0 and "Error:" in bad.stderr


@pytest.mark.integration
def test_validate_skill_meta_core_and_cli(tmp_path: Path) -> None:
    """Verify skill metadata validation APIs and CLI output."""
    path = write_skill(tmp_path)
    assert _extract_frontmatter(path.read_text()) is not None
    assert _extract_frontmatter("body") is None
    assert validate_frontmatter(profile()) == []
    assert validate_skill_file(path)["valid"]
    missing = validate_skill_file(tmp_path / "missing")
    assert not missing["valid"]
    result = CliRunner().invoke(
        meta_main, [str(path), "--format", "text", "--verbose"]
    )
    assert result.exit_code == 0 and "VALID" in result.output
    invalid = tmp_path / "invalid.md"
    invalid.write_text("---\nname: bad name\n---\n", encoding="utf-8")
    assert not validate_skill_file(invalid)["valid"]
    result = CliRunner().invoke(meta_main, [str(invalid), "--format", "text"])
    assert result.exit_code == 1 and "INVALID" in result.output


@pytest.mark.integration
def test_canonical_workspace_validation_passes_a_clean_routed_skill(
    tmp_path: Path,
) -> None:
    """Verify the canonical aggregate accepts a clean routed skill."""
    skill = write_skill(tmp_path)
    reference_dir = skill.parent / "reference"
    reference_dir.mkdir()
    (reference_dir / "README.md").write_text(
        "# docs\n\n- [Details](./details.md)\n", encoding="utf-8"
    )
    (reference_dir / "details.md").write_text("# Detail\n", encoding="utf-8")
    skill.write_text(
        skill.read_text(encoding="utf-8")
        + "1. Validate.\n"
        + "- [Reference index](./reference/README.md)\n",
        encoding="utf-8",
    )
    assert validate_skill_workspace(skill.parent) == ()

    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "SKILL.md").write_text(
        "## Examples\nThis is used. It should fail.\n<<x>>\n"
        "[link](./missing.md)",
        encoding="utf-8",
    )
    rules = [item.rule for item in validate_skill_workspace(bad)]
    assert "FM-001" in rules
    assert "LINK-001" in rules
