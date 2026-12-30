"""Fresh skill catalog discovery wrapper for deterministic plan-audit runs."""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING

from lib.skill_catalog import (
    CatalogDiscoveryError,
    SkillClass,
    collect_skills,
    serialize_skill,
)

from .manifest import sha256_json
from .models import COLLECTOR_COMMAND, CollectorResult

if TYPE_CHECKING:
    from pathlib import Path

    from .protocols import CatalogCollectProtocol


def run_fresh_collector(
    project_root: Path,
    *,
    config_dir: Path | None = None,
    home_dir: Path | None = None,
    system_dir: Path | None = None,
    collect_fn: CatalogCollectProtocol | None = None,
) -> CollectorResult:
    """Run in-process fresh skill catalog discovery for operation and doc skills.

    Args:
        project_root: Resolved workspace or project root directory.
        config_dir: Optional global OpenCode config directory override.
        home_dir: Optional user home directory override.
        system_dir: Optional system config directory override.
        collect_fn: Optional injectable discovery callable (defaults to
            `lib.skill_catalog.collect_skills`).

    Returns:
        Immutable CollectorResult with serialized items, typed Skill records,
        and canonical SHA-256 digest (or failure details when discovery fails).
    """
    active_collector: CatalogCollectProtocol = (
        collect_fn if collect_fn is not None else collect_skills
    )
    try:
        output = active_collector(
            project_root=project_root,
            config_dir=config_dir,
            home_dir=home_dir,
            system_dir=system_dir,
            class_filters=(SkillClass.OPERATION, SkillClass.DOCUMENTATION),
        )
    except (CatalogDiscoveryError, OSError) as exc:
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=(),
            digest="",
            stderr=str(exc),
            skills=(),
        )
    serialized = [serialize_skill(skill) for skill in output.skills]
    return CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=tuple(MappingProxyType(item) for item in serialized),
        digest=sha256_json(serialized),
        skills=output.skills,
    )
