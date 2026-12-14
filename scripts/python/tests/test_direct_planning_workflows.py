"""Contract checks for decomposition, planning, dispatch, and display skills."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[3]
BREAKDOWN = ROOT / "skills/breakdown-tasks/SKILL.md"
PLAN = ROOT / "skills/plan-writer/SKILL.md"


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


def test_breakdown_and_plan_writer_collect_planning_then_op_and_doc() -> None:
    """Verify both producers collect planning, then op and documentation."""
    for path in (BREAKDOWN, PLAN):
        text = path.read_text(encoding="utf-8")
        assert _collector_calls(text) == [
            ("planning",),
            ("operation",),
            ("documentation",),
        ]
        assert "init-task-packet" in text
        assert "validate-task-structure" in text
        assert "schemas/task-packet.schema.json" in text


def test_breakdown_uses_planning_context_and_cohesive_slicing() -> None:
    """Verify breakdown-tasks uses planning skills and cohesive slicing."""
    text = BREAKDOWN.read_text(encoding="utf-8")
    assignment = (
        ROOT / "skills/breakdown-tasks/reference/skill-assignment.md"
    ).read_text(encoding="utf-8")
    slicing = (
        ROOT / "skills/breakdown-tasks/reference/slicing-and-granularity.md"
    ).read_text(encoding="utf-8")

    assert "(reference/slicing-and-granularity.md)" in text
    assert "(reference/skill-assignment.md)" in text
    assert "planningContext" in text
    assert "generic-executor" in text
    assert "Never score, rank" in assignment
    assert "Tasks own their local verification" in slicing


def test_plan_preserves_sources_and_fail_closed_publication() -> None:
    """Verify plan-writer preserves sources and fails closed on publication."""
    text = PLAN.read_text(encoding="utf-8").lower()
    assert "never modify source documents" in text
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
