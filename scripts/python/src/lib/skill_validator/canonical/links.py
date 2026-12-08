"""LINK-001: realpath-contained relative linked file existence."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .diagnostics import Diagnostic
from .markdown import iter_link_targets, local_relative_path
from .scope import SkillWorkspace, read_text


@dataclass(frozen=True)
class LinkResolution:
    """Resolved state of one relative link target."""

    status: str
    path: Path | None


def resolve_link(source: Path, target: Path, root: Path) -> LinkResolution:
    """Resolve *target* from *source* and enforce workspace containment.

    Resolution uses real paths, so a symlink that leaves the workspace is
    reported as an escape rather than as an existing file.
    """
    try:
        candidate = (source.parent / target).resolve()
        root_path = root.resolve()
    except OSError:
        return LinkResolution("escaped", None)
    if not candidate.is_relative_to(root_path):
        return LinkResolution("escaped", candidate)
    if not candidate.is_file():
        return LinkResolution("missing", candidate)
    return LinkResolution("exists", candidate)


def check_link_closure(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Report every broken or escaping relative link in scoped documents.

    Both the entrypoint and the selected disclosure documents are checked.
    Exact non-Markdown targets are checked for existence. URI, absolute,
    home, image, fragment-only, and fenced targets are ignored.
    """
    diagnostics: list[Diagnostic] = []
    for document in workspace.documents:
        text = read_text(document, root=workspace.root)
        if text is None:
            diagnostics.append(
                Diagnostic(
                    "LINK-001",
                    "error",
                    "document could not be read",
                    workspace.display(document),
                )
            )
            continue
        for link in iter_link_targets(text):
            if link.is_image:
                continue
            target = local_relative_path(link.target)
            if target is None:
                continue
            resolution = resolve_link(document, target, workspace.root)
            if resolution.status == "escaped":
                message = (
                    f"link target escapes the skill workspace: {link.target}"
                )
            elif resolution.status == "missing":
                message = f"linked file does not exist: {link.target}"
            else:
                continue
            diagnostics.append(
                Diagnostic(
                    "LINK-001",
                    "error",
                    message,
                    workspace.display(document),
                    link.line,
                )
            )
    return diagnostics
