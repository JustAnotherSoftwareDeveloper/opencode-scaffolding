"""Unit tests for lib.skill_metadata packaged schema loader and validator."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from lib.json_schema import SchemaError
from lib.skill_metadata import (
    SCHEMA_FILENAME,
    collect_metadata_errors,
    load_skill_metadata_schema,
    normalize_skill_metadata,
    validate_selection_schema,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _minimal_frontmatter() -> dict[str, object]:
    return {
        "name": "sample-skill",
        "description": "Use when running schema tests for sample-skill.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["test"]},
        },
    }


def test_load_skill_metadata_schema_packaged_explicit_and_errors(
    tmp_path: Path,
) -> None:
    packaged = load_skill_metadata_schema()
    assert packaged["type"] == "object"
    assert SCHEMA_FILENAME == "skill-selection.schema.json"

    custom_path = tmp_path / "custom.schema.json"
    custom_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
    assert load_skill_metadata_schema(path=custom_path) == {"type": "object"}

    def _raise_os_error() -> str:
        raise OSError("disk error")

    with pytest.raises(SchemaError, match="Failed to read packaged"):
        load_skill_metadata_schema(resource_loader=_raise_os_error)

    with pytest.raises(SchemaError, match="Invalid JSON in packaged"):
        load_skill_metadata_schema(resource_loader=lambda: "{broken")

    with pytest.raises(SchemaError, match="must be a JSON object"):
        load_skill_metadata_schema(resource_loader=lambda: "[]")


def test_validate_selection_schema_default_and_explicit() -> None:
    valid = _minimal_frontmatter()
    assert validate_selection_schema(valid) == ()

    invalid: dict[str, object] = {"name": "BAD_NAME"}
    issues = validate_selection_schema(invalid)
    assert len(issues) > 0

    custom_schema: dict[str, object] = {
        "type": "object",
        "required": ["custom"],
    }
    assert validate_selection_schema({"custom": 1}, schema=custom_schema) == ()
    assert len(validate_selection_schema({}, schema=custom_schema)) == 1


def test_version_64_and_license_128_caps() -> None:
    ok_payload = _minimal_frontmatter()
    ok_payload["version"] = "v" * 64
    ok_payload["license"] = "L" * 128
    assert collect_metadata_errors(ok_payload) == ()
    assert validate_selection_schema(ok_payload) == ()
    meta = normalize_skill_metadata(ok_payload)
    assert meta.version == "v" * 64
    assert meta.license == "L" * 128

    long_version = _minimal_frontmatter()
    long_version["version"] = "v" * 65
    assert collect_metadata_errors(long_version) != ()
    assert validate_selection_schema(long_version) != ()

    long_license = _minimal_frontmatter()
    long_license["license"] = "L" * 129
    assert collect_metadata_errors(long_license) != ()
    assert validate_selection_schema(long_license) != ()
