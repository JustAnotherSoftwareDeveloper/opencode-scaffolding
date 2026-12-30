"""Bounded recursive OpenCode V2 filesystem scanner with symlink safety."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import CatalogDiscoveryError, SearchRootError
from .models import DiscoveredSkillFile, SkillFormat, SkillSource

MAX_NESTING_DEPTH = 6
_EXCLUDED_DIR_NAMES = frozenset({"node_modules", "__pycache__"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ScanResult:
    """Outcome of scanning one :class:`SkillSource` root."""

    entries: tuple[DiscoveredSkillFile, ...]
    errors: tuple[CatalogDiscoveryError, ...]
    diagnostics: tuple[str, ...]


def _resolve_entry_target(
    entry: Path, errors: list[CatalogDiscoveryError]
) -> Path | None:
    """Resolve *entry*, recording broken symlinks as SearchRootError."""
    try:
        return entry.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        errors.append(SearchRootError(entry, f"cannot resolve path: {exc}"))
        return None


def _scan_directory(
    directory: Path,
    *,
    depth: int,
    active_realpaths: frozenset[Path],
    entries: list[DiscoveredSkillFile],
    errors: list[CatalogDiscoveryError],
) -> None:
    """Recursively scan *directory* up to :data:`MAX_NESTING_DEPTH` levels."""
    try:
        children = sorted(directory.iterdir(), key=lambda item: item.name)
    except OSError as exc:
        errors.append(
            SearchRootError(directory, f"cannot read search root: {exc}")
        )
        return

    for child in children:
        name = child.name
        if name.startswith(".") or name in _EXCLUDED_DIR_NAMES:
            continue

        target = _resolve_entry_target(child, errors)
        if target is None:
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
        elif target.is_dir():
            next_depth = depth + 1
            if target in active_realpaths:
                errors.append(
                    SearchRootError(
                        child, f"symlink cycle detected pointing to {target}"
                    )
                )
                continue

            skill_md = child / "SKILL.md"
            if skill_md.is_symlink() or skill_md.exists():
                resolved_md = _resolve_entry_target(skill_md, errors)
                if resolved_md is None:
                    continue
                if not resolved_md.is_file():
                    errors.append(
                        SearchRootError(
                            skill_md, "SKILL.md is not a regular file"
                        )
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
                _scan_directory(
                    child,
                    depth=next_depth,
                    active_realpaths=active_realpaths | {target},
                    entries=entries,
                    errors=errors,
                )


def scan_skill_root(source: SkillSource) -> ScanResult:
    """Scan *source* according to OpenCode V2 directory and symlink rules."""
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
            errors=(
                SearchRootError(source.root, "search root is a broken symlink"),
            ),
            diagnostics=(),
        )

    if not source.root.exists():
        return ScanResult(
            entries=(),
            errors=(),
            diagnostics=(
                f"Warning: search root does not exist: {source.root}",
            ),
        )

    if not source.root.is_dir():
        return ScanResult(
            entries=(),
            errors=(
                SearchRootError(source.root, "search root is not a directory"),
            ),
            diagnostics=(),
        )

    resolved_root = source.root.resolve(strict=True)
    entries: list[DiscoveredSkillFile] = []
    errors: list[CatalogDiscoveryError] = []
    _scan_directory(
        resolved_root,
        depth=0,
        active_realpaths=frozenset({resolved_root}),
        entries=entries,
        errors=errors,
    )
    return ScanResult(
        entries=tuple(entries), errors=tuple(errors), diagnostics=()
    )
