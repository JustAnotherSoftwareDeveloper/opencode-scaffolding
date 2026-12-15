"""Unit tests for repo-relative JSON Schema loading and validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lib.shared import (
    default_repo_root,
    load_schema,
    load_task_packet_schema,
    load_worker_result_schema,
    validate_json_schema,
    validate_required_keys,
    validate_type,
)

pytestmark = pytest.mark.unit


def test_repo_relative_schema_loaders_resolve_from_repo_and_override(
    tmp_path: Path,
) -> None:
    """Load canonical schemas via Path(__file__) with repo_root override."""
    assert (
        default_repo_root() / "schemas" / "task-packet.schema.json"
    ).is_file()
    task_schema = load_task_packet_schema()
    worker_schema = load_worker_result_schema()
    assert task_schema["type"] == "object"
    assert worker_schema["type"] == "object"

    custom_schemas = tmp_path / "schemas"
    custom_schemas.mkdir()
    (custom_schemas / "task-packet.schema.json").write_text(
        json.dumps({"title": "custom-task", "type": "object"}),
        encoding="utf-8",
    )
    (custom_schemas / "worker-result.schema.json").write_text(
        json.dumps({"title": "custom-worker", "type": "object"}),
        encoding="utf-8",
    )
    assert load_task_packet_schema(repo_root=tmp_path)["title"] == "custom-task"
    assert (
        load_worker_result_schema(repo_root=tmp_path)["title"]
        == "custom-worker"
    )


def test_load_schema_rejects_non_object_json(tmp_path: Path) -> None:
    """Raise ValueError when a schema file does not contain a JSON object."""
    bad = tmp_path / "bad.schema.json"
    bad.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        load_schema(bad)


def test_validation_helpers_report_missing_keys_types_and_schema_errors() -> (
    None
):
    """Verify key, type, and JSON Schema validation pass and failure paths."""
    assert validate_required_keys({"a": 1, "b": 2}, ["a", "b"]) == []
    assert validate_required_keys({"a": 1}, ["a", "b", "c"]) == ["b", "c"]

    assert validate_type({"n": 5, "s": "ok"}, {"n": int, "s": str}) == []
    type_errs = validate_type({"n": "bad"}, {"n": int, "absent": str})
    assert len(type_errs) == 1
    assert "expected int, got str" in type_errs[0]

    schema = {
        "type": "object",
        "required": ["name"],
        "properties": {"name": {"type": "string"}},
    }
    assert validate_json_schema({"name": "ok"}, schema) == []
    schema_errs = validate_json_schema({"name": 42}, schema)
    assert len(schema_errs) == 1
