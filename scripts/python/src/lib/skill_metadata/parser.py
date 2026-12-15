"""Normalization and JSON Schema loading for skill metadata."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .models import (
    OPTIONAL_FIELDS,
    TAG_GROUPS,
    SelectionProfile,
    SelectionTags,
    SkillMetadata,
    SkillMetadataError,
)

_NAME = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_ROOT = {"name", "description", "selection", "class", *OPTIONAL_FIELDS}
_SELECTION = {"role", "aliases", "tags", "use_when", "not_for", "supports"}
_OBSOLETE = {
    "schema_version",
    "cues",
    "relationships",
    "facets",
    "routing",
    "location",
    "score",
    "rank",
    "threshold",
}


def _text(value: Any, field: str, max_length: int = 128) -> str:
    """Validate non-empty trimmed single-line text within *max_length*."""
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "\n" in value
        or "\r" in value
    ):
        raise SkillMetadataError(
            f"{field} must be a trimmed single-line string"
        )
    if len(value) > max_length:
        raise SkillMetadataError(f"{field} exceeds {max_length} characters")
    return value


def _items(value: Any, field: str, *, names: bool = False) -> tuple[str, ...]:
    """Validate a non-empty list of unique trimmed strings."""
    if not isinstance(value, list) or not value:
        raise SkillMetadataError(f"{field} must be a non-empty string array")
    if len(value) > 32:
        raise SkillMetadataError(f"{field} exceeds 32 entries")
    result = tuple(_text(item, field) for item in value)
    if len(set(result)) != len(result):
        raise SkillMetadataError(f"{field} must be unique")
    if names and any(not _NAME.fullmatch(item) for item in result):
        raise SkillMetadataError(f"{field} must contain canonical skill names")
    return result


def normalize_skill_metadata(data: object) -> SkillMetadata:
    """Validate and normalize a skill frontmatter mapping."""
    if not isinstance(data, Mapping):
        raise SkillMetadataError("skill metadata must be an object")
    obsolete = set(data) & _OBSOLETE
    if obsolete:
        raise SkillMetadataError(
            f"obsolete metadata fields: {', '.join(sorted(obsolete))}"
        )
    unknown = set(data) - _ROOT
    if unknown:
        raise SkillMetadataError(
            f"unknown metadata fields: {', '.join(sorted(unknown))}"
        )
    name = _text(data.get("name"), "name")
    if not _NAME.fullmatch(name):
        raise SkillMetadataError("name must be a canonical skill name")
    description = _text(data.get("description"), "description", 1024)
    skill_class = data.get("class")
    if skill_class not in (
        "operation",
        "delegated",
        "inline",
        "planning",
        "documentation",
    ):
        raise SkillMetadataError("class must be a canonical skill class")
    raw_selection = data.get("selection")
    if not isinstance(raw_selection, Mapping):
        raise SkillMetadataError("selection is required and must be an object")
    unknown_sel = set(raw_selection) - _SELECTION
    if unknown_sel:
        raise SkillMetadataError(
            f"unknown selection fields: {', '.join(sorted(unknown_sel))}"
        )
    role = raw_selection.get("role")
    if role not in ("owner", "support", "reference"):
        raise SkillMetadataError(
            "selection.role must be owner, support, or reference"
        )
    raw_tags = raw_selection.get("tags")
    if not isinstance(raw_tags, Mapping) or not raw_tags:
        raise SkillMetadataError(
            "selection.tags must contain at least one tag group"
        )
    unknown_tags = set(raw_tags) - set(TAG_GROUPS)
    if unknown_tags:
        raise SkillMetadataError(
            f"unknown tag groups: {', '.join(sorted(unknown_tags))}"
        )
    tags = SelectionTags(
        **{
            group: _items(raw_tags[group], f"tags.{group}")
            for group in raw_tags
        }
    )
    aliases = (
        _items(raw_selection["aliases"], "selection.aliases")
        if "aliases" in raw_selection
        else ()
    )
    conditions = {
        key: _items(raw_selection[key], f"selection.{key}")
        for key in ("use_when", "not_for")
        if key in raw_selection
    }
    supports = (
        _items(raw_selection["supports"], "selection.supports", names=True)
        if "supports" in raw_selection
        else ()
    )
    if name in supports:
        raise SkillMetadataError(
            "selection.supports cannot contain the skill itself"
        )
    optional: dict[str, Any] = {}
    for key in OPTIONAL_FIELDS:
        if key in data:
            value = data[key]
            if key == "metadata":
                if not isinstance(value, Mapping):
                    raise SkillMetadataError("metadata must be an object")
                optional[key] = dict(value)
            else:
                optional[key] = _text(value, key, 256)
    return SkillMetadata(
        name,
        description,
        SelectionProfile(
            role,
            tags,
            aliases,
            conditions.get("use_when", ()),
            conditions.get("not_for", ()),
            supports,
        ),
        skill_class,
        optional,
    )


def load_skill_metadata_schema(path: Path | None = None) -> dict[str, Any]:
    """Load the published machine-readable skill-selection JSON Schema."""
    schema = path or Path(__file__).with_name("skill-selection.schema.json")
    return json.loads(schema.read_text(encoding="utf-8"))
