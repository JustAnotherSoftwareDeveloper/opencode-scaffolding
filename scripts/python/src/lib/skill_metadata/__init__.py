"""Canonical skill metadata contract, schema loader, and file validator."""

from __future__ import annotations

from .models import (
    OPTIONAL_FIELDS,
    TAG_GROUPS,
    SelectionProfile,
    SelectionTags,
    SkillClass,
    SkillMetadata,
    SkillMetadataError,
    SkillRole,
)
from .parser import load_skill_metadata_schema, normalize_skill_metadata
from .validate import (
    ValidationResult,
    extract_frontmatter_text,
    validate_frontmatter,
    validate_skill_file,
)

__all__ = [
    "OPTIONAL_FIELDS",
    "TAG_GROUPS",
    "SelectionProfile",
    "SelectionTags",
    "SkillClass",
    "SkillMetadata",
    "SkillMetadataError",
    "SkillRole",
    "ValidationResult",
    "extract_frontmatter_text",
    "load_skill_metadata_schema",
    "normalize_skill_metadata",
    "validate_frontmatter",
    "validate_skill_file",
]
