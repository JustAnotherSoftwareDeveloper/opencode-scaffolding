"""Fail-closed discovery of OpenCode's winning skill inventory."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from lib.shared.files import atomic_write_text, is_within
from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

from .models import Skill, SkillIndex
from .parser import extract_frontmatter


class CatalogDiscoveryError(ValueError):
    """Raised when skill discovery encounters invalid or conflicting entries."""


@dataclass(frozen=True)
class CollectionOutput:
    """Result of one catalog collection run."""

    json_text: str
    skills: tuple[Skill, ...]
    warnings: tuple[str, ...]
    diagnostics: tuple[str, ...]


def _should_exclude_dir(dir_name: str) -> bool:
    return dir_name in ("node_modules", "__pycache__") or dir_name.startswith(
        (".", "_")
    )


def get_standard_search_roots(
    project_root: Path, config_dir: Path
) -> list[tuple[Path, str]]:
    """Return existing project and global skill roots in search order."""
    roots: list[tuple[Path, str]] = []
    candidates = [
        *(
            project_root / part / "skills"
            for part in (".opencode", ".claude", ".agents")
        ),
        config_dir / "skills",
        config_dir.parent / ".claude" / "skills",
        config_dir.parent / ".agents" / "skills",
    ]
    for position, root in enumerate(candidates):
        if root.is_dir():
            roots.append((root, "project" if position < 3 else "global"))
    return roots


def discover_skills_from_root(
    root: Path,
    source: str,
    index: SkillIndex,
    *,
    diagnostics: list[str] | None = None,
) -> None:
    """Collect every valid skill under *root*, aggregating all failures."""
    if source == "builtin":
        index.add_error("built-in skill sources are no longer supported")
        return
    if not root.exists():
        if diagnostics is not None:
            diagnostics.append(f"Warning: search root does not exist: {root}")
        return
    if not root.is_dir():
        index.add_error(f"search root is not a directory: {root}")
        return
    resolved_root = root.resolve()
    try:
        entries = sorted(resolved_root.iterdir(), key=lambda item: item.name)
    except OSError as exc:
        index.add_error(f"cannot read search root {resolved_root}: {exc}")
        return

    visited: set[Path] = set()
    for entry in entries:
        if _should_exclude_dir(entry.name) or (
            not entry.is_dir() and not entry.is_symlink()
        ):
            continue
        try:
            skill_dir = entry.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            index.add_error(f"cannot resolve {entry}: {exc}")
            continue
        if not is_within(skill_dir, resolved_root):
            index.add_error(f"skill path escapes search root: {entry}")
            continue
        if skill_dir in visited or not skill_dir.is_dir():
            continue
        visited.add(skill_dir)
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            if skill_file.is_symlink():
                index.add_error(
                    f"skill file is an invalid symlink: {skill_file}"
                )
            continue
        if not is_within(skill_file, resolved_root):
            index.add_error(f"skill file escapes search root: {skill_file}")
            continue
        try:
            frontmatter = extract_frontmatter(skill_file)
            if frontmatter is None:
                raise ValueError("missing frontmatter")
            metadata = normalize_skill_metadata(frontmatter)
        except (OSError, ValueError, SkillMetadataError, yaml.YAMLError) as exc:
            index.add_error(f"{skill_file}: invalid skill metadata: {exc}")
            continue
        optional = dict(metadata.optional)
        index.add(
            Skill(
                name=metadata.name,
                description=metadata.description,
                selection=metadata.selection,
                class_=metadata.skill_class,
                path=str(skill_file.resolve()),
                source=source,
                version=str(optional.pop("version", "")),
                license=str(optional.pop("license", "")),
                compatibility=str(optional.pop("compatibility", "")),
                metadata=optional.pop("metadata", {}),
                permission=str(optional.pop("permission", "")),
            )
        )


def _finalize(index: SkillIndex) -> None:
    """Validate equal-precedence collisions and ``supports`` references."""
    errors = index.errors
    for name, values in index.candidates.items():
        ranked = sorted(
            values,
            key=lambda item: index.source_priority(item.source, item.path),
            reverse=True,
        )
        if len(ranked) > 1 and index.source_priority(
            ranked[0].source, ranked[0].path
        ) == index.source_priority(ranked[1].source, ranked[1].path):
            errors.append(
                f"conflicting equal-precedence skills named {name!r}: "
                f"{ranked[0].path} and {ranked[1].path}"
            )
    winners = {skill.name: skill for skill in index.resolve()}
    for skill in winners.values():
        if skill.selection:
            for target in skill.selection.supports:
                if target not in winners:
                    errors.append(
                        f"skill {skill.name!r} supports unresolved skill "
                        f"{target!r}"
                    )
    if errors:
        raise CatalogDiscoveryError("; ".join(errors))


def discover_all_skills(
    index: SkillIndex,
    *,
    project_root: Path | None = None,
    config_dir: Path | None = None,
    extra_paths: list[Path] | None = None,
    include_archive: bool = False,
    diagnostics: list[str] | None = None,
) -> None:
    """Discover, validate, and finalize the complete skill inventory."""
    resolved_project = project_root or Path.cwd()
    resolved_config = config_dir or Path.home() / ".config" / "opencode"
    for root, source in get_standard_search_roots(
        resolved_project, resolved_config
    ):
        discover_skills_from_root(root, source, index, diagnostics=diagnostics)
    for root in extra_paths or []:
        discover_skills_from_root(
            Path(root), "extra", index, diagnostics=diagnostics
        )
    if include_archive:
        archive_roots = [
            *(
                resolved_project / part / "archive" / "skills"
                for part in (".opencode", ".claude", ".agents")
            ),
            resolved_config / "archive" / "skills",
            resolved_config.parent / ".claude" / "archive" / "skills",
            resolved_config.parent / ".agents" / "archive" / "skills",
        ]
        for root in archive_roots:
            if root.is_dir():
                discover_skills_from_root(
                    root, "archive", index, diagnostics=diagnostics
                )
    _finalize(index)


def collect_skills(
    *,
    project_root: Path | None = None,
    config_dir: Path | None = None,
    extra_paths: list[Path] | None = None,
    include_archive: bool = False,
    class_filters: tuple[str, ...] = (),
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
