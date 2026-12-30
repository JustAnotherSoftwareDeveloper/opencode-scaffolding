"""Bounded skills-only autofix for canonical task-packet state files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, cast

from lib.fs import atomic_write_text, read_utf8_text

from .models import MAX_TASK_SKILLS, AutoFixResult
from .validate import format_root_errors, root_schema_errors, validate_post_schema

if TYPE_CHECKING:
    from collections.abc import Mapping, MutableMapping, Sequence

    from lib.json_schema import SchemaIssue


def repair_task_skills(skills: Sequence[object]) -> tuple[list[str], bool]:
    """Return deduplicated, non-empty, bounded skills without mutating input.

    Ignores empty strings and non-string items safely without raising TypeError
    on unhashable values, preserving first-occurrence order up to
    MAX_TASK_SKILLS entries.

    Args:
        skills: Candidate skills sequence from a single task packet.

    Returns:
        Tuple of (normalized_skills, changed) where changed is True if
        normalized_skills differs from the input sequence.
    """
    seen: set[str] = set()
    deduped: list[str] = []
    for skill in skills:
        if not isinstance(skill, str) or skill == "" or skill in seen:
            continue
        seen.add(skill)
        deduped.append(skill)
    normalized = deduped[:MAX_TASK_SKILLS]
    return normalized, normalized != list(skills)


def auto_fix(tasks: Sequence[MutableMapping[str, object]]) -> bool:
    """Repair purely structural skills array defects across tasks in place.

    Removes empty strings, deduplicates entries preserving first occurrence,
    and truncates lists longer than MAX_TASK_SKILLS. Non-list skills fields are
    left unchanged.

    Args:
        tasks: Sequence of mutable task mappings to normalize in place.

    Returns:
        True if at least one task's skills list was modified; False otherwise.
    """
    changed = False
    for task in tasks:
        raw_skills = task.get("skills")
        if not isinstance(raw_skills, list):
            continue
        normalized, task_changed = repair_task_skills(cast("list[object]", raw_skills))
        if task_changed:
            task["skills"] = normalized
            changed = True
    return changed


def _is_repairable_skills_issue(issue: SchemaIssue) -> bool:
    if len(issue.path) == 3 and issue.path[0] == "tasks" and issue.path[2] == "skills":
        return issue.message.endswith((" is too long", " has non-unique elements"))
    if len(issue.path) == 4 and issue.path[0] == "tasks" and issue.path[2] == "skills":
        return issue.message == "'' should be non-empty"
    return False


def _only_repairable_skills_errors(issues: Sequence[SchemaIssue]) -> bool:
    return bool(issues) and all(_is_repairable_skills_issue(issue) for issue in issues)


def _extract_mutable_tasks(
    parsed: object,
    initial_issues: Sequence[SchemaIssue],
) -> tuple[dict[str, object], list[dict[str, object]]] | AutoFixResult:
    fallback_errors = tuple(format_root_errors(initial_issues))
    if not isinstance(parsed, dict):
        return AutoFixResult(
            valid=False,
            errors=fallback_errors or ("<root>: task packet must be a JSON object",),
        )
    parsed_dict = cast("dict[str, object]", parsed)
    raw_tasks = parsed_dict.get("tasks")
    if not isinstance(raw_tasks, list):
        return AutoFixResult(
            valid=False,
            errors=fallback_errors or ("tasks: expected a list of task objects",),
        )
    raw_task_list = cast("list[object]", raw_tasks)
    if not all(isinstance(task, dict) for task in raw_task_list):
        return AutoFixResult(
            valid=False,
            errors=fallback_errors
            or ("tasks: every task entry must be a JSON object",),
        )
    return parsed_dict, cast("list[dict[str, object]]", raw_task_list)


def auto_fix_task_structure(
    state_path: str | Path,
    schema: Mapping[str, object],
) -> AutoFixResult:
    """Validate and atomically repair skills-only defects in a state file.

    Only structural skills errors (empty strings, duplicates, or excess items)
    are repaired; any other schema or graph defect leaves the file untouched.

    Args:
        state_path: Path to the canonical task-packet JSON state file.
        schema: Parsed Draft-07 JSON Schema mapping.

    Returns:
        Immutable AutoFixResult describing validity, mutation, and errors.

    Raises:
        FileReadError: If state_path cannot be read as UTF-8 text.
        json.JSONDecodeError: If state_path does not contain valid JSON.
        SchemaError: If schema is not a valid Draft-07 specification.
        OSError: If atomically persisting the repaired state file fails.
    """
    target = Path(state_path)
    parsed: object = json.loads(read_utf8_text(target))
    initial_issues = root_schema_errors(parsed, schema)
    if initial_issues and not _only_repairable_skills_errors(initial_issues):
        return AutoFixResult(
            valid=False,
            errors=tuple(format_root_errors(initial_issues)),
        )

    extracted = _extract_mutable_tasks(parsed, initial_issues)
    if isinstance(extracted, AutoFixResult):
        return extracted
    parsed_dict, tasks = extracted

    fixed = auto_fix(tasks)
    # Re-run Draft-07 only when skills changed (e.g. removing "" left skills empty).
    if fixed:
        post_fix_issues = root_schema_errors(parsed_dict, schema)
        if post_fix_issues:
            return AutoFixResult(
                valid=False,
                errors=tuple(format_root_errors(post_fix_issues)),
            )

    structural_errors = validate_post_schema(parsed_dict)
    if structural_errors:
        return AutoFixResult(valid=False, errors=tuple(structural_errors))

    if fixed:
        atomic_write_text(
            target,
            json.dumps(parsed_dict, indent=2, ensure_ascii=False) + "\n",
        )
    return AutoFixResult(valid=True, fixed=fixed)
