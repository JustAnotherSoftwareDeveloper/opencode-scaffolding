"""Canonical task-graph validation: identities, cycles, and write serialization."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from enum import IntEnum
from typing import TYPE_CHECKING, cast

from .models import DiagnosticLevel, TaskCriterion, TaskDiagnostic

if TYPE_CHECKING:
    from collections.abc import Sequence


class _VisitColor(IntEnum):
    WHITE = 0
    GRAY = 1
    BLACK = 2


def _extract_valid_tasks(
    tasks: Sequence[object],
) -> list[tuple[int, str, Mapping[str, object]]]:
    extracted: list[tuple[int, str, Mapping[str, object]]] = []
    for index, raw_task in enumerate(tasks):
        if not isinstance(raw_task, Mapping):
            continue
        task = cast("Mapping[str, object]", raw_task)
        raw_id = task.get("taskId")
        if isinstance(raw_id, str) and raw_id:
            extracted.append((index, raw_id, task))
    return extracted


def _detect_cycles(
    identities: Sequence[str],
    graph: Mapping[str, Sequence[str]],
) -> list[TaskDiagnostic]:
    color: dict[str, _VisitColor] = dict.fromkeys(identities, _VisitColor.WHITE)
    stack: list[str] = []
    stack_pos: dict[str, int] = {}
    reported_cycles: set[tuple[str, ...]] = set()
    diagnostics: list[TaskDiagnostic] = []

    def visit(node: str) -> None:
        color[node] = _VisitColor.GRAY
        stack_pos[node] = len(stack)
        stack.append(node)
        for target in graph[node]:
            target_color = color[target]
            if target_color is _VisitColor.GRAY:
                cycle = stack[stack_pos[target] :]
                # Canonicalize cycle rotation so each cycle is reported once.
                min_index = cycle.index(min(cycle))
                canonical = tuple(cycle[min_index:] + cycle[:min_index])
                if canonical not in reported_cycles:
                    reported_cycles.add(canonical)
                    diagnostics.append(
                        TaskDiagnostic(
                            level=DiagnosticLevel.ERROR,
                            criterion=TaskCriterion.DEPENDENCY_CYCLE,
                            path="tasks",
                            message=(
                                "dependency graph contains a cycle involving "
                                f"{canonical[0]!r}; remove an edge."
                            ),
                        )
                    )
            elif target_color is _VisitColor.WHITE:
                visit(target)
        stack.pop()
        del stack_pos[node]
        color[node] = _VisitColor.BLACK

    for identity in identities:
        if color[identity] is _VisitColor.WHITE:
            visit(identity)
    return diagnostics


def _transitive_dependencies(
    graph: Mapping[str, Sequence[str]],
) -> dict[str, frozenset[str]]:
    # Iterative reachability tolerates cycles without recursing indefinitely.
    reachable: dict[str, frozenset[str]] = {}
    for start in graph:
        seen: set[str] = set()
        pending = list(graph[start])
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            pending.extend(graph.get(current, ()))
        reachable[start] = frozenset(seen)
    return reachable


def _are_serialized(
    first_id: str,
    second_id: str,
    reachable: Mapping[str, frozenset[str]],
) -> bool:
    if first_id == second_id:
        return False
    return first_id in reachable[second_id] or second_id in reachable[first_id]


def validate_task_graph(tasks: Sequence[object]) -> tuple[TaskDiagnostic, ...]:
    """Validate cross-task identities, dependency references, cycles, and writes.

    Checks duplicate taskId values in linear time, reports unknown or
    self-referencing dependencies, detects each dependency cycle once via
    3-color DFS, and enforces order-independent transitive serialization for
    shared filesToWrite targets. Non-mapping or non-string entries are safely
    ignored rather than raising TypeError.

    Args:
        tasks: Ordered sequence of candidate task mappings from a task packet.

    Returns:
        Deterministic tuple of structured TaskDiagnostic violations.
    """
    valid_tasks = _extract_valid_tasks(tasks)
    counts = Counter(task_id for _, task_id, _ in valid_tasks)
    diagnostics: list[TaskDiagnostic] = [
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

    known = set(counts)
    sorted_known = sorted(known)
    unique_order = list(counts)
    graph: dict[str, list[str]] = {identity: [] for identity in unique_order}

    for index, task_id, task in valid_tasks:
        raw_deps = task.get("dependencies")
        if not isinstance(raw_deps, list):
            continue
        deps = cast("list[object]", raw_deps)
        for edge_index, raw_edge in enumerate(deps):
            if not isinstance(raw_edge, Mapping):
                continue
            edge = cast("Mapping[str, object]", raw_edge)
            target = edge.get("taskId")
            edge_path = f"tasks[{index}].dependencies[{edge_index}]"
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
            elif target == task_id:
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
                graph[task_id].append(target)

    diagnostics.extend(_detect_cycles(unique_order, graph))

    reachable = _transitive_dependencies(graph)
    writers_by_target: dict[str, list[tuple[int, str]]] = {}
    for index, task_id, task in valid_tasks:
        raw_writes = task.get("filesToWrite")
        if not isinstance(raw_writes, list):
            continue
        writes = cast("list[object]", raw_writes)
        seen_for_task: set[str] = set()
        for raw_target in writes:
            if (
                not isinstance(raw_target, str)
                or not raw_target
                or raw_target in seen_for_task
            ):
                continue
            seen_for_task.add(raw_target)
            writers_by_target.setdefault(raw_target, []).append((index, task_id))

    for target, writers in writers_by_target.items():
        for pos, (curr_idx, curr_id) in enumerate(writers):
            for prev_idx, prev_id in writers[:pos]:
                if not _are_serialized(prev_id, curr_id, reachable):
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

    return tuple(diagnostics)
