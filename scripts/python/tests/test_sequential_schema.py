"""test_sequential_schema.py — Schema-level structural invariant tests.

Validates the updated task-packet JSON Schema directly (not via CLI).
Tests cover valid packets, invalid packets with unknown fields, and
schema structural invariants.

Tests load the schema file directly via ``lib.schema.load_schema`` and
use ``jsonschema`` for validation — no script CLI invocation.

Run from ``scripts/python/``:

    uv run pytest tests/test_sequential_schema.py -v
"""

from __future__ import annotations

from pathlib import Path

import jsonschema
import pytest

from lib.schema import load_schema

pytestmark = pytest.mark.unit

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "skills"
    / "breakdown-tasks"
    / "schema"
    / "task-packet.schema.json"
)
TASK_INPUT_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "skills"
    / "breakdown-tasks"
    / "schema"
    / "task-input.schema.json"
)

VALID_CONTEXT = (
    "Validate the task packet schema using the declared inputs and "
    "expected output. "
    "Preserve all existing structure, follow each execution instruction "
    "in order, and "
    "report only the requested result after completing relevant checks."
)

assert SCHEMA_PATH.is_file(), f"Schema not found at {SCHEMA_PATH}"


def _boundary_review(*task_ids: str) -> dict:
    return {
        "requestResultInventory": {
            task_id: {
                "result": f"Result for {task_id}",
                "kind": "immediate",
                "disposition": "represented-by-task",
            }
            for task_id in task_ids
        }
        or {
            "empty": {
                "result": "An empty packet cannot publish a task.",
                "kind": "immediate",
                "disposition": "not-applicable",
            }
        },
        "taskReviews": {
            task_id: {
                "immediateResult": f"Result for {task_id}",
                "predecessorOutputs": [],
                "preAssignmentDisposition": "single-result",
                "acceptanceDisposition": "accepted",
            }
            for task_id in task_ids
        }
        or {
            "empty": {
                "immediateResult": "No task is present.",
                "predecessorOutputs": [],
                "preAssignmentDisposition": "single-result",
                "acceptanceDisposition": "accepted",
            }
        },
        "warningDispositions": {},
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def schema_dict() -> dict:
    """Load the task-packet schema once per module."""
    return load_schema(SCHEMA_PATH)


@pytest.fixture(scope="module")
def root_validator(schema_dict: dict) -> jsonschema.Draft7Validator:
    """Draft7Validator for the root BreakdownTasksOutput schema."""
    return jsonschema.Draft7Validator(
        schema_dict,
        format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER,
    )


@pytest.fixture(scope="module")
def input_schema_dict() -> dict:
    """Load the pre-assignment draft schema once per module."""
    return load_schema(TASK_INPUT_SCHEMA_PATH)


@pytest.fixture(scope="module")
def input_root_validator(input_schema_dict: dict) -> jsonschema.Draft7Validator:
    """Draft validator that resolves shared published-schema definitions."""
    resolver = jsonschema.RefResolver(
        base_uri=TASK_INPUT_SCHEMA_PATH.as_uri(), referrer=input_schema_dict
    )
    return jsonschema.Draft7Validator(
        input_schema_dict,
        resolver=resolver,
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
    """A minimal valid task packet with all required fields, no extras."""
    return {
        "taskId": "minimal",
        "purpose": "Validate the sequential schema invariants",
        "context": VALID_CONTEXT,
        "filesToRead": ["src/schema.json"],
        "filesToWrite": ["src/output.py"],
        "skills": ["python"],
        "executionInstructions": [
            {"step": 1, "action": "Load the schema"},
            {"step": 2, "action": "Validate invariants"},
        ],
        "verification": ["Validation report exists and passes review."],
        "expectedOutput": "Validation report",
        "verificationCoverage": {"observable": ["Validation report exists"]},
        "dependencies": [],
        "antiPatternSignals": ["none"],
        "purposeOutputAlignment": {
            "status": "aligned",
            "evidence": "Validating invariants produces the report.",
        },
    }


@pytest.fixture
def full_task() -> dict:
    """A full valid task packet including ``verification`` checks."""
    return {
        "taskId": "full",
        "purpose": "Full task with verification checks",
        "context": VALID_CONTEXT,
        "filesToRead": ["src/main.py", "src/lib.py"],
        "filesToWrite": ["src/output.py", "tests/test_output.py"],
        "skills": ["python", "testing"],
        "executionInstructions": [
            {"step": 1, "action": "Parse input files"},
            {"step": 2, "action": "Generate output"},
            {"step": 3, "action": "Run tests"},
        ],
        "verification": [
            "All tests pass with exit code 0",
            "Output file exists at expected path",
        ],
        "expectedOutput": "Generated source and passing test suite",
        "verificationCoverage": {"observable": ["Tests pass"]},
        "dependencies": [],
        "antiPatternSignals": ["none"],
        "purposeOutputAlignment": {
            "status": "aligned",
            "evidence": "The task produces source and passing tests.",
        },
    }


@pytest.fixture
def minimal_draft_task() -> dict:
    """A valid pre-assignment task with required metadata and no skills."""
    return {
        "taskId": "schema-contract",
        "purpose": "Validate the draft schema invariants",
        "context": (
            "Brief draft context is valid because canonical narrative "
            "limits are not "
            "imposed."
        ),
        "filesToRead": ["src/schema.json"],
        "filesToWrite": ["src/output.py"],
        "executionInstructions": [{"step": 1, "action": "Validate the draft"}],
        "expectedOutput": "Validation report",
        "verificationCoverage": {"observable": ["Draft validates"]},
        "dependencies": [],
        "antiPatternSignals": ["none"],
        "purposeOutputAlignment": {
            "status": "aligned",
            "evidence": "Output is the validation report.",
        },
    }


# ===========================================================================
# TestValidPacketsWithoutDependencies
# ===========================================================================


class TestValidPackets:
    """Valid task packets."""

    def test_minimal_valid_packet(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """A minimal task with all required fields passes schema validation."""
        task_validator.validate(minimal_task)

    def test_full_packet_with_verification(
        self, task_validator: jsonschema.Draft7Validator, full_task: dict
    ) -> None:
        """A full task with ``verification`` is valid."""
        task_validator.validate(full_task)

    def test_multiple_tasks_in_root(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
        full_task: dict,
    ) -> None:
        """Multiple tasks in the root ``tasks`` array pass root schema."""
        packet = {
            "summary": "Break down the sequential schema validation work.",
            "slug": "sequential-schema-validation",
            "tasks": [minimal_task, full_task],
            "boundaryReview": _boundary_review("minimal", "full"),
        }
        root_validator.validate(packet)

    def test_minimal_single_task_in_root(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
    ) -> None:
        """A single task in the root ``tasks`` array is valid (minItems: 1)."""
        packet = {
            "summary": "Single task for the sequential schema.",
            "slug": "single-sequential-task",
            "tasks": [minimal_task],
            "boundaryReview": _boundary_review("minimal"),
        }
        root_validator.validate(packet)

    def test_non_ascii_summary_is_valid_when_slug_is_supplied(
        self,
        root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
    ) -> None:
        """Packet identity is explicit; summary text needs no conversion."""
        packet = {
            "summary": "公開用の計画 — naïve café",
            "slug": "published-plan",
            "tasks": [minimal_task],
            "boundaryReview": _boundary_review("minimal"),
        }
        root_validator.validate(packet)


# ===========================================================================
# TestInvalidPacketsWithDependencies
# ===========================================================================


class TestInvalidPackets:
    """Packets that should be invalid under the updated schema."""

    def test_extra_unknown_field_rejected(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """An extra field not in ``properties`` raises ValidationError."""
        task = dict(minimal_task)
        task["unknownField"] = "should be rejected"
        with pytest.raises(jsonschema.ValidationError):
            task_validator.validate(task)

    def test_extra_field_foo_rejected(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """An arbitrary unknown property (``foo``) is rejected."""
        task = dict(minimal_task)
        task["foo"] = "bar"
        with pytest.raises(jsonschema.ValidationError):
            task_validator.validate(task)

    def test_old_flat_array_format_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """A flat array of tasks (old format) is rejected by root schema."""
        with pytest.raises(jsonschema.ValidationError):
            root_validator.validate([minimal_task])

    def test_empty_task_array_rejected(
        self, root_validator: jsonschema.Draft7Validator
    ) -> None:
        """An empty tasks array violates ``minItems: 1``."""
        packet = {
            "summary": "No tasks.",
            "slug": "no-tasks",
            "tasks": [],
            "boundaryReview": _boundary_review(),
        }
        with pytest.raises(
            jsonschema.ValidationError, match=r"\[\] should be non-empty"
        ):
            root_validator.validate(packet)

    def test_missing_task_dependencies_rejected(
        self, task_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Every published task declares dependency edges, even when empty."""
        task = dict(minimal_task)
        del task["dependencies"]
        with pytest.raises(
            jsonschema.ValidationError, match="'dependencies' is a required"
        ):
            task_validator.validate(task)

    def test_missing_boundary_review_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """The published root requires boundary review evidence."""
        packet = {
            "summary": "Missing review.",
            "slug": "missing-review",
            "tasks": [minimal_task],
        }
        with pytest.raises(
            jsonschema.ValidationError, match="'boundaryReview' is a required"
        ):
            root_validator.validate(packet)

    def test_root_without_summary_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Root packet missing required ``summary`` field is rejected."""
        packet = {
            "slug": "missing-summary",
            "tasks": [minimal_task],
            "boundaryReview": _boundary_review("minimal"),
        }
        with pytest.raises(
            jsonschema.ValidationError, match="'summary' is a required"
        ):
            root_validator.validate(packet)

    def test_root_without_tasks_rejected(
        self, root_validator: jsonschema.Draft7Validator
    ) -> None:
        """Root packet missing required ``tasks`` field is rejected."""
        packet = {
            "summary": "No tasks array.",
            "slug": "missing-tasks",
            "boundaryReview": _boundary_review("minimal"),
        }
        with pytest.raises(
            jsonschema.ValidationError, match="'tasks' is a required"
        ):
            root_validator.validate(packet)

    def test_root_extra_unknown_field_rejected(
        self, root_validator: jsonschema.Draft7Validator, minimal_task: dict
    ) -> None:
        """Unknown root fields violate ``additionalProperties: false``."""
        packet = {
            "summary": "Has extra field.",
            "slug": "extra-root-field",
            "tasks": [minimal_task],
            "boundaryReview": _boundary_review("minimal"),
            "extraRootField": True,
        }
        with pytest.raises(jsonschema.ValidationError, match="extraRootField"):
            root_validator.validate(packet)


# ===========================================================================
# TestSchemaStructuralInvariants
# ===========================================================================


class TestSchemaStructuralInvariants:
    """Structural invariants of the task-packet schema itself."""

    def test_root_required_fields(self, schema_dict: dict) -> None:
        """Root schema requires packet identity, tasks, and boundary review."""
        assert "required" in schema_dict
        assert schema_dict["required"] == [
            "summary",
            "slug",
            "tasks",
            "boundaryReview",
        ]

    def test_root_additional_properties_false(self, schema_dict: dict) -> None:
        """Root schema enforces ``additionalProperties: false``."""
        assert schema_dict.get("additionalProperties") is False

    def test_root_has_tasks_array(self, schema_dict: dict) -> None:
        """Root ``tasks`` property is an array with $ref to TaskPacket."""
        tasks_prop = schema_dict["properties"]["tasks"]
        assert tasks_prop["type"] == "array"
        assert "$ref" in tasks_prop["items"]
        assert tasks_prop["items"]["$ref"] == "#/definitions/TaskPacket"
        assert tasks_prop.get("minItems") == 1

    def test_task_packet_required_fields(self, schema_dict: dict) -> None:
        """TaskPacket has the expected set of required fields."""
        expected_required = {
            "purpose",
            "context",
            "filesToRead",
            "filesToWrite",
            "skills",
            "executionInstructions",
            "verification",
            "expectedOutput",
            "taskId",
            "verificationCoverage",
            "dependencies",
            "antiPatternSignals",
            "purposeOutputAlignment",
        }
        task_def = schema_dict["definitions"]["TaskPacket"]
        actual_required = set(task_def["required"])
        assert actual_required == expected_required

    def test_task_packet_additional_properties_false(
        self, schema_dict: dict
    ) -> None:
        """TaskPacket enforces ``additionalProperties: false``."""
        task_def = schema_dict["definitions"]["TaskPacket"]
        assert task_def.get("additionalProperties") is False

    def test_task_packet_has_required_verification(
        self, schema_dict: dict
    ) -> None:
        """``verification`` is a required field in TaskPacket."""
        task_def = schema_dict["definitions"]["TaskPacket"]
        props = task_def["properties"]
        assert "verification" in props
        assert props["verification"]["type"] == "array"
        assert props["verification"]["minItems"] == 1
        assert props["verification"]["uniqueItems"] is True
        assert "verification" in task_def["required"]

    def test_task_packet_enforces_context_and_instruction_limits(
        self, schema_dict: dict
    ) -> None:
        """TaskPacket retains operational instruction and skill limits."""
        props = schema_dict["definitions"]["TaskPacket"]["properties"]
        assert props["executionInstructions"]["maxItems"] == 5
        assert props["skills"]["maxItems"] == 3

    def test_task_list_has_no_maximum(self, schema_dict: dict) -> None:
        """Task count is uncapped while skills remain capped per task."""
        tasks = schema_dict["properties"]["tasks"]
        assert tasks["minItems"] == 1
        assert "maxItems" not in tasks

        task = {
            "taskId": "result",
            "purpose": "Create one bounded result",
            "context": "Create one independently verifiable result while "
            "preserving the stated contract and restricting all work to "
            "the listed target file. "
            "Run the named verification before returning "
            "the completed deliverable.",
            "filesToRead": [],
            "filesToWrite": ["out/result.txt"],
            "skills": ["generic-analysis"],
            "executionInstructions": [
                {"step": 1, "action": "Create the result"}
            ],
            "verification": ["Result file exists at the expected path."],
            "expectedOutput": "One result file",
            "verificationCoverage": {"observable": ["Result file exists"]},
            "dependencies": [],
            "antiPatternSignals": ["none"],
            "purposeOutputAlignment": {
                "status": "aligned",
                "evidence": "Creating the file produces the result.",
            },
        }
        packet = {
            "summary": "Verify an uncapped task packet.",
            "slug": "uncapped-task-packet",
            "tasks": [
                dict(task, taskId=f"result-{index}") for index in range(6)
            ],
            "boundaryReview": _boundary_review(
                *(f"result-{index}" for index in range(6))
            ),
        }
        jsonschema.validate(packet, schema_dict)

    def test_task_list_requires_at_least_one_task(
        self, schema_dict: dict
    ) -> None:
        """The packet schema rejects an empty task list."""
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(
                {
                    "summary": "An empty packet is invalid.",
                    "slug": "empty-packet",
                    "tasks": [],
                    "boundaryReview": _boundary_review(),
                },
                schema_dict,
            )

    def test_candidate_schema_matches_packet_metadata_without_skills(
        self,
    ) -> None:
        """The pre-assignment schema accepts all authored boundary metadata."""
        packet_schema = load_schema(SCHEMA_PATH)
        input_schema = load_schema(TASK_INPUT_SCHEMA_PATH)
        packet_properties = set(
            packet_schema["definitions"]["TaskPacket"]["properties"]
        )
        draft = input_schema["definitions"]["TaskDraft"]
        assert set(draft["properties"]) == packet_properties - {"skills"}
        assert set(draft["required"]) == {
            "taskId",
            "purpose",
            "context",
            "filesToRead",
            "filesToWrite",
            "executionInstructions",
            "expectedOutput",
            "verificationCoverage",
            "dependencies",
            "antiPatternSignals",
            "purposeOutputAlignment",
        }

    def test_roots_require_and_validate_the_same_slug(
        self,
        root_validator: jsonschema.Draft7Validator,
        input_root_validator: jsonschema.Draft7Validator,
        minimal_task: dict,
        minimal_draft_task: dict,
    ) -> None:
        """Both roots accept valid slugs and reject malformed or absent ones."""
        published = {
            "summary": "Published root with a supplied identity.",
            "slug": "published-root",
            "tasks": [minimal_task],
            "boundaryReview": _boundary_review("minimal"),
        }
        draft = {
            "summary": "Draft root with a supplied identity.",
            "slug": "draft-root",
            "tasks": [minimal_draft_task],
            "boundaryReview": _boundary_review("schema-contract"),
        }
        root_validator.validate(published)
        input_root_validator.validate(draft)

        invalid_slugs = (
            "",
            "Uppercase",
            "unicode-ß",
            "repeated--separator",
            "a" * 81,
        )
        for invalid_slug in invalid_slugs:
            with pytest.raises(jsonschema.ValidationError):
                root_validator.validate(dict(published, slug=invalid_slug))
            with pytest.raises(jsonschema.ValidationError):
                input_root_validator.validate(dict(draft, slug=invalid_slug))

        validators_and_packets = (
            (root_validator, published),
            (input_root_validator, draft),
        )
        for validator, packet in validators_and_packets:
            with pytest.raises(jsonschema.ValidationError):
                validator.validate(
                    {
                        key: value
                        for key, value in packet.items()
                        if key != "slug"
                    }
                )
            with pytest.raises(jsonschema.ValidationError):
                validator.validate(dict(packet, extraRootField=True))

    def test_draft_omits_skills_but_references_shared_constraints(
        self,
        input_root_validator: jsonschema.Draft7Validator,
        minimal_draft_task: dict,
    ) -> None:
        """Draft allows unconstrained narrative fields and rejects skills."""
        draft = {
            "summary": "A" * 2001,
            "slug": "draft-shared-constraints",
            "tasks": [
                dict(
                    minimal_draft_task,
                    purpose="P" * 201,
                    context="",
                    expectedOutput="E" * 2001,
                )
            ],
            "boundaryReview": _boundary_review("schema-contract"),
        }
        input_root_validator.validate(draft)
        with pytest.raises(jsonschema.ValidationError):
            input_root_validator.validate(
                dict(draft, tasks=[dict(minimal_draft_task, skills=["python"])])
            )

    def test_draft_shared_fields_resolve_to_published_definitions(self) -> None:
        """The draft has no copied slug grammar or changed narrative rules."""
        packet_schema = load_schema(SCHEMA_PATH)
        input_schema = load_schema(TASK_INPUT_SCHEMA_PATH)
        resolver = jsonschema.RefResolver(
            base_uri=TASK_INPUT_SCHEMA_PATH.as_uri(), referrer=input_schema
        )
        shared_fields = {
            "summary": "PacketSummary",
            "slug": "PacketSlug",
            "purpose": "TaskPurpose",
            "context": "TaskContext",
            "expectedOutput": "TaskExpectedOutput",
        }
        draft_properties = input_schema["definitions"]["TaskDraft"][
            "properties"
        ]
        for field, definition in shared_fields.items():
            draft_property = input_schema["properties"].get(
                field, draft_properties.get(field)
            )
            assert draft_property == {
                "$ref": f"task-packet.schema.json#/definitions/{definition}"
            }
            _, resolved = resolver.resolve(draft_property["$ref"])
            assert resolved == packet_schema["definitions"][definition]

        assert "pattern" not in input_schema["properties"]["slug"]
        for field in ("summary", "purpose", "context", "expectedOutput"):
            draft_property = input_schema["properties"].get(
                field, draft_properties.get(field)
            )
            assert not {"minLength", "maxLength"} & set(draft_property)

    def test_dependencies_are_required_task_references(
        self, schema_dict: dict
    ) -> None:
        """Required ``dependencies`` contains task-reference edges."""
        props = schema_dict["definitions"]["TaskPacket"]["properties"]
        dependencies = props["dependencies"]
        assert (
            "dependencies"
            in schema_dict["definitions"]["TaskPacket"]["required"]
        )
        assert dependencies["type"] == "array"
        assert dependencies["uniqueItems"] is True
        assert dependencies["items"]["required"] == ["taskId"]
        assert dependencies["items"]["additionalProperties"] is False

    def test_task_packet_has_summary_at_root_only(
        self, schema_dict: dict
    ) -> None:
        """``summary`` exists only at root, not in TaskPacket."""
        props = schema_dict["definitions"]["TaskPacket"]["properties"]
        assert "summary" not in props

    def test_task_packet_property_count(self, schema_dict: dict) -> None:
        """TaskPacket has exactly the expected number of properties."""
        props = schema_dict["definitions"]["TaskPacket"]["properties"]
        expected_properties = {
            "taskId",
            "purpose",
            "context",
            "filesToRead",
            "filesToWrite",
            "skills",
            "executionInstructions",
            "verification",
            "expectedOutput",
            "verificationCoverage",
            "couplingRationale",
            "dependencies",
            "antiPatternSignals",
            "purposeOutputAlignment",
        }
        assert set(props.keys()) == expected_properties

    def test_schema_title(self, schema_dict: dict) -> None:
        """Schema title is 'BreakdownTasksOutput'."""
        assert schema_dict.get("title") == "BreakdownTasksOutput"

    def test_schema_draft_version(self, schema_dict: dict) -> None:
        """Schema uses draft-07."""
        assert "$schema" in schema_dict
        assert "draft-07" in schema_dict["$schema"]

    def test_coupling_rationale_remains_optional(
        self, schema_dict: dict
    ) -> None:
        """``couplingRationale`` stays optional in TaskPacket."""
        task_def = schema_dict["definitions"]["TaskPacket"]
        assert "couplingRationale" in task_def["properties"]
        assert "couplingRationale" not in task_def["required"]
