"""Skill workspace scope discovery with pruned walks and single-read caching.

Scope is strictly one skill workspace: its `SKILL.md` entrypoint plus applicable
non-excluded disclosure Markdown files (including unlinked and nested documents).
Every in-scope Markdown file is read at most once into memory during discovery.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from lib.fs import (
    FileBoundaryError,
    FileReadError,
    display_relative,
    is_within,
    read_utf8_text,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

EXCLUDED_DIRECTORIES: Final[frozenset[str]] = frozenset(
    {
        ".git",
        "__pycache__",
        "assets",
        "build",
        "dist",
        "examples",
        "fixtures",
        "generated",
        "node_modules",
        "schemas",
        "templates",
        "vendor",
    }
)
EXCLUDED_NAME_SUFFIXES: Final[tuple[str, ...]] = (
    ".generated.md",
    ".template.md",
)


def is_markdown_file(path: Path) -> bool:
    """Check whether a path carries a Markdown `.md` suffix case-insensitively.

    Args:
        path: Filesystem path to inspect.

    Returns:
        True when the path ends with `.md` (any casing), else False.
    """
    return path.suffix.lower() == ".md"


def is_excluded_path(path: Path, root: Path) -> bool:
    """Check whether a path falls outside disclosure scope or in an excluded subtree.

    Templates, schemas, fixtures, generated files, assets, examples, and vendor
    internals are excluded from disclosure scope. A live link to an excluded file
    still closes under `LINK-001`, but the file is never a disclosure route candidate.

    Args:
        path: Candidate document path to test.
        root: Enclosing skill workspace root directory.

    Returns:
        True when the path is outside root, under an excluded directory, or matches
        an excluded generated/template suffix.
    """
    try:
        relative = path.relative_to(root)
    except ValueError:
        return True
    if any(part.lower() in EXCLUDED_DIRECTORIES for part in relative.parts[:-1]):
        return True
    return relative.name.lower().endswith(EXCLUDED_NAME_SUFFIXES)


def _load_document(path: Path, *, root: Path) -> LoadedDocument:
    try:
        text = read_utf8_text(path, root=root)
    except (FileBoundaryError, FileReadError) as exc:
        return LoadedDocument(path=path, text=None, read_error=str(exc))
    return LoadedDocument(path=path, text=text)


def _empty_loaded_documents() -> Mapping[Path, LoadedDocument]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True, kw_only=True)
class LoadedDocument:
    """Single-read snapshot of one workspace Markdown document.

    Attributes:
        path: Document path inside the skill workspace.
        text: Decoded UTF-8 document text, or None if reading failed.
        read_error: Concise read failure reason when text is None, else None.
    """

    path: Path
    text: str | None
    read_error: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class SkillWorkspace:
    """One selected skill workspace, its Markdown documents, and loaded contents.

    Attributes:
        root: Resolved root directory of the skill workspace.
        entrypoint: Contained `SKILL.md` path (lexical when a symlink escapes root).
        documents: Deterministically sorted non-excluded Markdown document paths.
        loaded_documents: Read-only mapping of resolved document paths to their
            preloaded single-read snapshots.
        entrypoint_document: Preloaded single-read snapshot for the entrypoint.
    """

    root: Path
    entrypoint: Path
    documents: tuple[Path, ...]
    loaded_documents: Mapping[Path, LoadedDocument] = field(
        default_factory=_empty_loaded_documents
    )
    entrypoint_document: LoadedDocument | None = None

    def __post_init__(self) -> None:
        """Freeze the loaded document cache with a defensive read-only proxy."""
        object.__setattr__(
            self,
            "loaded_documents",
            MappingProxyType(dict(self.loaded_documents)),
        )

    @property
    def disclosure_documents(self) -> tuple[Path, ...]:
        """Selected Markdown documents excluding the workspace entrypoint."""
        return tuple(
            document for document in self.documents if document != self.entrypoint
        )

    def display(self, path: Path) -> str:
        """Format a path relative to this workspace root using POSIX separators.

        Args:
            path: Document or target path to format for diagnostics.

        Returns:
            Workspace-relative POSIX path when contained, else the full POSIX path.
        """
        # Prefer lexical relative display first so escaping entrypoint symlinks still
        # report as `SKILL.md` rather than an external target path.
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return display_relative(path, self.root)

    def read_document(self, path: Path) -> LoadedDocument:
        """Return the cached LoadedDocument for path, reading safely if uncached.

        Args:
            path: Workspace document path to retrieve.

        Returns:
            LoadedDocument containing decoded UTF-8 text or a recorded read error.
        """
        cached = self.loaded_documents.get(path)
        if cached is not None:
            return cached
        if path == self.entrypoint and self.entrypoint_document is not None:
            return self.entrypoint_document
        return _load_document(path, root=self.root)


def _select_and_load_documents(
    root: Path,
) -> tuple[tuple[Path, ...], dict[Path, LoadedDocument]]:
    if not root.is_dir():
        return (), {}
    discovered: list[Path] = []
    seen: set[Path] = set()
    for dirpath, dirnames, filenames in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        # Prune excluded trees in place so os.walk never traverses .git/node_modules.
        dirnames[:] = sorted(
            name for name in dirnames if name.lower() not in EXCLUDED_DIRECTORIES
        )
        current_dir = Path(dirpath)
        for filename in sorted(filenames):
            candidate = current_dir / filename
            try:
                resolved = candidate.resolve()
            except (OSError, RuntimeError):
                continue
            if resolved in seen:
                continue
            if not resolved.is_file():
                continue
            if not is_markdown_file(resolved):
                continue
            if is_excluded_path(resolved, root):
                continue
            seen.add(resolved)
            discovered.append(resolved)

    discovered.sort(key=lambda item: item.as_posix())
    loaded = {path: _load_document(path, root=root) for path in discovered}
    return tuple(discovered), loaded


def _workspace_root(value: Path) -> Path:
    if not value.is_file():
        return value
    for ancestor in (value.parent, *value.parent.parents):
        entrypoint = ancestor / "SKILL.md"
        if not entrypoint.is_file():
            continue
        if is_within(entrypoint, ancestor):
            return ancestor
    return value.parent


def discover_workspace(target: str | Path) -> SkillWorkspace:
    """Discover one skill workspace and load its scoped Markdown documents once.

    A directory selects itself. A file selects the nearest ancestor containing a
    contained `SKILL.md`, so every document inside a skill resolves the same root.
    Each in-scope Markdown file is read once into memory during discovery.

    Args:
        target: Skill directory path or a file path inside a skill workspace.

    Returns:
        Frozen SkillWorkspace with deterministically ordered paths and cached text.
    """
    root = _workspace_root(Path(target)).resolve()
    lexical_entrypoint = root / "SKILL.md"
    try:
        resolved_entrypoint = lexical_entrypoint.resolve()
    except (OSError, RuntimeError):
        resolved_entrypoint = lexical_entrypoint
    # Keep entrypoint anchored lexically inside root if SKILL.md is an escaping
    # symlink so downstream checks report it under the workspace without reading
    # outside files.
    entrypoint = (
        resolved_entrypoint
        if is_within(resolved_entrypoint, root)
        else lexical_entrypoint
    )
    documents, loaded_documents = _select_and_load_documents(root)
    entrypoint_document = loaded_documents.get(entrypoint)
    if entrypoint_document is None:
        entrypoint_document = _load_document(entrypoint, root=root)
    return SkillWorkspace(
        root=root,
        entrypoint=entrypoint,
        documents=documents,
        loaded_documents=loaded_documents,
        entrypoint_document=entrypoint_document,
    )
