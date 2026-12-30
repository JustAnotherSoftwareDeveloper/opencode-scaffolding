"""Skill Markdown frontmatter parsing and OpenCode V2 classification."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from pydantic import ConfigDict, TypeAdapter

from lib.fs import FileReadError, read_utf8_text, resolve_path
from lib.markdown import FrontmatterError, parse_frontmatter
from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

from .errors import CatalogDiscoveryError, MalformedSkillError
from .models import (
    DiscoveredSkillFile,
    Skill,
    SkillFormat,
    SkillSource,
    default_precedence_for_scope,
    scope_for_source_label,
)

if TYPE_CHECKING:
    from pathlib import Path

_OBJECT_MAPPING_ADAPTER: Final[TypeAdapter[dict[object, object]]] = TypeAdapter(
    dict[object, object],
    config=ConfigDict(strict=True),
)


def extract_frontmatter(file_path: Path) -> dict[str, object] | None:
    """Read and parse the leading YAML frontmatter mapping from a skill file.

    Args:
        file_path: Path to the UTF-8 Markdown skill file.

    Returns:
        String-keyed frontmatter dictionary, or None when no frontmatter header exists.

    Raises:
        FileReadError: If file_path cannot be read safely as UTF-8.
        FrontmatterError: If the frontmatter block is malformed or exceeds limits.
    """
    result = parse_frontmatter(read_utf8_text(file_path))
    if result.data is None:
        return None
    return dict(result.data)


def _resolve_autoinvoke(raw: Mapping[str, object]) -> bool:
    metadata = raw.get("metadata")
    if isinstance(metadata, Mapping):
        metadata_map = _OBJECT_MAPPING_ADAPTER.validate_python(metadata)
        if "opencode/autoinvoke" in metadata_map:
            value = metadata_map["opencode/autoinvoke"]
            if not isinstance(value, bool):
                raise TypeError("metadata['opencode/autoinvoke'] must be a bool")
            return value

    disable = raw.get("disable-model-invocation")
    if disable is not None:
        if not isinstance(disable, bool):
            raise TypeError("disable-model-invocation must be a bool")
        return not disable
    return True


def _extract_optional_str(raw: Mapping[str, object], key: str) -> str:
    value = raw.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise TypeError(f"'{key}' must be a string")
    return value


def _extract_optional_scalar(raw: Mapping[str, object], key: str) -> str:
    value = raw.get(key)
    return "" if value is None else str(value)


def _extract_metadata_mapping(raw: Mapping[str, object]) -> Mapping[str, object]:
    value = raw.get("metadata")
    if value is None:
        return MappingProxyType({})
    if not isinstance(value, Mapping):
        raise TypeError("'metadata' must be a mapping")
    raw_map = _OBJECT_MAPPING_ADAPTER.validate_python(value)
    normalized: dict[str, object] = {}
    for key, item in raw_map.items():
        if not isinstance(key, str):
            raise TypeError("'metadata' keys must be strings")
        normalized[key] = item
    return MappingProxyType(normalized)


def parse_skill_text(
    text: str,
    *,
    entry: DiscoveredSkillFile,
    source: SkillSource,
) -> Skill:
    """Parse raw skill Markdown text using strict repo or lenient external V2 rules.

    Args:
        text: Full UTF-8 Markdown content of the skill file.
        entry: Discovered file metadata providing skill ID, path, and layout format.
        source: Source root descriptor supplying label and scope metadata.

    Returns:
        Immutable normalized Skill catalog record.

    Raises:
        MalformedSkillError: If frontmatter YAML or skill metadata violates contracts.
    """
    try:
        parsed = parse_frontmatter(text)
    except FrontmatterError as exc:
        raise MalformedSkillError(entry.path, str(exc)) from exc

    frontmatter: Mapping[str, object] = parsed.data if parsed.data is not None else {}

    try:
        autoinvoke = _resolve_autoinvoke(frontmatter)
    except (TypeError, ValueError) as exc:
        raise MalformedSkillError(entry.path, str(exc)) from exc

    # Repo-managed skills declare `class` or `selection` and must satisfy the strict
    # canonical metadata schema; external OpenCode V2 skills omit both keys and fall
    # back to lenient frontmatter extraction with filename-derived IDs.
    if "class" in frontmatter or "selection" in frontmatter:
        try:
            meta = normalize_skill_metadata(frontmatter)
        except SkillMetadataError as exc:
            raise MalformedSkillError(entry.path, str(exc)) from exc
        return Skill(
            id=entry.skill_id,
            name=meta.name,
            description=meta.description,
            selection=meta.selection,
            class_=meta.skill_class,
            path=str(entry.path),
            source=source.source_label,
            scope=source.scope,
            skill_format=entry.skill_format,
            autoinvoke=autoinvoke,
            version=meta.version or "",
            license=meta.license or "",
            compatibility=meta.compatibility or "",
            permission=meta.permission or "",
            metadata=meta.metadata,
        )

    try:
        display_name = _extract_optional_str(frontmatter, "name") or entry.skill_id
        description = _extract_optional_str(frontmatter, "description")
        metadata_map = _extract_metadata_mapping(frontmatter)
        version = _extract_optional_scalar(frontmatter, "version")
        license_val = _extract_optional_scalar(frontmatter, "license")
        compatibility = _extract_optional_scalar(frontmatter, "compatibility")
        permission = _extract_optional_scalar(frontmatter, "permission")
    except (TypeError, ValueError) as exc:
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


def parse_discovered_skill(entry: DiscoveredSkillFile, source: SkillSource) -> Skill:
    """Read and parse one discovered skill file into a normalized Skill record.

    Args:
        entry: Discovered skill file metadata from `scan_skill_root`.
        source: Owning SkillSource descriptor.

    Returns:
        Immutable normalized Skill catalog record.

    Raises:
        MalformedSkillError: If the file cannot be read or fails frontmatter parsing.
    """
    try:
        text = read_utf8_text(entry.path)
    except FileReadError as exc:
        raise MalformedSkillError(entry.path, exc.reason) from exc
    return parse_skill_text(text, entry=entry, source=source)


def parse_skill_md(path: Path, source: str) -> Skill | None:
    """Read and parse one skill Markdown file, returning None on discovery error.

    Args:
        path: Path to a directory `SKILL.md` or standalone `.md` skill file.
        source: Short source label such as `project`, `global`, or `extra`.

    Returns:
        Parsed Skill record, or None if reading or parsing fails.
    """
    try:
        resolved = resolve_path(path)
    except FileReadError:
        return None

    is_dir_skill = path.name == "SKILL.md"
    skill_id = resolved.parent.name if is_dir_skill else path.stem
    skill_format = SkillFormat.DIRECTORY if is_dir_skill else SkillFormat.STANDALONE
    scope = scope_for_source_label(source)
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
