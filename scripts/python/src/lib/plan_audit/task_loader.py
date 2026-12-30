"""Typed task-packet boundary loading and lenient fallback projection."""

from __future__ import annotations

from typing import Final

from pydantic import TypeAdapter, ValidationError

from lib.task_packets import (
    InvalidTaskPacketError,
    PlanningContext,
    TaskDependency,
    TaskItem,
    TaskPacket,
    parse_task_packet,
)

_OBJECT_LIST_ADAPTER: Final[TypeAdapter[list[object]]] = TypeAdapter(list[object])
_STRING_DICT_ADAPTER: Final[TypeAdapter[dict[str, object]]] = TypeAdapter(
    dict[str, object]
)


def _coerce_string_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(
        str(item)
        for item in _OBJECT_LIST_ADAPTER.validate_python(raw)
        if item is not None
    )


def _coerce_dependencies(raw: object) -> tuple[TaskDependency, ...]:
    if not isinstance(raw, list):
        return ()
    deps: list[TaskDependency] = []
    for entry in _OBJECT_LIST_ADAPTER.validate_python(raw):
        try:
            dep_map = _STRING_DICT_ADAPTER.validate_python(entry)
        except ValidationError:
            continue
        raw_tid = dep_map.get("taskId")
        if isinstance(raw_tid, str):
            raw_handoff = dep_map.get("handoff")
            deps.append(
                TaskDependency(
                    task_id=raw_tid,
                    handoff=raw_handoff if isinstance(raw_handoff, str) else "",
                )
            )
    return tuple(deps)


def _coerce_task_item(raw: object) -> TaskItem | None:
    try:
        task_map = _STRING_DICT_ADAPTER.validate_python(raw)
    except ValidationError:
        return None
    raw_tid = task_map.get("taskId")
    raw_purpose = task_map.get("purpose")
    return TaskItem(
        task_id=raw_tid if isinstance(raw_tid, str) else "",
        purpose=raw_purpose if isinstance(raw_purpose, str) else "",
        context="",
        contracts=(),
        files_to_read=_coerce_string_tuple(task_map.get("filesToRead")),
        files_to_write=_coerce_string_tuple(task_map.get("filesToWrite")),
        skills=_coerce_string_tuple(task_map.get("skills")),
        execution_instructions=(),
        verification=(),
        expected_output="",
        dependencies=_coerce_dependencies(task_map.get("dependencies")),
    )


def coerce_audit_packet(
    parsed: object,
) -> tuple[TaskPacket | None, list[object], bool]:
    """Convert parsed JSON root into a typed TaskPacket plus raw tasks list.

    Attempts strict Pydantic v2 parsing via `lib.task_packets.parse_task_packet`
    first, falling back to a lenient typed TaskPacket projection when a broken
    plan still warrants DAG, predecessor-read, parity, and skill diagnostics.

    Args:
        parsed: Deserialized JSON root value from `tasks.json`.

    Returns:
        Tuple of `(packet, raw_tasks, is_strict)` where `packet` is a typed
        TaskPacket (or None when `parsed` is not a JSON object), `raw_tasks`
        holds raw task entries for schema/graph validation, and `is_strict`
        indicates whether strict TaskPacketDocument parsing succeeded.
    """
    try:
        root_map = _STRING_DICT_ADAPTER.validate_python(parsed)
    except ValidationError:
        return None, [], False

    raw_tasks_obj = root_map.get("tasks")
    raw_tasks = (
        _OBJECT_LIST_ADAPTER.validate_python(raw_tasks_obj)
        if isinstance(raw_tasks_obj, list)
        else []
    )
    try:
        strict_packet = parse_task_packet(root_map)
    except InvalidTaskPacketError:
        items = tuple(
            item
            for entry in raw_tasks
            if (item := _coerce_task_item(entry)) is not None
        )
        raw_summary = root_map.get("summary")
        raw_slug = root_map.get("slug")
        return (
            TaskPacket(
                summary=raw_summary if isinstance(raw_summary, str) else "",
                slug=raw_slug if isinstance(raw_slug, str) else "",
                planning_context=PlanningContext(
                    planning_skills=(),
                    assumptions=(),
                    shared_contracts=(),
                ),
                tasks=items,
            ),
            raw_tasks,
            False,
        )
    return strict_packet, raw_tasks, True
