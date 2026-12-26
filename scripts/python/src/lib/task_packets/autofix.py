"""Bounded skills-only autofix for canonical task-packet state files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

from lib.shared.files import atomic_write_text

from .models import MAX_TASK_SKILLS
from .validate import format_root_errors, root_schema_errors, validate


def auto_fix(tasks: list[dict[str, Any]]) -> bool:
    """Fix purely structural ``skills`` array defects in *tasks* in place.

    Repairs empty strings, duplicate entries (keeping first occurrence), and
    lists longer than ``MAX_TASK_SKILLS`` items. Does not invent or remove
    unknown skill names.
    """
    changed = False
    for task in tasks:
        skills = task.get("skills")
        if not isinstance(skills, list):
            continue
        seen: set[str] = set()
        deduped: list[str] = []
        for skill in skills:
            if skill != "" and skill not in seen:
                seen.add(skill)
                deduped.append(skill)
        normalized = deduped[:MAX_TASK_SKILLS]
        if normalized != skills:
            task["skills"] = normalized
            changed = True
    return changed


def _only_repairable_skills_errors(
    errors: list[jsonschema.ValidationError],
) -> bool:
    """Return whether every schema error is a repairable ``skills`` error."""
    return bool(errors) and all(
        (
            list(error.absolute_path)[-1:] == ["skills"]
            and error.validator in {"maxItems", "uniqueItems"}
        )
        or (
            len(error.absolute_path) >= 2
            and list(error.absolute_path)[-2] == "skills"
            and error.validator == "minLength"
            and error.instance == ""
        )
        for error in errors
    )


def auto_fix_task_structure(
    state_path: str | Path, schema: dict[str, Any]
) -> dict[str, Any]:
    """Validate and atomically repair skills-only errors in *state_path*."""
    target = Path(state_path)
    parsed: object = json.loads(target.read_text(encoding="utf-8"))
    root_errors = root_schema_errors(parsed, schema)
    if root_errors and not _only_repairable_skills_errors(root_errors):
        return {"valid": False, "errors": format_root_errors(root_errors)}

    if not isinstance(parsed, dict) or not isinstance(
        parsed.get("tasks"), list
    ):
        return {"valid": False, "errors": format_root_errors(root_errors)}
    tasks: list[Any] = parsed["tasks"]
    if not all(isinstance(task, dict) for task in tasks):
        return {"valid": False, "errors": format_root_errors(root_errors)}

    fixed = auto_fix(tasks)
    root_errors = root_schema_errors(parsed, schema)
    if root_errors:
        return {"valid": False, "errors": format_root_errors(root_errors)}
    valid, errors = validate(parsed, schema)
    if not valid:
        return {"valid": False, "errors": errors}
    if fixed:
        atomic_write_text(
            target,
            json.dumps(parsed, indent=2, ensure_ascii=False) + "\n",
        )
    return {"valid": True, "fixed": fixed}
