"""Unit tests for lib.json_schema loading, caching, and Draft-07/2020-12 validation."""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING, cast

import pytest

from lib.errors import OpenCodeScriptError
from lib.json_schema import (
    SchemaDraft,
    SchemaError,
    SchemaIssue,
    format_issues,
    load_schema,
    validate_draft7,
    validate_draft202012,
    validate_schema,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def test_schema_error_and_issue_formatting() -> None:
    err = SchemaError("broken schema")
    assert isinstance(err, OpenCodeScriptError)
    assert err.path is None

    root_issue = SchemaIssue(path=(), message="is not of type 'object'")
    nested_issue = SchemaIssue(path=("items", "0", "name"), message="is too short")

    assert root_issue.path_display == "<root>"
    assert root_issue.formatted == "<root>: is not of type 'object'"
    assert nested_issue.path_display == "items.0.name"
    assert nested_issue.formatted == "items.0.name: is too short"
    assert format_issues((root_issue, nested_issue)) == (
        "<root>: is not of type 'object'",
        "items.0.name: is too short",
    )
    assert format_issues(()) == ()


def test_load_schema_valid_missing_invalid_utf8_bad_json_and_non_object(
    tmp_path: Path,
) -> None:
    valid_path = tmp_path / "valid.schema.json"
    valid_path.write_text(
        json.dumps({"type": "object", "required": ["id"]}),
        encoding="utf-8",
    )
    loaded = load_schema(valid_path)
    assert loaded == {"type": "object", "required": ["id"]}

    missing = tmp_path / "missing.schema.json"
    with pytest.raises(SchemaError, match="Failed to read schema") as missing_exc:
        load_schema(missing)
    assert missing_exc.value.path == missing

    bad_utf8 = tmp_path / "bad-utf8.schema.json"
    bad_utf8.write_bytes(b"\xff\xfe")
    with pytest.raises(SchemaError, match="Failed to read schema") as utf8_exc:
        load_schema(bad_utf8)
    assert utf8_exc.value.path == bad_utf8

    bad_json = tmp_path / "bad.schema.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(SchemaError, match="Invalid JSON") as json_exc:
        load_schema(bad_json)
    assert json_exc.value.path == bad_json

    list_json = tmp_path / "list.schema.json"
    list_json.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(SchemaError, match="must be a JSON object") as type_exc:
        load_schema(list_json)
    assert type_exc.value.path == list_json


def test_validate_draft7_valid_invalid_and_bad_spec() -> None:
    schema: dict[str, object] = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "required": ["name", "tags"],
        "properties": {
            "name": {"type": "string", "minLength": 2},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
        "additionalProperties": False,
    }

    # Verify MappingProxyType and tuple normalization succeed seamlessly.
    valid_instance = MappingProxyType(
        {
            "name": "ok",
            "tags": ("one", "two"),
        }
    )
    assert validate_draft7(valid_instance, schema) == ()

    issues = validate_draft7({"name": "x", "tags": [123], "extra": True}, schema)
    assert len(issues) == 3
    assert [issue.path for issue in issues] == [(), ("name",), ("tags", "0")]

    invalid_spec: dict[str, object] = {"type": "not-a-valid-type"}
    with pytest.raises(SchemaError, match="Invalid draft-07 schema"):
        validate_draft7({}, invalid_spec)


def test_validate_draft202012_valid_invalid_and_bad_spec() -> None:
    schema: dict[str, object] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": ["meta"],
        "properties": {
            "meta": {
                "type": "object",
                "required": ["count"],
                "properties": {"count": {"type": "integer", "minimum": 1}},
            }
        },
    }

    valid = MappingProxyType({"meta": MappingProxyType({"count": 3})})
    assert validate_draft202012(valid, schema) == ()
    assert validate_schema(valid, schema, draft=SchemaDraft.DRAFT202012) == ()

    issues = validate_draft202012({"meta": {"count": 0}}, schema)
    assert len(issues) == 1
    assert issues[0].path == ("meta", "count")

    bad_spec: dict[str, object] = {"type": 999}
    with pytest.raises(SchemaError, match="Invalid draft-2020-12 schema"):
        validate_draft202012({}, bad_spec)

    with pytest.raises(AssertionError):
        validate_schema(
            {},
            {"type": "object"},
            draft=cast("SchemaDraft", "unsupported-draft"),
        )


@pytest.mark.parametrize(
    ("instance", "expected_type"),
    [
        pytest.param({1: "a", "1": "b"}, "int", id="int-collides-with-str"),
        pytest.param({True: "x"}, "bool", id="bool-key"),
        pytest.param({"outer": MappingProxyType({2: "v"})}, "int", id="nested-int"),
    ],
)
def test_validate_schema_rejects_non_string_mapping_keys(
    instance: object,
    expected_type: str,
) -> None:
    schema: dict[str, object] = {"type": "object"}
    with pytest.raises(SchemaError, match=f"got {expected_type}"):
        validate_draft7(instance, schema)


def test_validate_schema_wraps_non_json_serializable_schemas() -> None:
    non_serializable: dict[str, object] = {"type": "object", "default": object()}
    with pytest.raises(SchemaError, match="not JSON-serializable"):
        validate_draft7({}, non_serializable)

    nan_schema: dict[str, object] = {"type": "number", "const": float("nan")}
    with pytest.raises(SchemaError, match="not JSON-serializable"):
        validate_draft202012(1, nan_schema)

    circular: dict[str, object] = {"type": "object"}
    circular["self"] = circular
    with pytest.raises(SchemaError, match="not JSON-serializable"):
        validate_draft7({}, circular)
