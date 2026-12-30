"""Bounded recursive OpenCode V2 filesystem scanner with symlink safety."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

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


def _resolve_entry_target(entry: Path) -> tuple[Path | None, SearchRootError | None]:
    try:
        return entry.resolve(strict=True), None
    except (OSError, RuntimeError) as exc:
        return None, SearchRootError(entry, f"cannot resolve path: {exc}")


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
        name = child.name
        if name.startswith(".") or name in _EXCLUDED_DIR_NAMES:
            continue

        target, resolve_error = _resolve_entry_target(child)
        if resolve_error is not None or target is None:
            if resolve_error is not None:
                errors.append(resolve_error)
            continue

        if target.is_file():
            if depth == 0 and name.endswith(".md") and name != "SKILL.md":
                entries.append(
                    DiscoveredSkillFile(
                        skill_id=child.stem,
                        path=target,
                        logical_path=child,
                        skill_format=SkillFormat.STANDALONE,
                    )
                )
            continue

        if not target.is_dir():
            continue

        next_depth = depth + 1
        if target in active_realpaths:
            errors.append(
                SearchRootError(child, f"symlink cycle detected pointing to {target}")
            )
            continue

        skill_md = child / "SKILL.md"
        # Check is_symlink() alongside exists() because exists() returns False for
        # broken symlinks, which must fail closed instead of being silently ignored.
        if skill_md.is_symlink() or skill_md.exists():
            resolved_md, md_error = _resolve_entry_target(skill_md)
            if md_error is not None or resolved_md is None:
                if md_error is not None:
                    errors.append(md_error)
                continue
            if not resolved_md.is_file():
                errors.append(
                    SearchRootError(skill_md, "SKILL.md is not a regular file")
                )
                continue
            entries.append(
                DiscoveredSkillFile(
                    skill_id=name,
                    path=resolved_md,
                    logical_path=skill_md,
                    skill_format=SkillFormat.DIRECTORY,
                )
            )
            continue

        if next_depth < MAX_NESTING_DEPTH:
            nested = _scan_directory(
                child,
                depth=next_depth,
                active_realpaths=active_realpaths | {target},
            )
            entries.extend(nested.entries)
            errors.extend(nested.errors)
            diagnostics.extend(nested.diagnostics)
        else:
            diagnostics.append(
                f"Skipped nested directory at max depth ({MAX_NESTING_DEPTH}): {child}"
            )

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

    if source.root.is_symlink() and not source.root.exists():
        return ScanResult(
            entries=(),
            errors=(SearchRootError(source.root, "search root is a broken symlink"),),
            diagnostics=(),
        )

    if not source.root.exists():
        return ScanResult(
            entries=(),
            errors=(),
            diagnostics=(f"Warning: search root does not exist: {source.root}",),
        )

    if not source.root.is_dir():
        return ScanResult(
            entries=(),
            errors=(SearchRootError(source.root, "search root is not a directory"),),
            diagnostics=(),
        )

    resolved_root, resolve_error = _resolve_entry_target(source.root)
    if resolve_error is not None or resolved_root is None:
        return ScanResult(
            entries=(),
            errors=(resolve_error,) if resolve_error is not None else (),
            diagnostics=(),
        )

    # Walk starting from un-resolved source.root so logical_path preserves symlinked
    # root prefixes, while seeding active_realpaths with resolved_root for cycle safety.
    return _scan_directory(
        source.root,
        depth=0,
        active_realpaths=frozenset({resolved_root}),
    )
