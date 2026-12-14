"""Regression checks for executable skill-assignment class composition."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
BREAKDOWN = ROOT / "skills" / "breakdown-tasks"
ASSIGNMENT = BREAKDOWN / "reference" / "skill-assignment.md"
WORKFLOW = BREAKDOWN / "SKILL.md"
SCHEMA = ROOT / "schemas" / "task-packet.schema.json"
PLAN_WRITER = ROOT / "skills" / "plan-writer" / "SKILL.md"
WORKER = ROOT / "agents" / "worker.md"
TASK_DELEGATION = ROOT / "skills" / "task-delegation" / "SKILL.md"


def normalized(path: Path) -> str:
    """Normalize policy prose across case and layout changes."""
    return " ".join(path.read_text(encoding="utf-8").split()).casefold()


def test_breakdown_assignment_requires_one_operation_plus_optional_docs() -> (
    None
):
    """Verify breakdown assignments require one op and 0-2 docs."""
    assignment = normalized(ASSIGNMENT)
    workflow = normalized(WORKFLOW)

    assert "exactly one `class: operation` owner" in assignment
    assert "zero to two `class: documentation` skills" in assignment
    assert "never assign two operation skills" in assignment
    assert "generic-executor" in assignment
    assert "never score, rank" in assignment

    assert "exactly one `class: operation` owner" in workflow
    assert (
        "zero to two materially relevant `class: documentation` skills"
        in workflow
    )
    assert (
        "never put a `class: planning` skill inside any task's `skills` array"
        in workflow
    )


def test_plan_writer_uses_same_assignment_composition() -> None:
    """Verify plan-writer uses the same operation and documentation limits."""
    text = normalized(PLAN_WRITER)

    assert "select exactly one `class: operation` execution owner" in text
    assert "zero documentation assignments is valid" in text
    assert "assign no more than two" in text
    assert "do not publish multiple operation owners" in text


def test_worker_cannot_silently_acquire_second_operation_owner() -> None:
    """Verify workers cannot silently acquire a second operation owner."""
    worker = normalized(WORKER)
    delegation = normalized(TASK_DELEGATION)

    assert "never add or swap another `operation` skill inline" in worker
    assert "never load `planning` skills" in worker
    assert "single assigned `operation` owner" in worker

    assert "exactly one `class: operation` owner" in delegation
    assert "zero to two passive `class: documentation` skills" in delegation
    assert "second `operation` owner" in delegation


def test_schema_keeps_compatible_flat_one_to_three_skill_representation() -> (
    None
):
    """Verify the schema retains its 1..3 unique string skills array."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    skills = schema["definitions"]["TaskPacket"]["properties"]["skills"]

    assert skills["type"] == "array"
    assert skills["items"] == {"type": "string", "minLength": 1}
    assert skills["uniqueItems"] is True
    assert skills["minItems"] == 1
    assert skills["maxItems"] == 3
