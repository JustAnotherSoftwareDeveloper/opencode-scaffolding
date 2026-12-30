"""Fail-closed offline orchestration of OpenCode V2 skill discovery."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .errors import CatalogDiscoveryError
from .index import SkillIndex
from .models import (
    CollectionOutput,
    SkillSource,
    default_precedence_for_scope,
    scope_for_source_label,
)
from .parser import parse_discovered_skill
from .roots import build_search_plan
from .scanner import scan_skill_root

if TYPE_CHECKING:
    from collections.abc import Sequence

    from lib.skill_metadata import SkillClass


def _coerce_source(root: Path, source: str | SkillSource) -> SkillSource:
    if isinstance(source, SkillSource):
        return source
    scope = scope_for_source_label(source)
    return SkillSource(
        root=root,
        scope=scope,
        source_label=source,
        precedence=default_precedence_for_scope(scope),
        origin=f"direct:{source}",
    )


def discover_skills_from_root(
    root: Path,
    source: str | SkillSource,
    index: SkillIndex,
) -> tuple[str, ...]:
    """Scan and parse every skill under root, recording skills and errors in index.

    Args:
        root: Filesystem directory to scan for skills.
        source: Source label string or fully configured SkillSource descriptor.
        index: SkillIndex receiving parsed skills and fail-closed errors.

    Returns:
        Tuple of non-fatal diagnostic strings emitted while scanning root.
    """
    skill_source = _coerce_source(root, source)
    scan_result = scan_skill_root(skill_source)

    for err in scan_result.errors:
        index.add_error(err)

    for entry in scan_result.entries:
        try:
            skill = parse_discovered_skill(entry, skill_source)
        except CatalogDiscoveryError as exc:
            index.add_error(exc)
            continue
        index.add(skill, precedence=skill_source.precedence)

    return scan_result.diagnostics


def discover_all_skills(
    index: SkillIndex,
    *,
    project_root: Path | None = None,
    config_dir: Path | None = None,
    extra_paths: Sequence[Path] | None = None,
    include_archive: bool = False,
    include_config_sources: bool = True,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> tuple[str, ...]:
    """Discover, validate, and finalize the offline OpenCode V2 skill inventory.

    Args:
        index: SkillIndex populated with discovered skills and validated at the end.
        project_root: Project directory root; defaults to the current working directory.
        config_dir: Global OpenCode config directory; defaults to `~/.config/opencode`.
        extra_paths: Optional extra scan directories ordered lowest to highest priority.
        include_archive: Whether to include `archive/skills` directories.
        include_config_sources: Whether to expand local paths from `opencode.json(c)`.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.

    Returns:
        Tuple of non-fatal diagnostics collected across planning and scanning.

    Raises:
        CatalogDiscoveryError: If config loading, scanning, parsing, collision checks,
            or `supports` resolution fails closed.
    """
    resolved_project = project_root or Path.cwd()
    resolved_config = config_dir or Path.home() / ".config" / "opencode"

    plan = build_search_plan(
        project_root=resolved_project,
        config_dir=resolved_config,
        extra_paths=extra_paths or (),
        include_archive=include_archive,
        include_config_sources=include_config_sources,
        home_dir=home_dir,
        system_dir=system_dir,
    )
    diagnostics: list[str] = list(plan.diagnostics)

    for source in plan.sources:
        diagnostics.extend(discover_skills_from_root(source.root, source, index))

    index.finalize()
    return tuple(diagnostics)


def collect_skills(
    *,
    project_root: Path | None = None,
    config_dir: Path | None = None,
    extra_paths: Sequence[Path] | None = None,
    include_archive: bool = False,
    include_config_sources: bool = True,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
    class_filters: Sequence[str | SkillClass] = (),
) -> CollectionOutput:
    """Discover, filter, and serialize the deduplicated OpenCode V2 skill catalog.

    Args:
        project_root: Project directory root; defaults to the current working directory.
        config_dir: Global OpenCode config directory; defaults to `~/.config/opencode`.
        extra_paths: Optional extra scan directories ordered lowest to highest priority.
        include_archive: Whether to include `archive/skills` directories.
        include_config_sources: Whether to expand local paths from `opencode.json(c)`.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.
        class_filters: Optional SkillClass filter sequence applied to resolved winners.

    Returns:
        Immutable CollectionOutput containing JSON text, skills, warnings, and
        diagnostics.

    Raises:
        CatalogDiscoveryError: If any discovery or finalization check fails closed.
    """
    index = SkillIndex()
    diagnostics = discover_all_skills(
        index,
        project_root=project_root,
        config_dir=config_dir,
        extra_paths=extra_paths,
        include_archive=include_archive,
        include_config_sources=include_config_sources,
        home_dir=home_dir,
        system_dir=system_dir,
    )
    skills = tuple(
        index.filter_by_classes(class_filters) if class_filters else index.resolve()
    )
    json_text = index.to_json(class_filters)
    return CollectionOutput(
        json_text=json_text,
        skills=skills,
        warnings=tuple(index.warnings),
        diagnostics=diagnostics,
    )
