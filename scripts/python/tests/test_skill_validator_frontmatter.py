"""Unit tests for FM-001, BODY-001, STEP-001, and ROLE-001."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from _skill_validator_helpers import profile_data, rules, write_skill

from lib.skill_validator.canonical import (
    check_body_nonempty,
    check_frontmatter,
    check_passive_role,
    check_step_shape,
    discover_workspace,
)

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# FM-001
# ---------------------------------------------------------------------------


def test_frontmatter_accepts_a_valid_profile(tmp_path: Path) -> None:
    """A valid profile and directory identity produce no FM-001 result."""
    root = write_skill(tmp_path)
    assert check_frontmatter(discover_workspace(root)) == []


def test_frontmatter_rejects_invalid_class_and_schema_paths(
    tmp_path: Path,
) -> None:
    """Schema violations name their JSON path."""
    root = write_skill(tmp_path, data=profile_data("demo"))
    text = (root / "SKILL.md").read_text(encoding="utf-8")
    (root / "SKILL.md").write_text(
        text.replace("class: operation", "class: nonsense"),
        encoding="utf-8",
    )
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "class" in result[0].message


def test_frontmatter_rejects_name_directory_mismatch(
    tmp_path: Path,
) -> None:
    """A canonical name that differs from the directory fails FM-001."""
    root = write_skill(
        tmp_path,
        data=profile_data("different-name"),
    )
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "does not match directory" in result[0].message


def test_frontmatter_rejects_missing_and_malformed(
    tmp_path: Path,
) -> None:
    """Missing delimiters, bad YAML, and non-mapping data fail closed."""
    missing = tmp_path / "skills" / "missing"
    missing.mkdir(parents=True)
    assert (
        "could not be read"
        in check_frontmatter(discover_workspace(missing))[0].message
    )

    no_delimiter = tmp_path / "skills" / "no-delimiter"
    no_delimiter.mkdir(parents=True)
    (no_delimiter / "SKILL.md").write_text("# Body only\n", encoding="utf-8")
    assert (
        "must start"
        in check_frontmatter(discover_workspace(no_delimiter))[0].message
    )

    no_close = tmp_path / "skills" / "no-close"
    no_close.mkdir(parents=True)
    (no_close / "SKILL.md").write_text(
        "---\nname: no-close\n", encoding="utf-8"
    )
    assert (
        "closing delimiter"
        in check_frontmatter(discover_workspace(no_close))[0].message
    )

    bad_yaml = tmp_path / "skills" / "bad-yaml"
    bad_yaml.mkdir(parents=True)
    (bad_yaml / "SKILL.md").write_text(
        "---\nname: [broken\n---\n1. Work.\n", encoding="utf-8"
    )
    assert (
        "YAML parse error"
        in check_frontmatter(discover_workspace(bad_yaml))[0].message
    )

    non_mapping = tmp_path / "skills" / "non-mapping"
    non_mapping.mkdir(parents=True)
    (non_mapping / "SKILL.md").write_text(
        "---\n- one\n- two\n---\n1. Work.\n", encoding="utf-8"
    )
    assert (
        "must be a mapping"
        in check_frontmatter(discover_workspace(non_mapping))[0].message
    )


def test_frontmatter_reports_semantic_profile_errors(
    tmp_path: Path,
) -> None:
    """Metadata semantics outside the schema still fail FM-001."""
    data = profile_data(
        "demo",
        selection={
            "role": "owner",
            "tags": {"actions": ["validate"]},
            "supports": ["demo"],
        },
    )
    root = write_skill(tmp_path, data=data)
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "cannot contain the skill itself" in result[0].message


def test_frontmatter_reports_root_schema_errors(tmp_path: Path) -> None:
    """A root-level required-field error omits a JSON path prefix."""
    data = profile_data("demo")
    del data["description"]
    root = write_skill(tmp_path, data=data)
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "required" in result[0].message
    assert not result[0].message.startswith(": ")


def test_frontmatter_handles_unreadable_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable entrypoint is an FM-001 failure."""
    root = write_skill(tmp_path)
    workspace = discover_workspace(root)
    blocked = workspace.entrypoint
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    result = check_frontmatter(workspace)
    assert rules(result) == ["FM-001"]
    assert "could not be read" in result[0].message


# ---------------------------------------------------------------------------
# BODY-001, STEP-001, ROLE-001
# ---------------------------------------------------------------------------


def test_body_requires_nonempty_content(tmp_path: Path) -> None:
    """Whitespace-only bodies fail BODY-001; text passes."""
    root = write_skill(tmp_path, body="\n   \n")
    result = check_body_nonempty(discover_workspace(root))
    assert rules(result) == ["BODY-001"]

    good = write_skill(tmp_path, name="good", body="\nReference.\n")
    assert check_body_nonempty(discover_workspace(good)) == []


def test_step_shape_follows_the_entrypoint_class(tmp_path: Path) -> None:
    """Active classes need numbered steps; passive classes forbid them."""
    operation = write_skill(tmp_path, name="operation", body="\nNo steps.\n")
    assert rules(check_step_shape(discover_workspace(operation))) == [
        "STEP-001"
    ]

    with_paren = write_skill(
        tmp_path, name="paren", body="\n1) Apply the rule.\n"
    )
    assert check_step_shape(discover_workspace(with_paren)) == []

    documentation = write_skill(
        tmp_path,
        name="documentation",
        class_name="documentation",
        role="reference",
        body="\n1. This is not allowed.\n",
    )
    result = check_step_shape(discover_workspace(documentation))
    assert rules(result) == ["STEP-001"]
    assert result[0].line is not None
    assert result[0].line > 1


def test_step_shape_ignores_code_and_comments(tmp_path: Path) -> None:
    """Numbered markers in code, comments, and code spans do not count."""
    fenced = write_skill(
        tmp_path,
        name="fenced",
        body="\n```text\n1. Not a step.\n```\n",
    )
    assert rules(check_step_shape(discover_workspace(fenced))) == ["STEP-001"]

    commented = write_skill(
        tmp_path,
        name="commented",
        body="\n<!--\n1. Hidden.\n-->\n",
    )
    assert rules(check_step_shape(discover_workspace(commented))) == [
        "STEP-001"
    ]

    inline = write_skill(
        tmp_path,
        name="inline",
        body="\nUse `1. text` as an example.\n",
    )
    assert rules(check_step_shape(discover_workspace(inline))) == ["STEP-001"]


def test_step_shape_uses_raw_class_when_schema_is_invalid(
    tmp_path: Path,
) -> None:
    """A valid class still drives step shape when other schema fields fail."""
    data = profile_data("demo")
    del data["description"]
    root = write_skill(tmp_path, data=data, body="\nNo steps.\n")
    assert rules(check_step_shape(discover_workspace(root))) == ["STEP-001"]

    invalid = write_skill(tmp_path, name="invalid-class", body="\nNo steps.\n")
    text = (invalid / "SKILL.md").read_text(encoding="utf-8")
    (invalid / "SKILL.md").write_text(
        text.replace("class: operation", "class: nonsense"),
        encoding="utf-8",
    )
    assert check_step_shape(discover_workspace(invalid)) == []


def test_step_shape_allows_explanatory_lists_in_references(
    tmp_path: Path,
) -> None:
    """Reference documents may carry explanatory numbered lists."""
    root = write_skill(
        tmp_path,
        name="passive",
        class_name="planning",
        role="reference",
        body="\nPlanning reference.\n",
        files={"reference/details.md": "1. Explain the data.\n"},
    )
    assert check_step_shape(discover_workspace(root)) == []


def test_body_and_shape_skip_an_unreadable_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Body, step, and role checks defer to FM-001 on an unreadable file."""
    root = write_skill(tmp_path)
    workspace = discover_workspace(root)
    blocked = workspace.entrypoint
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    assert check_body_nonempty(workspace) == []
    assert check_step_shape(workspace) == []
    assert check_passive_role(workspace) == []


def test_passive_role_rule(tmp_path: Path) -> None:
    """Planning and documentation classes must use the reference role."""
    wrong = write_skill(
        tmp_path,
        name="wrong-role",
        class_name="documentation",
        role="owner",
        body="\nReference.\n",
    )
    result = check_passive_role(discover_workspace(wrong))
    assert rules(result) == ["ROLE-001"]

    right = write_skill(
        tmp_path,
        name="right-role",
        class_name="documentation",
        role="reference",
        body="\nReference.\n",
    )
    assert check_passive_role(discover_workspace(right)) == []

    active = write_skill(tmp_path, name="active", role="owner")
    assert check_passive_role(discover_workspace(active)) == []
