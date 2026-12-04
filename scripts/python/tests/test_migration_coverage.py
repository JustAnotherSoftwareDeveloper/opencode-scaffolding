"""Contract and failure-path coverage for the direct-selection migration."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.evaluate_semantic_selection import main as evaluate_main
from cli.skill_validator import cli as validator_main
from cli.validate_skill_meta import main as meta_main
from lib.collect_skills.discovery import (
    discover_all_skills,
    discover_skills_from_root,
    find_git_root,
    get_standard_search_roots,
)
from lib.collect_skills.models import Skill, SkillIndex
from lib.collect_skills.parser import (
    extract_frontmatter,
    validate_skill_frontmatter,
)
from lib.collect_skills.skill_md import parse_skill_md
from lib.semantic_selection_evaluation.core import (
    EvaluationError,
    evaluate_fixture,
    load_fixture,
    load_responses,
)
from lib.skill_validator.checks import (
    check_class_valid,
    check_cross_references_exist,
    check_description_prefix,
    check_frontmatter_valid,
    check_name_matches_dir,
    check_no_declarative_voice,
    check_no_examples_section,
    check_no_placeholders,
    check_reference_route,
)
from lib.skill_validator.registry import run_all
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
    errors = validate_skill_frontmatter({}, "x", bad)
    assert any("missing 'name'" in item for item in errors)
    assert validate_skill_frontmatter(
        {**profile("x"), "description": "wrong"}, "x", bad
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
def test_skill_validator_checks_and_cli(tmp_path: Path) -> None:
    """Verify skill validator checks and CLI error reporting."""
    skill = write_skill(tmp_path)
    reference_dir = skill.parent / "reference"
    reference_dir.mkdir()
    (reference_dir / "README.md").write_text(
        "# docs\n\n- [Details](./details.md)\n", encoding="utf-8"
    )
    (reference_dir / "details.md").write_text("# Detail\n", encoding="utf-8")
    skill.write_text(
        skill.read_text(encoding="utf-8")
        + "- [Reference index](./reference/README.md)\n",
        encoding="utf-8",
    )
    assert check_frontmatter_valid(skill.parent).passed
    assert check_name_matches_dir(skill.parent).passed
    assert check_description_prefix(skill.parent).passed
    assert check_class_valid(skill.parent).passed
    assert check_reference_route(skill.parent).passed
    assert check_no_examples_section(skill.parent).passed
    names = {check["name"] for check in run_all(skill.parent)["checks"]}
    assert "one-sentence-per-line" not in names
    assert "docs-last-section" not in names
    assert check_no_declarative_voice(skill.parent).passed
    assert check_no_placeholders(skill.parent).passed
    assert check_cross_references_exist(skill.parent).passed
    result = CliRunner().invoke(validator_main, [str(skill.parent)])
    assert result.exit_code == 0, result.output
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "SKILL.md").write_text(
        "## Examples\nThis is used. It should fail.\n<<x>>\n"
        "[link](./missing.md)",
        encoding="utf-8",
    )
    assert not check_frontmatter_valid(bad).passed
    assert not check_no_examples_section(bad).passed
    assert not check_no_declarative_voice(bad).passed
    assert not check_no_placeholders(bad).passed
    assert not check_cross_references_exist(bad).passed
    assert run_all(bad)["checks"]
    result = CliRunner().invoke(validator_main, [str(bad)])
    assert result.exit_code == 1


@pytest.mark.integration
def test_skill_validator_cli_reports_route_exit_codes(
    tmp_path: Path,
) -> None:
    """Return real process exits for routed and missing-route skills."""
    valid = write_skill(tmp_path, "route-valid")
    (valid.parent / "reference").mkdir()
    (valid.parent / "reference" / "details.md").write_text(
        "# Details\n", encoding="utf-8"
    )
    valid.write_text(
        valid.read_text(encoding="utf-8")
        + "- [Details](./reference/details.md)\n",
        encoding="utf-8",
    )
    project_root = Path(__file__).resolve().parents[1]
    passed = subprocess.run(
        [sys.executable, "-m", "cli.skill_validator", str(valid.parent)],
        cwd=project_root,
        capture_output=True,
        check=False,
        text=True,
    )
    assert passed.returncode == 0, passed.stderr
    passed_payload = json.loads(passed.stdout)
    assert next(
        check
        for check in passed_payload["checks"]
        if check["name"] == "reference-route"
    )["passed"]

    invalid = write_skill(tmp_path, "route-invalid")
    invalid.write_text(
        invalid.read_text(encoding="utf-8")
        + "- [Missing](./reference/missing.md)\n",
        encoding="utf-8",
    )
    failed = subprocess.run(
        [sys.executable, "-m", "cli.skill_validator", str(invalid.parent)],
        cwd=project_root,
        capture_output=True,
        check=False,
        text=True,
    )
    assert failed.returncode == 1
    failed_payload = json.loads(failed.stdout)
    route_result = next(
        check
        for check in failed_payload["checks"]
        if check["name"] == "reference-route"
    )
    assert route_result["passed"] is False
    assert "reference/missing.md" in route_result["detail"]


@pytest.mark.unit
def test_validator_voice_check_preserves_documentation_class_facts(
    tmp_path: Path,
) -> None:
    """Accept descriptive taxonomy in a passive documentation skill."""
    skill = write_skill(
        tmp_path,
        "project-reference",
        **{
            "class": "documentation",
            "description": "Use when project context is needed",
            "selection": {
                "role": "reference",
                "tags": {"actions": ["explain"]},
            },
        },
    )
    skill.write_text(
        skill.read_text(encoding="utf-8")
        + "\nThis reference is passive. The measurements are grouped by date.\n"
        + "Examples are explanatory; no target system has been inspected "
        "or executed here.\n",
        encoding="utf-8",
    )
    assert check_no_declarative_voice(skill.parent).passed


@pytest.mark.unit
def test_reference_route_requires_a_named_resolvable_route(
    tmp_path: Path,
) -> None:
    """Verify a route is required only for local reference files."""
    skill_dir = write_skill(tmp_path).parent
    assert check_reference_route(skill_dir).passed
    assert all(check["passed"] for check in run_all(skill_dir)["checks"])

    reference_dir = skill_dir / "reference"
    reference_dir.mkdir()
    assert check_reference_route(skill_dir).passed

    index_path = reference_dir / "README.md"
    index_path.write_text(
        "# Reference Index\n\n- `details.md`\n", encoding="utf-8"
    )
    (reference_dir / "details.md").write_text("# Details\n", encoding="utf-8")
    orphan = check_reference_route(skill_dir)
    assert not orphan.passed
    assert "names no route" in orphan.detail

    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        skill_file.read_text(encoding="utf-8")
        + "- [Reference index](./reference/README.md)\n",
        encoding="utf-8",
    )
    assert check_reference_route(skill_dir).passed
    assert all(check["passed"] for check in run_all(skill_dir)["checks"])

    index_path.write_text(
        "# Reference Index\n\n- [Details](./details.md)\n- `missing.md`\n",
        encoding="utf-8",
    )
    missing_detail = check_reference_route(skill_dir)
    assert not missing_detail.passed
    assert "reference/missing.md" in missing_detail.detail


@pytest.mark.unit
def test_reference_route_does_not_require_a_navigation_section(
    tmp_path: Path,
) -> None:
    """Verify a direct route passes with no final navigation heading."""
    skill = write_skill(tmp_path)
    skill.write_text(
        skill.read_text(encoding="utf-8").replace(
            "# Demo\nUse it.\n## Docs\nDocumentation.\n",
            "# Demo\nUse it.\n",
        )
        + "- [Details](./reference/details.md)\n",
        encoding="utf-8",
    )
    reference_dir = skill.parent / "reference"
    reference_dir.mkdir()
    (reference_dir / "details.md").write_text("# Details\n", encoding="utf-8")

    assert check_reference_route(skill.parent).passed
    results = run_all(skill.parent)["checks"]
    assert all(check["passed"] for check in results)
    assert "docs-last-section" not in {check["name"] for check in results}
