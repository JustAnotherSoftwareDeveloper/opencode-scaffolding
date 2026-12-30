"""Bounded recursive OpenCode V2 filesystem scanner with symlink safety."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from lib.fs import FileReadError, resolve_path

from .errors import SearchRootError
from .models import DiscoveredSkillFile, SkillFormat

if TYPE_CHECKING:
    from pathlib import Path

    from .errors import CatalogDiscoveryError
    from .models import SkillSource

MAX_NESTING_DEPTH: Final[int] = 6
_EXCLUDED_DIR_NAMES: Final[frozenset[str]] = frozenset({"node_modules", "__pycache__"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ScanResult:
    """Immutable outcome of scanning one SkillSource root.

    Attributes:
        entries: Discovered skill files in deterministic traversal order.
        errors: Fail-closed traversal or symlink errors encountered during scanning.
        diagnostics: Non-fatal warnings such as missing roots or depth truncation.
    """

    entries: tuple[DiscoveredSkillFile, ...]
    errors: tuple[CatalogDiscoveryError, ...]
    diagnostics: tuple[str, ...]


def _resolve_entry_target(entry: Path) -> Path:
    try:
        resolved = resolve_path(entry)
    except FileReadError as exc:
        raise SearchRootError(entry, f"cannot resolve path: {exc.reason}") from exc
    if not resolved.exists():
        raise SearchRootError(
            entry,
            f"cannot resolve path: target does not exist: {resolved}",
        )
    return resolved


def _scan_skill_dir(child: Path, name: str) -> DiscoveredSkillFile:
    skill_md = child / "SKILL.md"
    resolved_md = _resolve_entry_target(skill_md)
    if not resolved_md.is_file():
        raise SearchRootError(skill_md, "SKILL.md is not a regular file")
    return DiscoveredSkillFile(
        skill_id=name,
        path=resolved_md,
        logical_path=skill_md,
        skill_format=SkillFormat.DIRECTORY,
    )


def _scan_child(
    child: Path,
    *,
    depth: int,
    active_realpaths: frozenset[Path],
) -> ScanResult:
    name = child.name
    try:
        target = _resolve_entry_target(child)
    except SearchRootError as exc:
        return ScanResult(entries=(), errors=(exc,), diagnostics=())

    if target.is_file():
        if depth == 0 and name.endswith(".md") and name != "SKILL.md":
            entry = DiscoveredSkillFile(
                skill_id=child.stem,
                path=target,
                logical_path=child,
                skill_format=SkillFormat.STANDALONE,
            )
            return ScanResult(entries=(entry,), errors=(), diagnostics=())
        return ScanResult(entries=(), errors=(), diagnostics=())

    if not target.is_dir():
        return ScanResult(entries=(), errors=(), diagnostics=())

    if target in active_realpaths:
        return ScanResult(
            entries=(),
            errors=(
                SearchRootError(child, f"symlink cycle detected pointing to {target}"),
            ),
            diagnostics=(),
        )

    skill_md = child / "SKILL.md"
    # Check is_symlink() alongside exists() because exists() returns False for
    # broken symlinks, which must fail closed instead of being silently ignored.
    if skill_md.is_symlink() or skill_md.exists():
        try:
            entry = _scan_skill_dir(child, name)
        except SearchRootError as exc:
            return ScanResult(entries=(), errors=(exc,), diagnostics=())
        return ScanResult(entries=(entry,), errors=(), diagnostics=())

    if depth + 1 < MAX_NESTING_DEPTH:
        return _scan_directory(
            child,
            depth=depth + 1,
            active_realpaths=active_realpaths | {target},
        )
    return ScanResult(
        entries=(),
        errors=(),
        diagnostics=(
            f"Skipped nested directory at max depth ({MAX_NESTING_DEPTH}): {child}",
        ),
    )


def _scan_directory(
    directory: Path,
    *,
    depth: int,
    active_realpaths: frozenset[Path],
) -> ScanResult:
    try:
        children = sorted(directory.iterdir(), key=lambda item: item.name)
    except OSError as exc:
        return ScanResult(
            entries=(),
            errors=(SearchRootError(directory, f"cannot read search root: {exc}"),),
            diagnostics=(),
        )

    entries: list[DiscoveredSkillFile] = []
    errors: list[CatalogDiscoveryError] = []
    diagnostics: list[str] = []

    for child in children:
        if child.name.startswith(".") or child.name in _EXCLUDED_DIR_NAMES:
            continue
        child_result = _scan_child(
            child,
            depth=depth,
            active_realpaths=active_realpaths,
        )
        entries.extend(child_result.entries)
        errors.extend(child_result.errors)
        diagnostics.extend(child_result.diagnostics)

    return ScanResult(
        entries=tuple(entries),
        errors=tuple(errors),
        diagnostics=tuple(diagnostics),
    )


def scan_skill_root(source: SkillSource) -> ScanResult:
    """Scan a SkillSource root according to OpenCode V2 directory and symlink rules.

    Args:
        source: Planned filesystem root descriptor to scan.

    Returns:
        Immutable ScanResult containing discovered entries, errors, and diagnostics.
    """
    if source.source_label == "builtin":
        return ScanResult(
            entries=(),
            errors=(
                SearchRootError(
                    source.root,
                    "built-in skill sources are no longer supported",
                ),
            ),
            diagnostics=(),
        )

    try:
        resolved_root = resolve_path(source.root)
    except FileReadError as exc:
        return ScanResult(
            entries=(),
            errors=(
                SearchRootError(source.root, f"cannot resolve path: {exc.reason}"),
            ),
            diagnostics=(),
        )

    if source.root.is_symlink() and not resolved_root.exists():
        return ScanResult(
            entries=(),
            errors=(SearchRootError(source.root, "search root is a broken symlink"),),
            diagnostics=(),
        )

    if not resolved_root.exists():
        return ScanResult(
            entries=(),
            errors=(),
            diagnostics=(f"Warning: search root does not exist: {source.root}",),
        )

    if not resolved_root.is_dir():
        return ScanResult(
            entries=(),
            errors=(SearchRootError(source.root, "search root is not a directory"),),
            diagnostics=(),
        )

    # Walk starting from un-resolved source.root so logical_path preserves symlinked
    # root prefixes, while seeding active_realpaths with resolved_root for cycle safety.
    return _scan_directory(
        source.root,
        depth=0,
        active_realpaths=frozenset({resolved_root}),
    )
