"""Schema structural invariant tests for schemas/task-packet.schema.json."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from lib.json_schema import load_schema, validate_draft7

pytestmark = pytest.mark.unit

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3] / "schemas" / "task-packet.schema.json"
)
assert SCHEMA_PATH.is_file(), f"Schema not found at {SCHEMA_PATH}"


def _planning_context(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "planningSkills": ["python-domain-planning"],
        "assumptions": ["Default timeout is 30 seconds."],
        "sharedContracts": ["CLI exits 2 on invalid arguments."],
    }
    base.update(overrides)
    return base


@pytest.fixture(scope="module")
def schema_dict() -> dict[str, object]:
    """Load the canonical task-packet schema once per module."""
    return load_schema(SCHEMA_PATH)


@pytest.fixture(scope="module")
def task_schema(schema_dict: dict[str, object]) -> dict[str, object]:
    """Draft-07 schema targeting the TaskPacket definition directly."""
    return {
        "$ref": "#/definitions/TaskPacket",
        "definitions": schema_dict["definitions"],
    }


@pytest.fixture
def minimal_task() -> dict[str, object]:
    """A minimal valid task packet with all required fields."""
    return {
        "taskId": "minimal",
        "purpose": "Validate the task packet schema invariants",
        "context": (
            "Schema lives under schemas/task-packet.schema.json. "
            "Non-goal: unrelated skills."
        ),
        "contracts": [],
        "filesToRead": ["schemas/task-packet.schema.json"],
        "filesToWrite": ["src/output.py"],
        "skills": ["enterprise-python-writer"],
        "executionInstructions": [
            {"step": 1, "action": "Load the schema"},
            {"step": 2, "action": "Validate invariants"},
        ],
        "verification": ["uv run pytest tests/test_sequential_schema.py -q"],
        "expectedOutput": "Summary of schema validation results",
        "dependencies": [],
    }


@pytest.fixture
def full_task() -> dict[str, object]:
    """A full valid task packet with contracts, dependencies, and steps."""
    return {
        "taskId": "full",
        "purpose": "Implement cache layer with unit tests",
        "context": "SQLite cache module. Non-goal: remote Redis backend.",
        "contracts": [
            "CacheStore.get(key: str) -> bytes | None",
            "CacheStore.set(key: str, value: bytes, ttl_s: int) -> None",
        ],
        "filesToRead": ["src/main.py", "src/lib.py"],
        "filesToWrite": ["src/cache.py", "tests/test_cache.py"],
        "skills": ["enterprise-python-writer", "python-style-guide"],
        "executionInstructions": [
            {"step": 1, "action": "Define CacheStore class"},
            {"step": 2, "action": "Add TTL expiration logic"},
            {
                "step": 3,
                "action": "Write unit tests",
                "verification": "All tests pass",
            },
        ],
        "verification": [
            "uv run pytest tests/test_cache.py -q",
            "uv run ruff check src/cache.py tests/test_cache.py",
        ],
        "expectedOutput": "CacheStore module path and passing test summary",
        "dependencies": [
            {
                "taskId": "minimal",
                "handoff": "Schema contract in schemas/task-packet.schema.json",
            }
        ],
    }


class TestValidPackets:
    """Valid task packets under the reformed schema."""

    def test_minimal_and_full_tasks_validate(
        self,
        task_schema: dict[str, object],
        minimal_task: dict[str, object],
        full_task: dict[str, object],
    ) -> None:
        assert validate_draft7(minimal_task, task_schema) == ()
        assert validate_draft7(full_task, task_schema) == ()

    def test_multiple_tasks_in_root(
        self,
        schema_dict: dict[str, object],
        minimal_task: dict[str, object],
        full_task: dict[str, object],
    ) -> None:
        packet: dict[str, object] = {
            "summary": "Implement cache feature with schema checks.",
            "slug": "cache-feature",
            "planningContext": _planning_context(),
            "tasks": [minimal_task, full_task],
        }
        assert validate_draft7(packet, schema_dict) == ()

    def test_non_ascii_summary_is_valid_when_slug_is_supplied(
        self,
        schema_dict: dict[str, object],
        minimal_task: dict[str, object],
    ) -> None:
        packet: dict[str, object] = {
            "summary": "公開用の計画 — naïve café",
            "slug": "published-plan",
            "planningContext": _planning_context(planningSkills=[]),
            "tasks": [minimal_task],
        }
        assert validate_draft7(packet, schema_dict) == ()


class TestInvalidPackets:
    """Packets rejected by the reformed schema."""

    def test_extra_unknown_task_field_rejected(
        self,
        task_schema: dict[str, object],
        minimal_task: dict[str, object],
    ) -> None:
        task = {**minimal_task, "unknownField": "nope"}
        assert validate_draft7(task, task_schema)

    def test_flat_array_rejected(
        self,
        schema_dict: dict[str, object],
        minimal_task: dict[str, object],
    ) -> None:
        assert validate_draft7([minimal_task], schema_dict)

    def test_empty_task_array_rejected(
        self,
        schema_dict: dict[str, object],
    ) -> None:
        packet: dict[str, object] = {
            "summary": "No tasks.",
            "slug": "no-tasks",
            "planningContext": _planning_context(),
            "tasks": [],
        }
        issues = validate_draft7(packet, schema_dict)
        assert any("should be non-empty" in issue.message for issue in issues)

    def test_missing_planning_context_rejected(
        self,
        schema_dict: dict[str, object],
        minimal_task: dict[str, object],
    ) -> None:
        packet: dict[str, object] = {
            "summary": "Missing planning context.",
            "slug": "missing-planning-context",
            "tasks": [minimal_task],
        }
        issues = validate_draft7(packet, schema_dict)
        assert any(
            "'planningContext' is a required" in issue.message for issue in issues
        )

    def test_dependency_without_handoff_rejected(
        self,
        task_schema: dict[str, object],
        minimal_task: dict[str, object],
    ) -> None:
        task = {**minimal_task, "dependencies": [{"taskId": "prior"}]}
        issues = validate_draft7(task, task_schema)
        assert any("'handoff' is a required" in issue.message for issue in issues)

    @pytest.mark.parametrize(
        "invalid_slug",
        ["", "Uppercase", "unicode-ß", "repeated--separator", "a" * 81],
    )
    def test_invalid_slugs_rejected(
        self,
        schema_dict: dict[str, object],
        minimal_task: dict[str, object],
        invalid_slug: str,
    ) -> None:
        packet: dict[str, object] = {
            "summary": "Bad slug.",
            "slug": invalid_slug,
            "planningContext": _planning_context(),
            "tasks": [minimal_task],
        }
        assert validate_draft7(packet, schema_dict)


class TestSchemaStructuralInvariants:
    """Structural invariants of schemas/task-packet.schema.json."""

    def test_root_required_fields_and_closed_object(
        self,
        schema_dict: dict[str, object],
    ) -> None:
        assert schema_dict["required"] == [
            "summary",
            "slug",
            "planningContext",
            "tasks",
        ]
        assert schema_dict.get("additionalProperties") is False
        assert schema_dict.get("title") == "TaskPacketDocument"
        schema_uri = schema_dict["$schema"]
        assert isinstance(schema_uri, str)
        assert "draft-07" in schema_uri

    def test_task_packet_required_fields_and_limits(
        self,
        schema_dict: dict[str, object],
    ) -> None:
        defs = cast("dict[str, dict[str, object]]", schema_dict["definitions"])
        task_def = defs["TaskPacket"]
        expected = {
            "taskId",
            "purpose",
            "context",
            "contracts",
            "filesToRead",
            "filesToWrite",
            "skills",
            "executionInstructions",
            "verification",
            "expectedOutput",
            "dependencies",
        }
        required = cast("list[str]", task_def["required"])
        task_props = cast("dict[str, dict[str, object]]", task_def["properties"])
        root_props = cast("dict[str, dict[str, object]]", schema_dict["properties"])
        assert set(required) == expected
        assert set(task_props) == expected
        assert task_def.get("additionalProperties") is False
        assert task_props["executionInstructions"]["maxItems"] == 10
        assert task_props["skills"]["maxItems"] == 4
        assert "maxItems" not in root_props["tasks"]
