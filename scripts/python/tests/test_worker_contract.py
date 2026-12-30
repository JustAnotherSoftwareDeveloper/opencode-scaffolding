"""Regression tests for the orchestrator, decomposer, and worker contracts."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from tests.helpers import load_worker_result_schema

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[3]


def normalized(relative: str) -> str:
    """Read repository prose with case and whitespace normalized."""
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split()).casefold()


def test_worker_is_execution_focused_without_breakdown_internals() -> None:
    """Verify worker.md stays focused on execution and omits breakdown logic."""
    worker = normalized("agents/worker.md")
    assert "breakdown-tasks" not in worker
    assert "schemas/worker-result.schema.json" in worker
    assert "files to read" in worker
    assert "files to write" in worker
    assert "contracts" in worker
    assert "passive `documentation` or `planning` skills" in worker
    assert "skillsloaded.planning" in worker
    assert "single assigned `operation` owner" in worker


def test_decomposer_owns_breakdown_and_planning_skills() -> None:
    """Verify decomposer.md handles breakdown-tasks and planning skills."""
    decomposer = normalized("agents/decomposer.md")
    schema = load_worker_result_schema()
    assert "breakdown-tasks" in decomposer
    assert "skillsloaded.planning" in decomposer
    props = cast("dict[str, object]", schema["properties"])
    skills_loaded = cast("dict[str, object]", props["skillsLoaded"])
    nested_props = cast("dict[str, object]", skills_loaded["properties"])
    assert "planning" in nested_props


def test_task_delegation_uses_schema_envelope_and_async_continuation() -> None:
    """Verify task-delegation enforces JSON envelope and V2 subagent retries."""
    content = normalized("skills/task-delegation/SKILL.md")
    assert "schemas/worker-result.schema.json" in content
    assert "## deliverable" in content
    assert "minimum starting context" in content
    assert "strong suggestions" in content
    assert "subagent" in content
    assert "sessionid" in content
    assert "<subagent>" in content
    assert "task_id" not in content
    assert "malformed response is not a deliverable" in content


def test_orchestrator_preserves_packets_and_async_continuation() -> None:
    """Verify orchestrator keeps packets immutable and uses V2 subagents."""
    orchestrator = normalized("agents/orchestrator.md")
    assert "schemas/task-packet.schema.json" in orchestrator
    assert "schemas/worker-result.schema.json" in orchestrator
    assert "planningcontext.assumptions" in orchestrator
    assert "subagent" in orchestrator
    assert "sessionid" in orchestrator
    assert "<subagent>" in orchestrator
    assert "task_id" not in orchestrator
    assert "immutable throughout execution" in orchestrator
