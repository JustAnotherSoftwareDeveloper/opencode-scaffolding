"""Skill Markdown frontmatter parsing and OpenCode V2 classification."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml

from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

from .errors import CatalogDiscoveryError, MalformedSkillError
from .models import (
    DiscoveredSkillFile,
    Skill,
    SkillFormat,
    SkillSource,
    SourceScope,
    default_precedence_for_scope,
)
from .skill_class import SkillClass

_LABEL_TO_SCOPE: dict[str, SourceScope] = {
    "archive": SourceScope.ARCHIVE,
    "global": SourceScope.OPENCODE_GLOBAL,
    "system": SourceScope.SYSTEM,
    "project": SourceScope.OPENCODE_PROJECT,
    "config": SourceScope.CONFIG,
    "extra": SourceScope.EXTRA,
}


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


def _resolve_autoinvoke(raw: Mapping[str, Any]) -> bool:
    """Resolve OpenCode V2 autoinvoke visibility from frontmatter fields."""
    metadata = raw.get("metadata")
    if isinstance(metadata, Mapping) and "opencode/autoinvoke" in metadata:
        value = metadata["opencode/autoinvoke"]
        if not isinstance(value, bool):
            raise ValueError("metadata['opencode/autoinvoke'] must be a bool")
        return value

    disable = raw.get("disable-model-invocation")
    if disable is not None:
        if not isinstance(disable, bool):
            raise ValueError("disable-model-invocation must be a bool")
        return not disable
    return True


def _extract_optional_str(raw: Mapping[str, Any], key: str) -> str:
    value = raw.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"'{key}' must be a string")
    return value


def _extract_metadata_mapping(raw: Mapping[str, Any]) -> Mapping[str, Any]:
    value = raw.get("metadata")
    if value is None:
        return MappingProxyType({})
    if not isinstance(value, Mapping):
        raise ValueError("'metadata' must be a mapping")
    return MappingProxyType(dict(value))


def parse_discovered_skill(
    entry: DiscoveredSkillFile, source: SkillSource
) -> Skill:
    """Parse one discovered skill file using strict repo or V2 rules."""
    try:
        raw = extract_frontmatter(entry.path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise MalformedSkillError(entry.path, str(exc)) from exc

    frontmatter: dict[str, Any] = raw if raw is not None else {}

    try:
        autoinvoke = _resolve_autoinvoke(frontmatter)
    except ValueError as exc:
        raise MalformedSkillError(entry.path, str(exc)) from exc

    if "class" in frontmatter or "selection" in frontmatter:
        try:
            meta = normalize_skill_metadata(frontmatter)
        except SkillMetadataError as exc:
            raise MalformedSkillError(entry.path, str(exc)) from exc
        optional = dict(meta.optional)
        return Skill(
            id=entry.skill_id,
            name=meta.name,
            description=meta.description,
            selection=meta.selection,
            class_=SkillClass(meta.skill_class),
            path=str(entry.path),
            source=source.source_label,
            scope=source.scope,
            skill_format=entry.skill_format,
            autoinvoke=autoinvoke,
            version=str(optional.pop("version", "")),
            license=str(optional.pop("license", "")),
            compatibility=str(optional.pop("compatibility", "")),
            permission=str(optional.pop("permission", "")),
            metadata=optional.pop("metadata", {}),
        )

    try:
        display_name = (
            _extract_optional_str(frontmatter, "name") or entry.skill_id
        )
        description = _extract_optional_str(frontmatter, "description")
        metadata_map = _extract_metadata_mapping(frontmatter)
        version = str(frontmatter.get("version") or "")
        license_val = str(frontmatter.get("license") or "")
        compatibility = str(frontmatter.get("compatibility") or "")
        permission = str(frontmatter.get("permission") or "")
    except ValueError as exc:
        raise MalformedSkillError(entry.path, str(exc)) from exc

    return Skill(
        id=entry.skill_id,
        name=display_name,
        description=description,
        selection=None,
        class_=None,
        path=str(entry.path),
        source=source.source_label,
        scope=source.scope,
        skill_format=entry.skill_format,
        autoinvoke=autoinvoke,
        version=version,
        license=license_val,
        compatibility=compatibility,
        permission=permission,
        metadata=metadata_map,
    )


def parse_skill_md(path: Path, source: str) -> Skill | None:
    """Read and parse one skill Markdown file, returning ``None`` on error."""
    resolved = path.resolve()
    is_dir_skill = path.name == "SKILL.md"
    skill_id = resolved.parent.name if is_dir_skill else path.stem
    skill_format = (
        SkillFormat.DIRECTORY if is_dir_skill else SkillFormat.STANDALONE
    )
    scope = _LABEL_TO_SCOPE.get(source, SourceScope.EXTRA)
    skill_source = SkillSource(
        root=resolved.parent,
        scope=scope,
        source_label=source,
        precedence=default_precedence_for_scope(scope),
        origin=f"direct:{source}",
    )
    entry = DiscoveredSkillFile(
        skill_id=skill_id,
        path=resolved,
        logical_path=path,
        skill_format=skill_format,
    )
    try:
        return parse_discovered_skill(entry, skill_source)
    except CatalogDiscoveryError:
        return None
