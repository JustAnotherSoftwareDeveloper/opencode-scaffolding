"""Unit contracts for canonical skill validation and retained metadata.

The retired aggregate checks are no longer exercised here. The surviving suite
tests the canonical rule engine and the retained ``validate-skill-meta`` core.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from lib.skill_validator.canonical import (
    discover_workspace,
    validate_skill_workspace,
    validate_workspace,
)
from lib.validate_skill_meta import core as meta_core

pytestmark = pytest.mark.unit


def _profile(name: str = "demo-skill", skill_class: str = "operation") -> dict:
    return {
        "name": name,
        "description": "Use when checking a skill profile",
        "class": skill_class,
        "selection": {
            "role": "reference" if skill_class == "documentation" else "owner",
            "tags": {"actions": ["validate"]},
        },
    }


def _write_skill(
    root: Path,
    *,
    name: str = "demo-skill",
    skill_class: str = "operation",
    body: str = "1. Validate.\n",
) -> Path:
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "SKILL.md"
    path.write_text(
        "---\n"
        + yaml.safe_dump(_profile(name, skill_class), sort_keys=False)
        + "---\n"
        + body,
        encoding="utf-8",
    )
    return path


def test_canonical_workspace_returns_no_diagnostics_for_a_clean_skill(
    tmp_path: Path,
) -> None:
    """A valid operation skill produces no canonical diagnostics."""
    skill = _write_skill(tmp_path)

    assert validate_skill_workspace(skill.parent) == ()


def test_canonical_workspace_surfaces_metadata_and_step_failures(
    tmp_path: Path,
) -> None:
    """Invalid metadata and a missing numbered step fail canonically."""
    wrong_name = _write_skill(
        tmp_path,
        name="expected-name",
        body="No numbered step.\n",
    )
    text = wrong_name.read_text(encoding="utf-8").replace(
        "name: expected-name", "name: other-name"
    )
    wrong_name.write_text(text, encoding="utf-8")

    result = validate_skill_workspace(wrong_name.parent)
    rules = [item.rule for item in result]

    assert "FM-001" in rules
    assert "STEP-001" in rules
    assert any("does not match directory" in item.message for item in result)


def test_validate_workspace_binds_an_already_selected_workspace(
    tmp_path: Path,
) -> None:
    """The single-worker binding validates the given selection."""
    skill = _write_skill(tmp_path)
    workspace = discover_workspace(skill)

    assert validate_workspace(workspace) == ()


def test_validate_skill_meta_extracts_and_validates_frontmatter(
    tmp_path: Path,
) -> None:
    """Validate frontmatter boundaries and report normalization failures."""
    valid = _write_skill(tmp_path, name="meta-profile")
    text = valid.read_text(encoding="utf-8")
    frontmatter = meta_core._extract_frontmatter(text)
    assert frontmatter is not None
    assert meta_core._extract_frontmatter("body") is None
    assert meta_core._extract_frontmatter("---\nname: x\n") is None
    parsed = yaml.safe_load(frontmatter)
    assert meta_core.validate_frontmatter(parsed) == []
    assert meta_core.validate_frontmatter(None)
    assert meta_core.validate_skill_file(valid) == {"valid": True, "errors": []}

    no_front = tmp_path / "no-front.md"
    no_front.write_text("body", encoding="utf-8")
    assert "must start" in meta_core.validate_skill_file(no_front)["errors"][0]
    invalid_yaml = tmp_path / "invalid-yaml.md"
    invalid_yaml.write_text("---\nname: [bad\n---\n", encoding="utf-8")
    yaml_result = meta_core.validate_skill_file(invalid_yaml)
    assert "YAML parse error" in yaml_result["errors"][0]


def test_validate_skill_meta_returns_file_read_and_validator_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Return consistent results for missing, undecodable, and failed reads."""
    absent = meta_core.validate_skill_file(tmp_path / "missing.md")
    assert not absent["valid"] and "File not found" in absent["errors"][0]

    invalid_bytes = tmp_path / "undecodable.md"
    invalid_bytes.write_bytes(b"\xff")
    undecodable = meta_core.validate_skill_file(invalid_bytes)
    assert not undecodable["valid"]
    assert "Cannot read file" in undecodable["errors"][0]

    valid = _write_skill(tmp_path, name="raised-validator")
    monkeypatch.setattr(
        meta_core,
        "validate_frontmatter",
        lambda _: (_ for _ in ()).throw(ValueError("invalid selection")),
    )
    result = meta_core.validate_skill_file(valid)
    assert result == {
        "valid": False,
        "errors": ["Selection metadata is invalid: invalid selection"],
    }
