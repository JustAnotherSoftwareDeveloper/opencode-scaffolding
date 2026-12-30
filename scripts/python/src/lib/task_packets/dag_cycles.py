"""Cycle detection and transitive reachability helpers for task-graph checks."""

from __future__ import annotations

from enum import IntEnum
from typing import TYPE_CHECKING

from .models import DiagnosticLevel, TaskCriterion, TaskDiagnostic

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


class _VisitColor(IntEnum):
    """Three-color DFS visitation states used during cycle detection."""

    WHITE = 0
    GRAY = 1
    BLACK = 2


def _canonical_cycle(cycle: Sequence[str]) -> tuple[str, ...]:
    # Canonicalize cycle rotation so each directed cycle is reported once.
    min_index = cycle.index(min(cycle))
    return tuple(cycle[min_index:]) + tuple(cycle[:min_index])


def detect_cycles(
    identities: Sequence[str],
    graph: Mapping[str, Sequence[str]],
) -> list[TaskDiagnostic]:
    """Detect each directed dependency cycle once using 3-color DFS.

    Args:
        identities: Ordered unique task identifiers forming the graph vertices.
        graph: Adjacency mapping from task ID to predecessor task IDs.

    Returns:
        List of DEPENDENCY_CYCLE TaskDiagnostic entries (empty when acyclic).
    """
    color: dict[str, _VisitColor] = dict.fromkeys(identities, _VisitColor.WHITE)
    stack: list[str] = []
    stack_pos: dict[str, int] = {}
    reported_cycles: set[tuple[str, ...]] = set()
    diagnostics: list[TaskDiagnostic] = []

    def record_cycle(target: str) -> None:
        canonical = _canonical_cycle(stack[stack_pos[target] :])
        if canonical in reported_cycles:
            return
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

    def visit(node: str) -> None:
        color[node] = _VisitColor.GRAY
        stack_pos[node] = len(stack)
        stack.append(node)
        for target in graph[node]:
            target_color = color[target]
            if target_color is _VisitColor.GRAY:
                record_cycle(target)
            elif target_color is _VisitColor.WHITE:
                visit(target)
        stack.pop()
        del stack_pos[node]
        color[node] = _VisitColor.BLACK

    for identity in identities:
        if color[identity] is _VisitColor.WHITE:
            visit(identity)
    return diagnostics


def transitive_dependencies(
    graph: Mapping[str, Sequence[str]],
) -> dict[str, frozenset[str]]:
    """Compute transitive dependency reachability iteratively (cycle-safe).

    Args:
        graph: Adjacency mapping from task ID to predecessor task IDs.

    Returns:
        Mapping from each task ID to the frozenset of all reachable predecessors.
    """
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


def are_serialized(
    first_id: str,
    second_id: str,
    reachable: Mapping[str, frozenset[str]],
) -> bool:
    """Return whether two distinct tasks are ordered via transitive dependencies.

    Args:
        first_id: First task identifier.
        second_id: Second task identifier.
        reachable: Precomputed transitive reachability map.

    Returns:
        True when either distinct task transitively depends on the other.
    """
    if first_id == second_id:
        return False
    return first_id in reachable[second_id] or second_id in reachable[first_id]
