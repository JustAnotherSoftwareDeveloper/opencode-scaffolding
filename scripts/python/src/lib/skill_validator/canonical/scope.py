"""Workspace scope selection for canonical skill validation.

The scope is one skill workspace: its entrypoint plus the applicable
nonexcluded workspace disclosure Markdown, including unlinked and nested
documents. No repository-wide walk selects local sources.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

EXCLUDED_DIRECTORIES = frozenset(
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
EXCLUDED_NAME_SUFFIXES = (".generated.md", ".template.md")


def is_markdown_file(path: Path) -> bool:
    """Return whether *path* carries a Markdown file suffix."""
    return path.suffix.lower() == ".md"


def is_excluded_path(path: Path, root: Path) -> bool:
    """Return whether *path* is an excluded or out-of-scope document.

    Templates, schemas, fixtures, generated files, assets, examples, and
    vendor internals are excluded from the disclosure scope. A live link to
    such a file still closes under LINK-001, but the file is not a route
    candidate.
    """
    try:
        relative = path.relative_to(root)
    except ValueError:
        return True
    if any(
        part.lower() in EXCLUDED_DIRECTORIES for part in relative.parts[:-1]
    ):
        return True
    name = relative.name.lower()
    return name.endswith(EXCLUDED_NAME_SUFFIXES)


def display_path(path: Path, root: Path) -> str:
    """Return *path* relative to *root* when it is contained, else absolute."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def read_text(path: Path, *, root: Path | None = None) -> str | None:
    """Read UTF-8 text from *path*, or return None when unavailable.

    When *root* is given, the real path must stay inside that boundary before
    any read occurs. This prevents a symlinked workspace path from reading a
    document outside its selected workspace.
    """
    try:
        resolved = path.resolve()
        boundary = root.resolve() if root is not None else None
    except OSError:
        return None
    if boundary is not None and not resolved.is_relative_to(boundary):
        return None
    try:
        return resolved.read_text(encoding="utf-8")
    except OSError:
        return None


@dataclass(frozen=True)
class SkillWorkspace:
    """One skill workspace and its selected Markdown documents."""

    root: Path
    entrypoint: Path
    documents: tuple[Path, ...]

    @property
    def disclosure_documents(self) -> tuple[Path, ...]:
        """Return selected documents other than the entrypoint."""
        return tuple(
            document
            for document in self.documents
            if document != self.entrypoint
        )

    def display(self, path: Path) -> str:
        """Return *path* relative to this workspace when possible."""
        return display_path(path, self.root)


def _select_documents(root: Path) -> tuple[Path, ...]:
    """Select nonexcluded Markdown documents under *root* deterministically."""
    selected: list[Path] = []
    seen: set[Path] = set()
    for candidate in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        if not resolved.is_file():
            continue
        if not is_markdown_file(resolved):
            continue
        if is_excluded_path(resolved, root):
            continue
        seen.add(resolved)
        selected.append(resolved)
    return tuple(selected)


def _workspace_root(value: Path) -> Path:
    """Return the nearest contained skill workspace root for a path."""
    if not value.is_file():
        return value
    for ancestor in (value.parent, *value.parent.parents):
        entrypoint = ancestor / "SKILL.md"
        if not entrypoint.is_file():
            continue
        try:
            if entrypoint.resolve().is_relative_to(ancestor.resolve()):
                return ancestor
        except OSError:
            continue
    return value.parent


def discover_workspace(target: str | Path) -> SkillWorkspace:
    """Select one skill workspace from a directory or file path.

    A directory selects itself. A file selects the nearest ancestor workspace
    that contains a contained ``SKILL.md``, so any selected document resolves
    the same skill. The entrypoint stays inside the selected workspace real
    path even when the lexical ``SKILL.md`` is an escaping symlink.
    """
    root = _workspace_root(Path(target)).resolve()
    lexical_entrypoint = root / "SKILL.md"
    try:
        resolved_entrypoint = lexical_entrypoint.resolve()
    except OSError:
        resolved_entrypoint = lexical_entrypoint
    entrypoint = (
        resolved_entrypoint
        if resolved_entrypoint.is_relative_to(root)
        else lexical_entrypoint
    )
    return SkillWorkspace(root, entrypoint, _select_documents(root))
