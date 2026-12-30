"""Regression checks for executable skill-assignment class composition."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from tests.helpers import REPO_ROOT

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.contract

ROOT = REPO_ROOT
ASSIGNMENT = ROOT / "skills" / "task-contract" / "reference" / "skill-assignment.md"
WORKFLOW = ROOT / "skills" / "breakdown-tasks" / "SKILL.md"
SCHEMA = ROOT / "schemas" / "task-packet.schema.json"
PLAN_WRITER = ROOT / "skills" / "plan-writer" / "SKILL.md"
WORKER = ROOT / "agents" / "worker.md"
TASK_DELEGATION = ROOT / "skills" / "task-delegation" / "SKILL.md"


def normalized(path: Path) -> str:
    """Normalize policy prose across case and layout changes."""
    return " ".join(path.read_text(encoding="utf-8").split()).casefold()


def test_shared_assignment_requires_one_operation_plus_optional_docs() -> None:
    """Verify task-contract and breakdown enforce one op and 0-3 docs."""
    assignment = normalized(ASSIGNMENT)
    workflow = normalized(WORKFLOW)

    assert "exactly one `class: operation` owner" in assignment
    assert "zero to three `class: documentation` skills" in assignment
    assert "never assign two operation skills" in assignment
    assert "generic-executor" in assignment
    assert "never score, rank" in assignment
    assert "never place a `class: planning`" in assignment

    assert "task-contract -> reference/skill-assignment.md" in workflow
    assert "exactly one `class: operation` owner" in workflow
    assert "zero to three materially relevant `class: documentation` skills" in workflow
    assert "never in any task's `skills` array" in workflow


def test_plan_writer_uses_same_assignment_composition() -> None:
    """Verify plan-writer delegates to task-contract with identical limits."""
    text = normalized(PLAN_WRITER)

    assert "task-contract -> reference/skill-assignment.md" in text
    assert "exactly one `class: operation` owner" in text
    assert "zero to three `class: documentation` skills" in text


def test_worker_cannot_silently_acquire_second_operation_owner() -> None:
    """Verify workers cannot silently acquire a second operation owner."""
    worker = normalized(WORKER)
    delegation = normalized(TASK_DELEGATION)

    assert "never add or swap another `operation` skill inline" in worker
    assert "passive `documentation` or `planning` skills" in worker
    assert "single assigned `operation` owner" in worker

    assert "exactly one `class: operation` owner" in delegation
    assert "zero to three passive `class: documentation` skills" in delegation
    assert "second `operation` owner" in delegation


def test_schema_keeps_compatible_flat_one_to_four_skill_representation() -> None:
    """Verify the schema retains its 1..4 unique string skills array."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    skills = schema["definitions"]["TaskPacket"]["properties"]["skills"]

    assert skills["type"] == "array"
    assert skills["items"] == {"type": "string", "minLength": 1}
    assert skills["uniqueItems"] is True
    assert skills["minItems"] == 1
    assert skills["maxItems"] == 4
