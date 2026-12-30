"""Canonical task-graph validation: identities, cycles, and write serialization."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from .dag_cycles import are_serialized, detect_cycles, transitive_dependencies
from .models import DiagnosticLevel, TaskCriterion, TaskDiagnostic, TaskItem

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True, slots=True, kw_only=True)
class _GraphTask:
    """Normalized internal node representation for DAG validation."""

    index: int
    task_id: str
    dependencies: tuple[tuple[int, object], ...]
    files_to_write: tuple[str, ...]


def _extract_raw_deps(raw_deps: object) -> tuple[tuple[int, object], ...]:
    if not isinstance(raw_deps, list):
        return ()
    deps: list[tuple[int, object]] = []
    for edge_index, raw_edge in enumerate(cast("list[object]", raw_deps)):
        if isinstance(raw_edge, Mapping):
            edge = cast("Mapping[str, object]", raw_edge)
            deps.append((edge_index, edge.get("taskId")))
    return tuple(deps)


def _extract_raw_writes(raw_writes: object) -> tuple[str, ...]:
    if not isinstance(raw_writes, list):
        return ()
    return tuple(
        item
        for item in cast("list[object]", raw_writes)
        if isinstance(item, str) and item
    )


def _coerce_graph_task(index: int, raw_task: object) -> _GraphTask | None:
    if isinstance(raw_task, TaskItem):
        return _GraphTask(
            index=index,
            task_id=raw_task.task_id,
            dependencies=tuple(
                (edge_idx, dep.task_id)
                for edge_idx, dep in enumerate(raw_task.dependencies)
            ),
            files_to_write=tuple(w for w in raw_task.files_to_write if w),
        )
    if not isinstance(raw_task, Mapping):
        return None
    task = cast("Mapping[str, object]", raw_task)
    raw_id = task.get("taskId")
    if not isinstance(raw_id, str) or not raw_id:
        return None
    return _GraphTask(
        index=index,
        task_id=raw_id,
        dependencies=_extract_raw_deps(task.get("dependencies")),
        files_to_write=_extract_raw_writes(task.get("filesToWrite")),
    )


def _duplicate_identity_diagnostics(counts: Counter[str]) -> list[TaskDiagnostic]:
    return [
        TaskDiagnostic(
            level=DiagnosticLevel.ERROR,
            criterion=TaskCriterion.IDENTITY,
            path="tasks",
            message=(
                f"taskId {identity!r} is duplicated; assign unique task identities."
            ),
        )
        for identity in sorted(tid for tid, count in counts.items() if count > 1)
    ]


def _build_dependency_graph(
    tasks: Sequence[_GraphTask],
    unique_order: Sequence[str],
    known: set[str],
) -> tuple[dict[str, list[str]], list[TaskDiagnostic]]:
    sorted_known = sorted(known)
    graph: dict[str, list[str]] = {identity: [] for identity in unique_order}
    diagnostics: list[TaskDiagnostic] = []

    for task in tasks:
        for edge_index, target in task.dependencies:
            edge_path = f"tasks[{task.index}].dependencies[{edge_index}]"
            if not isinstance(target, str) or target not in known:
                diagnostics.append(
                    TaskDiagnostic(
                        level=DiagnosticLevel.ERROR,
                        criterion=TaskCriterion.DEPENDENCY_REFERENCE,
                        path=edge_path,
                        message=(
                            f"unknown taskId {target!r}; use one of {sorted_known!r}."
                        ),
                    )
                )
            elif target == task.task_id:
                diagnostics.append(
                    TaskDiagnostic(
                        level=DiagnosticLevel.ERROR,
                        criterion=TaskCriterion.DEPENDENCY_CYCLE,
                        path=edge_path,
                        message=(
                            "self-reference creates a cycle; reference a prior "
                            "or independent task."
                        ),
                    )
                )
            else:
                graph[task.task_id].append(target)
    return graph, diagnostics


def _collect_writers(tasks: Sequence[_GraphTask]) -> dict[str, list[tuple[int, str]]]:
    writers_by_target: dict[str, list[tuple[int, str]]] = {}
    for task in tasks:
        seen_for_task: set[str] = set()
        for target in task.files_to_write:
            if target in seen_for_task:
                continue
            seen_for_task.add(target)
            writers_by_target.setdefault(target, []).append((task.index, task.task_id))
    return writers_by_target


def _write_conflict_diagnostics(
    writers_by_target: Mapping[str, Sequence[tuple[int, str]]],
    reachable: Mapping[str, frozenset[str]],
) -> list[TaskDiagnostic]:
    diagnostics: list[TaskDiagnostic] = []
    for target, writers in writers_by_target.items():
        for pos, (curr_idx, curr_id) in enumerate(writers):
            for prev_idx, prev_id in writers[:pos]:
                if not are_serialized(prev_id, curr_id, reachable):
                    diagnostics.append(
                        TaskDiagnostic(
                            level=DiagnosticLevel.ERROR,
                            criterion=TaskCriterion.WRITE_TARGET_CONFLICT,
                            path=f"tasks[{curr_idx}].filesToWrite",
                            message=(
                                f"write target {target!r} is also owned by "
                                f"tasks[{prev_idx}]; split the target or add "
                                "a dependency edge to serialize the writes."
                            ),
                        )
                    )
    return diagnostics


def _validate_graph_tasks(tasks: Sequence[_GraphTask]) -> tuple[TaskDiagnostic, ...]:
    counts = Counter(task.task_id for task in tasks)
    unique_order = list(counts)
    known = set(counts)
    diagnostics = _duplicate_identity_diagnostics(counts)
    graph, edge_diagnostics = _build_dependency_graph(tasks, unique_order, known)
    diagnostics.extend(edge_diagnostics)
    diagnostics.extend(detect_cycles(unique_order, graph))
    reachable = transitive_dependencies(graph)
    writers_by_target = _collect_writers(tasks)
    diagnostics.extend(_write_conflict_diagnostics(writers_by_target, reachable))
    return tuple(diagnostics)


def validate_typed_task_graph(tasks: Sequence[TaskItem]) -> tuple[TaskDiagnostic, ...]:
    """Validate identities, dependency references, cycles, and writes for TaskItems.

    Args:
        tasks: Ordered sequence of typed TaskItem domain objects.

    Returns:
        Deterministic tuple of structured TaskDiagnostic violations.
    """
    nodes = [
        _GraphTask(
            index=index,
            task_id=task.task_id,
            dependencies=tuple(
                (edge_idx, dep.task_id)
                for edge_idx, dep in enumerate(task.dependencies)
            ),
            files_to_write=tuple(w for w in task.files_to_write if w),
        )
        for index, task in enumerate(tasks)
    ]
    return _validate_graph_tasks(nodes)


def validate_task_graph(tasks: Sequence[object]) -> tuple[TaskDiagnostic, ...]:
    """Validate cross-task identities, dependency references, cycles, and writes.

    Checks duplicate taskId values in linear time, reports unknown or
    self-referencing dependencies, detects each dependency cycle once via
    3-color DFS, and enforces order-independent transitive serialization for
    shared filesToWrite targets. Non-mapping or non-string entries are safely
    ignored rather than raising TypeError.

    Args:
        tasks: Ordered sequence of TaskItem objects or candidate task mappings.

    Returns:
        Deterministic tuple of structured TaskDiagnostic violations.
    """
    nodes = [
        node
        for index, raw_task in enumerate(tasks)
        if (node := _coerce_graph_task(index, raw_task)) is not None
    ]
    return _validate_graph_tasks(nodes)
