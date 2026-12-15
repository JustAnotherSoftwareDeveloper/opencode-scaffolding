"""Schema structural invariant tests for schemas/task-packet.schema.json."""

from __future__ import annotations

from pathlib import Path

import jsonschema
import pytest

from lib.shared import load_schema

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
def schema_dict() -> dict:
    """Load the canonical task-packet schema once per module."""
    return load_schema(SCHEMA_PATH)


@pytest.fixture(scope="module")
def root_validator(schema_dict: dict) -> jsonschema.Draft7Validator:
    """Draft7Validator for the root TaskPacketDocument schema."""
    return jsonschema.Draft7Validator(
        schema_dict,
        format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER,
    )


@pytest.fixture(scope="module")
def task_validator(schema_dict: dict) -> jsonschema.Draft7Validator:
    """Draft7Validator for the TaskPacket definition."""
    task_schema = {
        "$ref": "#/definitions/TaskPacket",
        "definitions": schema_dict["definitions"],
    }
    return jsonschema.Draft7Validator(
        task_schema,
        format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER,
    )


@pytest.fixture
def minimal_task() -> dict:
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
        "skills": ["python-project-writer"],
        "executionInstructions": [
            {"step": 1, "action": "Load the schema"},
            {"step": 2, "action": "Validate invariants"},
        ],
        "verification": ["uv run pytest tests/test_sequential_schema.py -q"],
        "expectedOutput": "Summary of schema validation results",
        "dependencies": [],
    }


@pytest.fixture
def full_task() -> dict:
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
        "skills": ["python-project-writer", "python-source-style-guide"],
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
        task_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
        full_task: dict,
    ) -> None:
        """Verify minimal and full task objects satisfy TaskPacket."""
        task_validator.validate(minimal_task)
        task_validator.validate(full_task)

    def test_multiple_tasks_in_root(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
        full_task: dict,
    ) -> None:
        """Verify multiple tasks validate under the root schema."""
        packet = {
            "summary": "Implement cache feature with schema checks.",
            "slug": "cache-feature",
            "planningContext": _planning_context(),
            "tasks": [minimal_task, full_task],
        }
        root_validator.validate(packet)

    def test_non_ascii_summary_is_valid_when_slug_is_supplied(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
    ) -> None:
        """Verify non-ASCII summary is valid with an ASCII kebab slug."""
        packet = {
            "summary": "公開用の計画 — naïve café",
            "slug": "published-plan",
            "planningContext": _planning_context(planningSkills=[]),
            "tasks": [minimal_task],
        }
        root_validator.validate(packet)


class TestInvalidPackets:
    """Packets rejected by the reformed schema."""

    def test_extra_unknown_task_field_rejected(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Verify unknown properties on TaskPacket are rejected."""
        task = dict(minimal_task, unknownField="nope")
        with pytest.raises(jsonschema.ValidationError):
            task_validator.validate(task)

    def test_flat_array_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Verify rootless task arrays are rejected."""
        with pytest.raises(jsonschema.ValidationError):
            root_validator.validate([minimal_task])

    def test_empty_task_array_rejected(
        self, root_validator: jsonschema.Draft7Validator
    ) -> None:
        """Verify an empty tasks array is rejected."""
        packet = {
            "summary": "No tasks.",
            "slug": "no-tasks",
            "planningContext": _planning_context(),
            "tasks": [],
        }
        with pytest.raises(
            jsonschema.ValidationError, match=r"\[\] should be non-empty"
        ):
            root_validator.validate(packet)

    def test_missing_planning_context_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Verify missing planningContext is rejected."""
        packet = {
            "summary": "Missing planning context.",
            "slug": "missing-planning-context",
            "tasks": [minimal_task],
        }
        with pytest.raises(
            jsonschema.ValidationError, match="'planningContext' is a required"
        ):
            root_validator.validate(packet)

    def test_dependency_without_handoff_rejected(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Verify dependency edges require handoff."""
        task = dict(minimal_task, dependencies=[{"taskId": "prior"}])
        with pytest.raises(
            jsonschema.ValidationError, match="'handoff' is a required"
        ):
            task_validator.validate(task)

    @pytest.mark.parametrize(
        "invalid_slug",
        ["", "Uppercase", "unicode-ß", "repeated--separator", "a" * 81],
    )
    def test_invalid_slugs_rejected(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
        invalid_slug: str,
    ) -> None:
        """Verify malformed packet slugs are rejected."""
        packet = {
            "summary": "Bad slug.",
            "slug": invalid_slug,
            "planningContext": _planning_context(),
            "tasks": [minimal_task],
        }
        with pytest.raises(jsonschema.ValidationError):
            root_validator.validate(packet)


class TestSchemaStructuralInvariants:
    """Structural invariants of schemas/task-packet.schema.json."""

    def test_root_required_fields_and_closed_object(
        self, schema_dict: dict
    ) -> None:
        """Verify root required fields and closed object constraints."""
        assert schema_dict["required"] == [
            "summary",
            "slug",
            "planningContext",
            "tasks",
        ]
        assert schema_dict.get("additionalProperties") is False
        assert schema_dict.get("title") == "TaskPacketDocument"
        assert "draft-07" in schema_dict["$schema"]

    def test_task_packet_required_fields_and_limits(
        self, schema_dict: dict
    ) -> None:
        """Verify TaskPacket required fields, step cap, and skill bounds."""
        task_def = schema_dict["definitions"]["TaskPacket"]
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
        assert set(task_def["required"]) == expected
        assert set(task_def["properties"]) == expected
        assert task_def.get("additionalProperties") is False
        assert task_def["properties"]["executionInstructions"]["maxItems"] == 10
        assert task_def["properties"]["skills"]["maxItems"] == 3
        assert "maxItems" not in schema_dict["properties"]["tasks"]
