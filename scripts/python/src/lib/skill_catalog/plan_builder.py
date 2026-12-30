"""Search-plan accumulator and safe root-path resolution helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from lib.fs import FileReadError, resolve_path

from .errors import SearchRootError
from .models import PrecedenceKey, SkillSource

if TYPE_CHECKING:
    from pathlib import Path

    from .models import SourceScope, SourceTier

_SKILL_DIR_NAMES: Final[tuple[str, ...]] = ("skill", "skills")


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchPlan:
    """Deduplicated OpenCode V2 search roots and planning diagnostics.

    Attributes:
        sources: Search roots ordered from lowest to highest precedence.
        diagnostics: Non-fatal messages emitted while expanding config sources.
    """

    sources: tuple[SkillSource, ...]
    diagnostics: tuple[str, ...]


def resolve_plan_dir(path: Path, *, label: str) -> Path:
    """Resolve a root planning directory or raise SearchRootError on failure.

    Args:
        path: Directory path to canonicalize for planning.
        label: Human-readable directory role included in error messages.

    Returns:
        Canonical resolved directory path.

    Raises:
        SearchRootError: If resolution fails due to OS error or symlink cycle.
    """
    try:
        return resolve_path(path)
    except FileReadError as exc:
        raise SearchRootError(path, f"cannot resolve {label}: {exc.reason}") from exc


def _safe_root_key(root: Path) -> Path:
    # Deduplicate existing roots by realpath so symlink aliases collapse onto the
    # highest-precedence scope, while unresolvable symlink loops keep .absolute()
    # so they survive intact to fail closed in the scanner.
    try:
        return resolve_path(root)
    except FileReadError:
        return root.absolute()


class PlanBuilder:
    """Accumulates deduplicated SkillSource entries in V2 precedence order."""

    def __init__(self) -> None:
        """Initialize empty source list and deduplication index."""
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
        """Schedule a skill root, keeping the highest precedence on realpath collisions.

        Args:
            root: Candidate filesystem root (preserved without resolving symlinks).
            scope: Discovery scope classifying the root's tier.
            label: Short wire source label (`project`, `global`, `config`, `extra`).
            precedence: Total-order precedence key applied to skills from this root.
            origin: Diagnostic origin label identifying where the root came from.
            require_dir: When True, silently skip roots that are not directories.
        """
        if require_dir and not root.is_dir():
            return
        source = SkillSource(
            root=root,
            scope=scope,
            source_label=label,
            precedence=precedence,
            origin=origin,
        )
        key = _safe_root_key(root)
        existing = self._seen.get(key)
        if existing is not None:
            self._sources[existing] = max(
                self._sources[existing],
                source,
                key=lambda item: item.precedence,
            )
            return
        self._seen[key] = len(self._sources)
        self._sources.append(source)

    def add_pair(
        self,
        base: Path,
        *,
        scope: SourceScope,
        label: str,
        tier: SourceTier,
        depth: int,
        order_start: int,
        origin: str,
    ) -> None:
        """Schedule both `<base>/skill` and `<base>/skills` in ascending order.

        Args:
            base: Parent directory containing `skill/` and/or `skills/`.
            scope: Discovery scope classifying both roots.
            label: Short wire source label for both roots.
            tier: Discovery tier rank from `SourceTier`.
            depth: Directory ancestor depth (0 for global/system roots).
            order_start: Starting intra-tier tie-breaker offset.
            origin: Diagnostic origin label for both roots.
        """
        for offset, name in enumerate(_SKILL_DIR_NAMES):
            self.add(
                base / name,
                scope=scope,
                label=label,
                precedence=PrecedenceKey(tier, depth, order_start + offset),
                origin=origin,
            )

    def build(self) -> tuple[SkillSource, ...]:
        """Return deduplicated search roots sorted from lowest to highest precedence.

        Returns:
            Tuple of SkillSource descriptors ordered by `precedence`.
        """
        return tuple(sorted(self._sources, key=lambda item: item.precedence))
