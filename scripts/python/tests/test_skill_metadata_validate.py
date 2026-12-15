"""Unit tests for lib.skill_metadata and cli.validate_skill_meta callback."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from cli.validate_skill_meta import main as validate_meta_main
from lib.skill_metadata import (
    SkillMetadataError,
    extract_frontmatter_text,
    load_skill_metadata_schema,
    normalize_skill_metadata,
    validate_frontmatter,
    validate_skill_file,
)

pytestmark = pytest.mark.unit


def _valid_profile(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "name": "demo-skill",
        "description": "Use when demonstrating metadata validation.",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["demo"]},
            "aliases": ["demo"],
            "use_when": ["a demo is requested"],
            "not_for": ["production work"],
            "supports": ["helper-skill"],
        },
        "class": "operation",
        "version": "1.0.0",
        "metadata": {"owner": "core"},
    }
    base.update(overrides)
    return base


def test_normalize_skill_metadata_and_roundtrip_dict() -> None:
    """Normalize a full profile and project exact required + optional keys."""
    meta = normalize_skill_metadata(_valid_profile())
    assert meta.name == "demo-skill"
    assert meta.skill_class == "operation"
    projected = meta.to_dict()
    assert projected["name"] == "demo-skill"
    assert projected["selection"]["aliases"] == ["demo"]
    assert projected["selection"]["supports"] == ["helper-skill"]
    assert projected["version"] == "1.0.0"
    assert projected["metadata"] == {"owner": "core"}

    schema = load_skill_metadata_schema()
    assert schema["type"] == "object"


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        ("not-a-mapping", "must be an object"),
        ({**_valid_profile(), "routing": {}}, "obsolete metadata fields"),
        ({**_valid_profile(), "extra_key": "x"}, "unknown metadata fields"),
        (_valid_profile(name="Bad_Name"), "canonical skill name"),
        (_valid_profile(name=" leading"), "trimmed single-line"),
        (_valid_profile(name="a" * 129), "exceeds 128 characters"),
        (_valid_profile(**{"class": "bogus"}), "canonical skill class"),
        (_valid_profile(selection="bad"), "selection is required"),
        (
            _valid_profile(
                selection={"role": "owner", "tags": {"actions": ["x"]}, "z": 1}
            ),
            "unknown selection fields",
        ),
        (
            _valid_profile(
                selection={"role": "bad", "tags": {"actions": ["x"]}}
            ),
            "selection.role",
        ),
        (
            _valid_profile(selection={"role": "owner", "tags": {}}),
            "at least one tag group",
        ),
        (
            _valid_profile(
                selection={"role": "owner", "tags": {"bogus": ["x"]}}
            ),
            "unknown tag groups",
        ),
        (
            _valid_profile(
                selection={"role": "owner", "tags": {"actions": []}}
            ),
            "non-empty string array",
        ),
        (
            _valid_profile(
                selection={
                    "role": "owner",
                    "tags": {"actions": [f"a{i}" for i in range(33)]},
                }
            ),
            "exceeds 32 entries",
        ),
        (
            _valid_profile(
                selection={"role": "owner", "tags": {"actions": ["x", "x"]}}
            ),
            "must be unique",
        ),
        (
            _valid_profile(
                selection={
                    "role": "owner",
                    "tags": {"actions": ["x"]},
                    "supports": ["BAD_NAME"],
                }
            ),
            "canonical skill names",
        ),
        (
            _valid_profile(
                selection={
                    "role": "owner",
                    "tags": {"actions": ["x"]},
                    "supports": ["demo-skill"],
                }
            ),
            "cannot contain the skill itself",
        ),
        (_valid_profile(metadata="not-dict"), "metadata must be an object"),
    ],
)
def test_normalize_skill_metadata_rejects_invalid_inputs(
    payload: object, match: str
) -> None:
    """Reject malformed, obsolete, unknown, or violating profiles."""
    with pytest.raises(SkillMetadataError, match=match):
        normalize_skill_metadata(payload)
    assert validate_frontmatter(payload)


def test_validate_skill_file_covers_missing_unreadable_yaml_and_valid(
    tmp_path: Path,
) -> None:
    """Handle missing files, read errors, missing fences, bad YAML, and ok."""
    assert extract_frontmatter_text("no fences") is None
    assert extract_frontmatter_text("---\nname: x\n") is None

    absent = tmp_path / "missing.md"
    assert validate_skill_file(absent)["valid"] is False

    unreadable = tmp_path / "bad.md"
    unreadable.write_bytes(b"\xff\xfe")
    assert "Cannot read file" in validate_skill_file(unreadable)["errors"][0]

    no_fm = tmp_path / "nofm.md"
    no_fm.write_text("# No frontmatter\n", encoding="utf-8")
    assert validate_skill_file(no_fm)["valid"] is False

    bad_yaml = tmp_path / "badyaml.md"
    bad_yaml.write_text("---\nname: [broken\n---\n", encoding="utf-8")
    assert "YAML parse error" in validate_skill_file(bad_yaml)["errors"][0]

    valid_file = tmp_path / "SKILL.md"
    valid_file.write_text(
        "---\n"
        "name: demo-skill\n"
        "description: Valid skill.\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions: [demo]\n"
        "class: operation\n"
        "---\n# Body\n",
        encoding="utf-8",
    )
    assert validate_skill_file(valid_file) == {"valid": True, "errors": []}


def test_validate_skill_meta_cli_callback_json_text_and_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exercise cli.validate_skill_meta callback directly for JSON and text."""
    assert validate_meta_main.callback is not None
    good = tmp_path / "good.md"
    good.write_text(
        "---\nname: demo\ndescription: Demo.\nselection:\n  role: owner\n"
        "  tags:\n    actions: [run]\nclass: operation\n---\n# Demo\n",
        encoding="utf-8",
    )
    bad = tmp_path / "bad.md"
    bad.write_text("# No frontmatter\n", encoding="utf-8")

    validate_meta_main.callback(
        skill_paths=(str(good),), output_format="json", verbose=True
    )
    captured = capsys.readouterr()
    assert json.loads(captured.out)["valid"] is True
    assert "Validating:" in captured.err

    with pytest.raises(SystemExit) as exc:
        validate_meta_main.callback(
            skill_paths=(str(good), str(bad)),
            output_format="text",
            verbose=False,
        )
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "VALID" in out
    assert "INVALID" in out

    with patch.object(Path, "read_text", side_effect=OSError("perm denied")):
        res = validate_skill_file(good)
    assert res["valid"] is False
