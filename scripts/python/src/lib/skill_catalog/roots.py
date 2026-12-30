"""OpenCode V2 search-root planning and ancestor enumeration."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from pathlib import Path

from .config_sources import discover_config_skill_sources
from .models import (
    TIER_AGENTS,
    TIER_ARCHIVE,
    TIER_CLAUDE,
    TIER_CONFIG,
    TIER_EXTRA,
    TIER_PROJECT_OPENCODE,
    TIER_SYSTEM_AND_GLOBAL,
    PrecedenceKey,
    SkillSource,
    SourceScope,
)

_SKILL_DIR_NAMES: tuple[str, ...] = ("skill", "skills")


def default_system_config_dir(platform: str | None = None) -> Path:
    """Return the platform-native OpenCode system configuration directory."""
    target = platform or sys.platform
    if target == "darwin":
        return Path("/Library/Application Support/opencode")
    if target == "win32":
        return Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / (
            "opencode"
        )
    return Path("/etc/opencode")


def iter_ancestors_farthest_first(project_root: Path) -> tuple[Path, ...]:
    """Return resolved ancestors from filesystem root down to *project_root*."""
    resolved = project_root.resolve()
    return tuple(reversed((resolved, *resolved.parents)))


class _PlanBuilder:
    """Accumulates deduplicated SkillSource entries in V2 precedence order."""

    def __init__(self) -> None:
        self._sources: list[SkillSource] = []
        self._seen: dict[Path, int] = {}

    def add(
        self,
        root: Path,
        *,
        scope: SourceScope,
        label: str,
        precedence: PrecedenceKey,
        origin: str,
        require_dir: bool = True,
    ) -> None:
        if require_dir and not root.is_dir():
            return
        source = SkillSource(
            root=root,
            scope=scope,
            source_label=label,
            precedence=precedence,
            origin=origin,
        )
        key = root.resolve() if root.exists() else root.absolute()
        existing = self._seen.get(key)
        if existing is not None:
            if source.precedence > self._sources[existing].precedence:
                self._sources[existing] = source
            return
        self._seen[key] = len(self._sources)
        self._sources.append(source)

    def add_pair(
        self,
        base: Path,
        *,
        scope: SourceScope,
        label: str,
        tier: int,
        depth: int,
        order_start: int,
        origin: str,
    ) -> None:
        for offset, name in enumerate(_SKILL_DIR_NAMES):
            self.add(
                base / name,
                scope=scope,
                label=label,
                precedence=PrecedenceKey(tier, depth, order_start + offset),
                origin=origin,
            )

    def build(self) -> tuple[SkillSource, ...]:
        return tuple(sorted(self._sources, key=lambda item: item.precedence))


def build_search_plan(
    *,
    project_root: Path,
    config_dir: Path,
    extra_paths: Sequence[Path] = (),
    include_archive: bool = False,
    include_config_sources: bool = True,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> tuple[tuple[SkillSource, ...], tuple[str, ...]]:
    """Build the deduplicated OpenCode V2 skill discovery search plan."""
    proj = project_root.resolve()
    cfg = config_dir.resolve()
    home = (home_dir or Path.home()).resolve()
    system = default_system_config_dir() if system_dir is None else system_dir
    ancestors = iter_ancestors_farthest_first(proj)

    plan = _PlanBuilder()
    diagnostics: list[str] = []

    if include_archive:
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
                precedence=PrecedenceKey(TIER_ARCHIVE, 0, order),
                origin="archive",
            )

    compat_specs = (
        (
            ".claude",
            TIER_CLAUDE,
            SourceScope.CLAUDE_GLOBAL,
            SourceScope.CLAUDE_PROJECT,
        ),
        (
            ".agents",
            TIER_AGENTS,
            SourceScope.AGENTS_GLOBAL,
            SourceScope.AGENTS_PROJECT,
        ),
    )
    for folder, tier, g_scope, p_scope in compat_specs:
        plan.add(
            home / folder / "skills",
            scope=g_scope,
            label="global",
            precedence=PrecedenceKey(tier, 0, 0),
            origin=f"global:{folder}",
        )
        for depth, ancestor in enumerate(ancestors, start=1):
            if ancestor != home:
                plan.add(
                    ancestor / folder / "skills",
                    scope=p_scope,
                    label="project",
                    precedence=PrecedenceKey(tier, depth, 0),
                    origin=f"project:{folder}",
                )

    plan.add_pair(
        system,
        scope=SourceScope.SYSTEM,
        label="system",
        tier=TIER_SYSTEM_AND_GLOBAL,
        depth=0,
        order_start=0,
        origin="system",
    )
    plan.add_pair(
        cfg,
        scope=SourceScope.OPENCODE_GLOBAL,
        label="global",
        tier=TIER_SYSTEM_AND_GLOBAL,
        depth=0,
        order_start=2,
        origin="global:opencode",
    )
    for depth, ancestor in enumerate(ancestors, start=1):
        plan.add_pair(
            ancestor / ".opencode",
            scope=SourceScope.OPENCODE_PROJECT,
            label="project",
            tier=TIER_PROJECT_OPENCODE,
            depth=depth,
            order_start=0,
            origin="project:.opencode",
        )

    if include_config_sources:
        cfg_entries, cfg_diags = discover_config_skill_sources(
            project_root=proj,
            config_dir=cfg,
            ancestors=ancestors,
            system_dir=system,
            home_dir=home,
        )
        diagnostics.extend(cfg_diags)
        for order, (cfg_root, origin) in enumerate(cfg_entries):
            plan.add(
                cfg_root,
                scope=SourceScope.CONFIG,
                label="config",
                precedence=PrecedenceKey(TIER_CONFIG, 0, order),
                origin=origin,
                require_dir=False,
            )

    for extra_root in extra_paths:
        plan.add(
            Path(extra_root),
            scope=SourceScope.EXTRA,
            label="extra",
            precedence=PrecedenceKey(TIER_EXTRA, 0, 0),
            origin="cli:--extra-paths",
            require_dir=False,
        )

    return plan.build(), tuple(diagnostics)


def get_standard_search_roots(
    project_root: Path,
    config_dir: Path,
    *,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
) -> list[tuple[Path, str]]:
    """Return existing standard skill roots in OpenCode V2 precedence order."""
    sources, _ = build_search_plan(
        project_root=project_root,
        config_dir=config_dir,
        include_config_sources=False,
        home_dir=home_dir,
        system_dir=system_dir,
    )
    return [(source.root, source.source_label) for source in sources]
