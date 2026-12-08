"""Legacy ``validate-skill-md`` shape projection over canonical checks.

The canonical rule owner is :mod:`lib.skill_validator.canonical`. This module
projects the entrypoint frontmatter, body, step-shape, and passive-role checks
into the historical whole-file result shape:

    {"valid": bool, "errors": [str]}

Compatibility promise for the retained entrypoint:

- one or many ``SKILL.md`` paths produce the same JSON object or list;
- exits remain ``0`` (all valid), ``1`` (any invalid), and ``2`` (bad input,
  supplied by Click);
- the retained golden diagnostics keep their historical wording.

The projection uses the canonical checks and messages. New diagnostics are
not claimed to be byte-identical to the retired engine; where the canonical
rule owns a message, its wording replaces the legacy duplicate. Frontmatter
delimiter and parse decisions come from the canonical check. A pre-read keeps
the historical ``Unable to read file`` message for a genuine read failure so
the switch does not hide an unreadable entrypoint.

Consumers:
  - :mod:`cli.validate_skill_md`
"""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from .frontmatter import (
    check_body_nonempty,
    check_frontmatter,
    check_passive_role,
    check_step_shape,
)
from .scope import SkillWorkspace


class ShapeResult(TypedDict):
    """Historical whole-file result for one Markdown path."""

    valid: bool
    errors: list[str]


def _workspace(path: Path) -> SkillWorkspace:
    """Return the one-file workspace used by the projection checks."""
    return SkillWorkspace(root=path.parent, entrypoint=path, documents=(path,))


def project_skill_document(path: Path) -> ShapeResult:
    """Project one whole-file shape result from the canonical checks.

    Args:
        path: Path to the Markdown document to validate.

    Returns:
        The historical result object with ``valid`` and ``errors`` keys.
    """
    if not path.is_file():
        return {"valid": False, "errors": [f"File not found: {path}"]}

    errors: list[str] = []
    if path.name != "SKILL.md":
        errors.append("path must end in SKILL.md")

    try:
        path.read_text(encoding="utf-8")
    except OSError as exc:
        return {"valid": False, "errors": [f"Unable to read file: {exc}"]}

    workspace = _workspace(path)
    frontmatter = check_frontmatter(workspace)
    if frontmatter:
        return {
            "valid": False,
            "errors": errors + [item.message for item in frontmatter],
        }

    for check in (
        check_body_nonempty,
        check_step_shape,
        check_passive_role,
    ):
        errors.extend(item.message for item in check(workspace))

    return {"valid": not errors, "errors": errors}
