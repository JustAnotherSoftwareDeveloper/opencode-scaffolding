"""Fail-closed offline orchestration of OpenCode V2 skill discovery."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from lib.shared.files import atomic_write_text

from .errors import CatalogDiscoveryError
from .index import SkillIndex
from .models import (
    CollectionOutput,
    SkillSource,
    SourceScope,
    default_precedence_for_scope,
)
from .parser import parse_discovered_skill
from .roots import build_search_plan, get_standard_search_roots
from .scanner import scan_skill_root
from .skill_class import SkillClass

_LABEL_TO_SCOPE: dict[str, SourceScope] = {
    "archive": SourceScope.ARCHIVE,
    "global": SourceScope.OPENCODE_GLOBAL,
    "system": SourceScope.SYSTEM,
    "project": SourceScope.OPENCODE_PROJECT,
    "config": SourceScope.CONFIG,
    "extra": SourceScope.EXTRA,
}


def _coerce_source(root: Path, source: str | SkillSource) -> SkillSource:
    if isinstance(source, SkillSource):
        return source
    scope = _LABEL_TO_SCOPE.get(source, SourceScope.EXTRA)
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
    *,
    diagnostics: list[str] | None = None,
) -> None:
    """Scan and parse every skill under *root*, aggregating all failures."""
    skill_source = _coerce_source(root, source)
    scan_result = scan_skill_root(skill_source)

    if diagnostics is not None:
        diagnostics.extend(scan_result.diagnostics)
    for err in scan_result.errors:
        index.add_error(err)

    for entry in scan_result.entries:
        try:
            skill = parse_discovered_skill(entry, skill_source)
        except CatalogDiscoveryError as exc:
            index.add_error(exc)
            continue
        index.add(skill, precedence=skill_source.precedence)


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
    diagnostics: list[str] | None = None,
) -> None:
    """Discover, validate, and finalize the offline OpenCode V2 inventory."""
    resolved_project = project_root or Path.cwd()
    resolved_config = config_dir or Path.home() / ".config" / "opencode"

    sources, plan_diagnostics = build_search_plan(
        project_root=resolved_project,
        config_dir=resolved_config,
        extra_paths=extra_paths or (),
        include_archive=include_archive,
        include_config_sources=include_config_sources,
        home_dir=home_dir,
        system_dir=system_dir,
    )
    if diagnostics is not None:
        diagnostics.extend(plan_diagnostics)

    for source in sources:
        discover_skills_from_root(
            source.root, source, index, diagnostics=diagnostics
        )
    index.finalize()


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
    output_path: Path | None = None,
) -> CollectionOutput:
    """Discover, filter, serialize, and optionally write the skill catalog."""
    index = SkillIndex()
    diagnostics: list[str] = []
    discover_all_skills(
        index,
        project_root=project_root,
        config_dir=config_dir,
        extra_paths=extra_paths,
        include_archive=include_archive,
        include_config_sources=include_config_sources,
        home_dir=home_dir,
        system_dir=system_dir,
        diagnostics=diagnostics,
    )
    skills = tuple(
        index.filter_by_classes(class_filters)
        if class_filters
        else index.resolve()
    )
    json_text = index.to_json(class_filters)
    if output_path is not None:
        atomic_write_text(output_path, f"{json_text}\n")
    return CollectionOutput(
        json_text=json_text,
        skills=skills,
        warnings=tuple(index.warnings),
        diagnostics=tuple(diagnostics),
    )


__all__ = [
    "collect_skills",
    "discover_all_skills",
    "discover_skills_from_root",
    "get_standard_search_roots",
]
