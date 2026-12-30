"""Unit tests for lib.task_packets DAG validation (raw and typed)."""

from __future__ import annotations

import pytest

from lib.task_packets import (
    TaskCriterion,
    TaskDependency,
    TaskItem,
    TaskStep,
    validate_task_graph,
    validate_typed_task_graph,
)

pytestmark = pytest.mark.unit


def _make_task(
    task_id: str = "T1",
    *,
    files_to_write: list[str] | None = None,
    dependencies: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "taskId": task_id,
        "purpose": "Deliver one verified slice",
        "context": "Observed repository facts.",
        "contracts": ["CLI exits 0 on success"],
        "filesToRead": ["README.md"],
        "filesToWrite": (
            [f"src/{task_id.lower()}.py"] if files_to_write is None else files_to_write
        ),
        "skills": ["generic-executor"],
        "executionInstructions": [{"step": 1, "action": "Implement the module"}],
        "verification": ["pytest -m unit"],
        "expectedOutput": "Concise verified summary.",
        "dependencies": [] if dependencies is None else dependencies,
    }


def _make_typed_task(
    task_id: str,
    *,
    files_to_write: tuple[str, ...] = (),
    dependencies: tuple[TaskDependency, ...] = (),
) -> TaskItem:
    return TaskItem(
        task_id=task_id,
        purpose="Deliver one verified slice",
        context="Observed repository facts.",
        contracts=("CLI exits 0 on success",),
        files_to_read=("README.md",),
        files_to_write=files_to_write or (f"src/{task_id.lower()}.py",),
        skills=("generic-executor",),
        execution_instructions=(TaskStep(step=1, action="Implement"),),
        verification=("pytest -m unit",),
        expected_output="Summary.",
        dependencies=dependencies,
    )


class TestTaskGraph:
    def test_transitive_write_serialization_is_order_independent(self) -> None:
        task_a = _make_task("A", files_to_write=["shared.py"], dependencies=[])
        task_b = _make_task(
            "B",
            files_to_write=["other.py"],
            dependencies=[{"taskId": "A", "handoff": "A -> B"}],
        )
        task_c = _make_task(
            "C",
            files_to_write=["shared.py"],
            dependencies=[{"taskId": "B", "handoff": "B -> C"}],
        )

        assert validate_task_graph([task_a, task_b, task_c]) == ()
        assert validate_task_graph([task_c, task_b, task_a]) == ()
        assert validate_task_graph([task_b, task_c, task_a]) == ()

    def test_typed_task_graph_and_raw_item_acceptance(self) -> None:
        a = _make_typed_task("A", files_to_write=("shared.py",))
        b = _make_typed_task(
            "B",
            files_to_write=("other.py",),
            dependencies=(TaskDependency(task_id="A", handoff="A -> B"),),
        )
        c = _make_typed_task(
            "C",
            files_to_write=("shared.py",),
            dependencies=(TaskDependency(task_id="B", handoff="B -> C"),),
        )
        assert validate_typed_task_graph((a, b, c)) == ()
        assert validate_task_graph((a, b, c)) == ()

        conflict_b = _make_typed_task("B", files_to_write=("shared.py",))
        diags = validate_typed_task_graph((a, conflict_b))
        assert len(diags) == 1
        assert diags[0].criterion is TaskCriterion.WRITE_TARGET_CONFLICT

    def test_parallel_write_conflict_flagged_regardless_of_order(self) -> None:
        task_a = _make_task("A", files_to_write=["shared.py"], dependencies=[])
        task_b = _make_task("B", files_to_write=["shared.py"], dependencies=[])

        forward = validate_task_graph([task_a, task_b])
        reverse = validate_task_graph([task_b, task_a])
        assert len(forward) == 1
        assert forward[0].criterion is TaskCriterion.WRITE_TARGET_CONFLICT
        assert len(reverse) == 1
        assert reverse[0].criterion is TaskCriterion.WRITE_TARGET_CONFLICT

    def test_cycles_reported_once_and_diamond_dag_passes(self) -> None:
        d_task = _make_task("D", files_to_write=["d.py"], dependencies=[])
        b_task = _make_task(
            "B",
            files_to_write=["b.py"],
            dependencies=[{"taskId": "D", "handoff": "D"}],
        )
        c_task = _make_task(
            "C",
            files_to_write=["c.py"],
            dependencies=[{"taskId": "D", "handoff": "D"}],
        )
        a_task = _make_task(
            "A",
            files_to_write=["a.py"],
            dependencies=[
                {"taskId": "B", "handoff": "B"},
                {"taskId": "C", "handoff": "C"},
            ],
        )
        isolated = _make_task("Z", files_to_write=["z.py"], dependencies=[])
        assert validate_task_graph([a_task, b_task, c_task, d_task, isolated]) == ()

        cyc_a = _make_task(
            "A",
            files_to_write=["a.py"],
            dependencies=[{"taskId": "B", "handoff": "B"}],
        )
        cyc_b = _make_task(
            "B",
            files_to_write=["b.py"],
            dependencies=[
                {"taskId": "A", "handoff": "A1"},
                {"taskId": "A", "handoff": "A2"},
            ],
        )
        cycle_diags = validate_task_graph([cyc_a, cyc_b])
        assert len(cycle_diags) == 1
        assert cycle_diags[0].criterion is TaskCriterion.DEPENDENCY_CYCLE
        assert "'A'" in cycle_diags[0].message

    def test_identities_references_self_cycles_and_unhashable_inputs(self) -> None:
        tasks: list[object] = [
            "not-a-task",
            {"taskId": ""},
            {"taskId": {"unhashable": True}},
            {
                "taskId": "T1",
                "dependencies": "not-a-list",
                "filesToWrite": "not-a-list",
            },
            {
                "taskId": "T1",
                "dependencies": [
                    "not-a-mapping",
                    {"taskId": "MISSING", "handoff": "x"},
                    {"taskId": {"bad": 1}, "handoff": "x"},
                    {"taskId": "T1", "handoff": "self"},
                ],
                "filesToWrite": [
                    "",
                    {"bad": "write"},
                    ["bad"],
                    None,
                    "dup.py",
                    "dup.py",
                ],
            },
            {
                "taskId": "T1",
                "dependencies": [],
                "filesToWrite": ["dup.py"],
            },
        ]

        diags = validate_task_graph(tasks)
        criteria = [diag.criterion for diag in diags]
        assert TaskCriterion.IDENTITY in criteria
        assert criteria.count(TaskCriterion.DEPENDENCY_REFERENCE) == 2
        assert TaskCriterion.DEPENDENCY_CYCLE in criteria
        assert TaskCriterion.WRITE_TARGET_CONFLICT in criteria
