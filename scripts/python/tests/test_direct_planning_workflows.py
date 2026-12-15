"""Contract checks for decomposition, planning, dispatch, and display skills."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[3]
BREAKDOWN = ROOT / "skills/breakdown-tasks/SKILL.md"
PLAN = ROOT / "skills/plan-writer/SKILL.md"
TASK_CONTRACT = ROOT / "skills/task-contract"


def _collector_calls(workflow: str) -> list[tuple[str, ...]]:
    """Return class filters from bash/sh code blocks in order."""
    calls: list[tuple[str, ...]] = []
    for block in re.finditer(
        r"```(?:bash|sh)\s*\n(.*?)```", workflow, re.DOTALL
    ):
        command_block = re.sub(r"\\\s*\n\s*", " ", block.group(1))
        for invocation in re.finditer(
            r"\bcollect-skills\b([^\n]*)", command_block
        ):
            classes = tuple(
                re.findall(
                    r"--class(?:=|\s+)([a-z][\w-]*)", invocation.group(1)
                )
            )
            calls.append(classes)
    return calls


def test_breakdown_and_plan_writer_collect_all_three_classes_once() -> None:
    """Verify both producers collect planning, documentation, and operation."""
    for path in (BREAKDOWN, PLAN):
        text = path.read_text(encoding="utf-8")
        assert _collector_calls(text) == [
            ("planning",),
            ("documentation",),
            ("operation",),
        ]
        assert "task-contract -> reference/slicing-and-granularity.md" in text
        assert "task-contract -> reference/skill-assignment.md" in text
        assert "init-task-packet" in text
        assert "validate-task-structure" in text
        assert "schemas/task-packet.schema.json" in text


def test_shared_task_contract_owns_slicing_and_skill_assignment() -> None:
    """Verify task-contract owns cohesive slicing and assignment semantics."""
    slicing = (
        TASK_CONTRACT / "reference/slicing-and-granularity.md"
    ).read_text(encoding="utf-8")
    assignment = (TASK_CONTRACT / "reference/skill-assignment.md").read_text(
        encoding="utf-8"
    )
    contracts = (
        TASK_CONTRACT / "reference/contracts-and-handoffs.md"
    ).read_text(encoding="utf-8")
    breakdown = BREAKDOWN.read_text(encoding="utf-8")

    assert "Tasks own their local verification" in slicing
    assert "generic-executor" in assignment
    assert "never score, rank" in assignment.lower()
    assert "planningContext" in contracts
    assert "planningContext" in breakdown
    assert ".plans/" in breakdown
    assert not (ROOT / "skills/breakdown-tasks/reference").exists()


def test_plan_preserves_sources_and_fail_closed_publication() -> None:
    """Verify plan-writer preserves sources and fails closed on publication."""
    text = PLAN.read_text(encoding="utf-8").lower()
    assert "never modify original or copied source documents" in text
    assert "fail closed" in text
    assert "tasks.md" in text
    assert "validate-task-structure" in text


def test_dispatch_and_display_align_with_decomposer_and_reformed_schema() -> (
    None
):
    """Verify dispatch targets decomposer and display renders the table."""
    dispatch = (ROOT / "skills/dispatch-decompose/SKILL.md").read_text(
        encoding="utf-8"
    )
    display = (ROOT / "skills/display-tasks/SKILL.md").read_text(
        encoding="utf-8"
    )

    assert "decomposer" in dispatch
    assert "## REQUEST" in dispatch
    assert "init-task-packet" in dispatch
    assert "schemas/worker-result.schema.json" in dispatch
    assert "planningContext" in display
    assert "contracts" in display
    assert (
        "```markdown\n"
        "| Task | Purpose | Depends on | Starting files "
        "| Suggested outputs | Skills |\n"
        "| ---- | ------- | ---------- | -------------- "
        "| ----------------- | ------ |\n"
        "```"
    ) in display
