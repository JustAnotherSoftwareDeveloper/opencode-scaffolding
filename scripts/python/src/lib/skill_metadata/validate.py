"""File-level frontmatter validation for canonical `SKILL.md` documents."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import FrontmatterError, parse_frontmatter

from .models import SkillValidationResult
from .parser import collect_metadata_errors

if TYPE_CHECKING:
    from pathlib import Path


def validate_frontmatter(data: object) -> tuple[str, ...]:
    """Validate parsed frontmatter fields and return deterministic error messages.

    Args:
        data: Parsed YAML object to validate against the skill metadata contract.

    Returns:
        Tuple of error messages (empty when valid).
    """
    return collect_metadata_errors(data)


def validate_skill_file(
    path: Path,
    *,
    root: Path | None = None,
) -> SkillValidationResult:
    """Read and validate one `SKILL.md` file against the canonical metadata contract.

    File I/O, containment, and YAML errors are captured in the returned
    SkillValidationResult rather than raised so callers can inspect batch results.

    Args:
        path: Path to the target `SKILL.md` file.
        root: Optional enclosing root directory enforced during file reading.

    Returns:
        Immutable SkillValidationResult describing validity and any diagnostics.
    """
    try:
        text = read_utf8_text(path, root=root)
    except (FileBoundaryError, FileReadError) as exc:
        return SkillValidationResult(errors=(str(exc),))

    try:
        parsed = parse_frontmatter(text)
    except FrontmatterError as exc:
        return SkillValidationResult(errors=(f"Frontmatter YAML error: {exc}",))

    if parsed.data is None:
        return SkillValidationResult(
            errors=(
                "File must start with '---' frontmatter delimiters "
                "followed by '---' on a later line",
            )
        )

    errors = validate_frontmatter(parsed.data)
    return SkillValidationResult(errors=errors)
