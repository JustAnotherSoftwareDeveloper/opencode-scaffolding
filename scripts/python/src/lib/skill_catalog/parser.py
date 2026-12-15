"""SKILL.md frontmatter parsing for skill catalog discovery."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

from .models import Skill


def extract_frontmatter(file_path: Path) -> dict[str, Any] | None:
    """Parse the leading YAML frontmatter block from *file_path*."""
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return None

    end_idx: int | None = None
    for index in range(1, len(lines)):
        if lines[index].rstrip() == "---":
            end_idx = index
            break
    if end_idx is None:
        return None

    parsed = yaml.safe_load("\n".join(lines[1:end_idx]))
    if parsed is None:
        return {}
    if not isinstance(parsed, dict):
        raise ValueError(
            f"Frontmatter in {file_path} must be a mapping "
            f"(got {type(parsed).__name__})"
        )
    return dict(parsed)


def parse_skill_md(path: Path, source: str) -> Skill | None:
    """Read and normalize one ``SKILL.md`` into a :class:`Skill`, or None."""
    try:
        raw = extract_frontmatter(path)
        if raw is None:
            return None
        metadata = normalize_skill_metadata(raw)
    except (OSError, ValueError, yaml.YAMLError, SkillMetadataError):
        return None
    optional = dict(metadata.optional)
    return Skill(
        name=metadata.name,
        description=metadata.description,
        selection=metadata.selection,
        class_=metadata.skill_class,
        path=str(path.resolve()),
        source=source,
        version=str(optional.pop("version", "")),
        license=str(optional.pop("license", "")),
        compatibility=str(optional.pop("compatibility", "")),
        metadata=optional.pop("metadata", {}),
        permission=str(optional.pop("permission", "")),
    )
