"""File-level frontmatter validation for ``SKILL.md`` files."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

import yaml

from .models import SkillMetadataError
from .parser import normalize_skill_metadata


class ValidationResult(TypedDict):
    """Result of validating one ``SKILL.md`` file's frontmatter."""

    valid: bool
    errors: list[str]


def extract_frontmatter_text(text: str) -> str | None:
    """Extract raw YAML frontmatter between leading ``---`` delimiters."""
    if not text.startswith("---"):
        return None
    rest = text[3:]
    end_idx = rest.find("\n---")
    if end_idx == -1:
        return None
    return rest[:end_idx]


def validate_frontmatter(data: object) -> list[str]:
    """Validate parsed frontmatter fields and return error messages."""
    try:
        normalize_skill_metadata(data)
    except SkillMetadataError as exc:
        return [str(exc)]
    return []


def validate_skill_file(path: Path) -> ValidationResult:
    """Read and validate one ``SKILL.md`` file's YAML frontmatter."""
    if not path.is_file():
        return {"valid": False, "errors": [f"File not found: {path}"]}

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {"valid": False, "errors": [f"Cannot read file: {exc}"]}

    frontmatter = extract_frontmatter_text(text)
    if frontmatter is None:
        return {
            "valid": False,
            "errors": [
                "File must start with '---' frontmatter delimiters "
                "followed by '---' on a later line"
            ],
        }

    try:
        parsed = yaml.safe_load(frontmatter)
    except yaml.YAMLError as exc:
        return {
            "valid": False,
            "errors": [f"Frontmatter YAML parse error: {exc}"],
        }

    errors = validate_frontmatter(parsed)
    return {"valid": len(errors) == 0, "errors": errors}
