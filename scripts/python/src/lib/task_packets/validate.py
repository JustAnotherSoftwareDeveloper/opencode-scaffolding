"""Task-packet schema, structural, DAG, and write-target validation."""

from __future__ import annotations

import re
from typing import Any

import jsonschema


def root_schema_errors(
    packet: Any, schema: dict[str, Any]
) -> list[jsonschema.ValidationError]:
    """Return deterministic canonical-root schema errors for *packet*."""
    validator = jsonschema.Draft7Validator(
        schema, format_checker=jsonschema.Draft7Validator.FORMAT_CHECKER
    )
    return sorted(
        validator.iter_errors(packet),
        key=lambda error: (
            tuple(str(part) for part in error.absolute_path),
            error.message,
        ),
    )


def format_root_errors(errors: list[jsonschema.ValidationError]) -> list[str]:
    """Format JSON Schema errors into ``path: message`` strings."""
    formatted: list[str] = []
    for error in errors:
        path = ".".join(str(part) for part in error.absolute_path) or "$"
        formatted.append(f"{path}: {error.message}")
    return formatted


def validate_root(
    packet: Any, schema: dict[str, Any]
) -> tuple[bool, list[str]]:
    """Validate a complete task-packet root against its canonical schema."""
    errors = root_schema_errors(packet, schema)
    if errors:
        return False, format_root_errors(errors)
    return True, []


def _diagnostic(level: str, criterion: str, path: str, message: str) -> str:
    return f"{level} [{criterion}] {path}: {message}"


def _validate_file_array(arr: list[Any], path: str, label: str) -> list[str]:
    """Validate that a file array contains unique, non-empty, literal paths."""
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(arr):
        if not isinstance(item, str):
            errors.append(
                f"{path}.{label}[{index}]: expected string, got "
                f"{type(item).__name__}"
            )
        elif item == "":
            errors.append(f"{path}.{label}[{index}]: empty string not allowed")
        elif re.search(r"<[^<>]+>|\$\{[^{}]+\}|\{\{[^{}]+\}\}", item):
            errors.append(
                f"{path}.{label}[{index}]: placeholder path not allowed: "
                f"{item!r}"
            )
        elif item in seen:
            errors.append(f"{path}.{label}: duplicate entry: {item!r}")
        seen.add(item)
    return errors


def _validate_execution_steps(
    steps: list[dict[str, Any]], path: str
) -> list[str]:
    """Validate execution instruction steps are sequential starting at 1."""
    errors: list[str] = []
    for expected_step, step in enumerate(steps, start=1):
        step_num = step.get("step")
        if step_num != expected_step:
            errors.append(
                f"{path}.executionInstructions[{expected_step - 1}]: "
                f"expected step {expected_step}, got {step_num}"
            )
    return errors


def _validate_cross_task_invariants(tasks: list[dict[str, Any]]) -> list[str]:
    """Validate unique taskIds, acyclic dependencies, and serialized writes."""
    diagnostics: list[str] = []
    identities = [task["taskId"] for task in tasks]
    known = set(identities)

    for identity in sorted(known):
        if identities.count(identity) > 1:
            diagnostics.append(
                _diagnostic(
                    "ERROR",
                    "identity",
                    "tasks",
                    f"taskId {identity!r} is duplicated; assign unique task "
                    "identities.",
                )
            )

    graph: dict[str, list[str]] = {identity: [] for identity in identities}
    for index, task in enumerate(tasks):
        path = f"tasks[{index}]"
        for edge_index, edge in enumerate(task.get("dependencies", [])):
            target = edge.get("taskId")
            edge_path = f"{path}.dependencies[{edge_index}]"
            if target not in known:
                diagnostics.append(
                    _diagnostic(
                        "ERROR",
                        "dependency-reference",
                        edge_path,
                        f"unknown taskId {target!r}; use one of "
                        f"{sorted(known)!r}.",
                    )
                )
            elif target == identities[index]:
                diagnostics.append(
                    _diagnostic(
                        "ERROR",
                        "dependency-cycle",
                        edge_path,
                        "self-reference creates a cycle; "
                        "reference a prior or independent task.",
                    )
                )
            else:
                graph[identities[index]].append(target)

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            diagnostics.append(
                _diagnostic(
                    "ERROR",
                    "dependency-cycle",
                    "tasks",
                    f"dependency graph contains a cycle involving {node!r}; "
                    "remove an edge.",
                )
            )
            return
        if node in visited:
            return
        visiting.add(node)
        for target in graph[node]:
            visit(target)
        visiting.remove(node)
        visited.add(node)

    for identity in identities:
        visit(identity)

    owners: dict[str, int] = {}
    for index, task in enumerate(tasks):
        for target in task.get("filesToWrite", []):
            previous = owners.get(target)
            if previous is None:
                owners[target] = index
                continue
            serialized = any(
                edge.get("taskId") == identities[previous]
                for edge in task.get("dependencies", [])
            )
            if not serialized:
                diagnostics.append(
                    _diagnostic(
                        "ERROR",
                        "write-target-conflict",
                        f"tasks[{index}].filesToWrite",
                        f"write target {target!r} is also owned by "
                        f"tasks[{previous}]; split the target or add a "
                        "dependency edge to serialize the writes.",
                    )
                )
            else:
                owners[target] = index
    return diagnostics


def validate(packet: Any, schema: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate a complete canonical task packet against *schema* and rules."""
    root_valid, root_errors = validate_root(packet, schema)
    if not root_valid:
        return False, root_errors

    tasks: list[dict[str, Any]] = packet["tasks"]
    errors: list[str] = []
    for index, task in enumerate(tasks):
        path = f"tasks[{index}]"
        steps = task.get("executionInstructions")
        if steps:
            errors.extend(_validate_execution_steps(steps, path))
        for field_name in ("filesToRead", "filesToWrite"):
            arr = task.get(field_name)
            if isinstance(arr, list):
                errors.extend(_validate_file_array(arr, path, field_name))

    errors.extend(_validate_cross_task_invariants(tasks))
    return len(errors) == 0, errors
