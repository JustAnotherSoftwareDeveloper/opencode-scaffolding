"""OpenCode V2 search-root planning and ancestor enumeration."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from .config_sources import discover_config_skill_sources
from .models import PrecedenceKey, SourceScope, SourceTier
from .plan_builder import PlanBuilder, SearchPlan, resolve_plan_dir

if TYPE_CHECKING:
    from collections.abc import Sequence

_COMPAT_SPECS = (
    (
        ".claude",
        SourceTier.CLAUDE,
        SourceScope.CLAUDE_GLOBAL,
        SourceScope.CLAUDE_PROJECT,
    ),
    (
        ".agents",
        SourceTier.AGENTS,
        SourceScope.AGENTS_GLOBAL,
        SourceScope.AGENTS_PROJECT,
    ),
)


def default_system_config_dir(platform: str | None = None) -> Path:
    """Return the platform-native OpenCode system configuration directory.

    Args:
        platform: Optional `sys.platform` override for testing or cross-platform use.

    Returns:
        Platform-native OpenCode system configuration path.
    """
    target = platform or sys.platform
    if target == "darwin":
        return Path("/Library/Application Support/opencode")
    if target == "win32":
        return Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "opencode"
    return Path("/etc/opencode")


def _ancestors_from_resolved(resolved: Path) -> tuple[Path, ...]:
    return tuple(reversed((resolved, *resolved.parents)))


def iter_ancestors_farthest_first(project_root: Path) -> tuple[Path, ...]:
    """Return resolved ancestors from filesystem root down to project_root.

    Propagates SearchRootError if project_root cannot be resolved due to OS error
    or symlink cycle.

    Args:
        project_root: Project directory whose ancestor chain should be enumerated.

    Returns:
        Tuple of resolved Paths ordered from filesystem root to project_root.
    """
    resolved = resolve_plan_dir(project_root, label="project root")
    return _ancestors_from_resolved(resolved)


def _add_archive_sources(
    plan: PlanBuilder,
    *,
    home: Path,
    cfg: Path,
    proj: Path,
) -> None:
    archive_dirs = (
        home / ".claude" / "archive" / "skills",
        home / ".agents" / "archive" / "skills",
        cfg / "archive" / "skills",
        proj / ".claude" / "archive" / "skills",
        proj / ".agents" / "archive" / "skills",
        proj / ".opencode" / "archive" / "skills",
    )
    for order, directory in enumerate(archive_dirs):
        plan.add(
            directory,
            scope=SourceScope.ARCHIVE,
            label="archive",
            precedence=PrecedenceKey(SourceTier.ARCHIVE, 0, order),
            origin="archive",
        )


def _add_compat_sources(
    plan: PlanBuilder,
    *,
    home: Path,
    ancestors: tuple[Path, ...],
) -> None:
    for folder, tier, global_scope, project_scope in _COMPAT_SPECS:
        plan.add(
            home / folder / "skills",
            scope=global_scope,
            label="global",
            precedence=PrecedenceKey(tier, 0, 0),
            origin=f"global:{folder}",
        )
        for depth, ancestor in enumerate(ancestors, start=1):
            if ancestor != home:
                plan.add(
                    ancestor / folder / "skills",
                    scope=project_scope,
                    label="project",
                    precedence=PrecedenceKey(tier, depth, 0),
                    origin=f"project:{folder}",
                )


def _add_opencode_sources(
    plan: PlanBuilder,
    *,
    system: Path,
    cfg: Path,
    ancestors: tuple[Path, ...],
) -> None:
    plan.add_pair(
        system,
        scope=SourceScope.SYSTEM,
        label="system",
        tier=SourceTier.SYSTEM_AND_GLOBAL,
        depth=0,
        order_start=0,
        origin="system",
    )
    # SYSTEM uses orders 0 (skill/) and 1 (skills/) in SYSTEM_AND_GLOBAL, so
    # OPENCODE_GLOBAL starts at order 2 to strictly outrank system roots.
    plan.add_pair(
        cfg,
        scope=SourceScope.OPENCODE_GLOBAL,
        label="global",
        tier=SourceTier.SYSTEM_AND_GLOBAL,
        depth=0,
        order_start=2,
        origin="global:opencode",
    )
    for depth, ancestor in enumerate(ancestors, start=1):
        plan.add_pair(
            ancestor / ".opencode",
            scope=SourceScope.OPENCODE_PROJECT,
            label="project",
            tier=SourceTier.PROJECT_OPENCODE,
            depth=depth,
            order_start=0,
            origin="project:.opencode",
        )


def build_search_plan(
    *,
    project_root: Path,
    config_dir: Path,
    extra_paths: Sequence[Path] = (),
    include_archive: bool = False,
    include_config_sources: bool = True,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> SearchPlan:
    """Build the deduplicated OpenCode V2 skill discovery search plan.

    Propagates SearchRootError if project_root, config_dir, or home_dir cannot be
    resolved, and ConfigSourceError if an included OpenCode config file is
    unreadable or invalid.

    Args:
        project_root: Project root directory to search upward from.
        config_dir: Global OpenCode configuration directory.
        extra_paths: Additional CLI-supplied scan roots in ascending precedence order.
        include_archive: Whether to include `archive/skills` directories.
        include_config_sources: Whether to read `opencode.json(c)` skill sources.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.

    Returns:
        SearchPlan containing precedence-sorted SkillSource roots and diagnostics.
    """
    proj = resolve_plan_dir(project_root, label="project root")
    cfg = resolve_plan_dir(config_dir, label="config directory")
    home = resolve_plan_dir(home_dir or Path.home(), label="home directory")
    system = default_system_config_dir() if system_dir is None else system_dir
    ancestors = _ancestors_from_resolved(proj)

    plan = PlanBuilder()
    diagnostics: list[str] = []

    if include_archive:
        _add_archive_sources(plan, home=home, cfg=cfg, proj=proj)

    _add_compat_sources(plan, home=home, ancestors=ancestors)
    _add_opencode_sources(plan, system=system, cfg=cfg, ancestors=ancestors)

    if include_config_sources:
        discovery = discover_config_skill_sources(
            project_root=proj,
            config_dir=cfg,
            ancestors=ancestors,
            system_dir=system,
            home_dir=home,
        )
        diagnostics.extend(discovery.diagnostics)
        for order, entry in enumerate(discovery.sources):
            plan.add(
                entry.path,
                scope=SourceScope.CONFIG,
                label="config",
                precedence=PrecedenceKey(SourceTier.CONFIG, 0, order),
                origin=entry.origin,
                require_dir=False,
            )

    # Assign sequential order indices so later --extra-paths entries cleanly override
    # earlier ones rather than colliding at equal precedence.
    for order, extra_root in enumerate(extra_paths):
        plan.add(
            Path(extra_root),
            scope=SourceScope.EXTRA,
            label="extra",
            precedence=PrecedenceKey(SourceTier.EXTRA, 0, order),
            origin="cli:--extra-paths",
            require_dir=False,
        )

    return SearchPlan(sources=plan.build(), diagnostics=tuple(diagnostics))


def get_standard_search_roots(
    project_root: Path,
    config_dir: Path,
    *,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> list[tuple[Path, str]]:
    """Return existing standard skill roots in OpenCode V2 precedence order.

    Args:
        project_root: Project root directory to search upward from.
        config_dir: Global OpenCode configuration directory.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.

    Returns:
        List of `(root_path, source_label)` pairs ordered lowest to highest precedence.
    """
    plan = build_search_plan(
        project_root=project_root,
        config_dir=config_dir,
        include_config_sources=False,
        home_dir=home_dir,
        system_dir=system_dir,
    )
    return [(source.root, source.source_label) for source in plan.sources]
