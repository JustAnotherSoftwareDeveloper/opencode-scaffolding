"""LINK-001: realpath-contained relative linked file existence checks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, assert_never

from lib.fs import FileReadError, is_within, resolve_path
from lib.markdown import iter_link_targets, local_relative_path

from .diagnostics import Diagnostic, RuleId, Severity

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from .scope import SkillWorkspace


class LinkStatus(StrEnum):
    """Resolution outcome for one relative Markdown link target."""

    EXISTS = "exists"
    MISSING = "missing"
    ESCAPED = "escaped"


@dataclass(frozen=True, slots=True, kw_only=True)
class LinkResolution:
    """Resolved state of one relative link target within a skill workspace.

    Attributes:
        status: Classification indicating whether the target exists, is missing, or
            escapes the workspace root.
        path: Resolved target path when resolution succeeded, or None on OS/loop error.
    """

    status: LinkStatus
    path: Path | None


def resolve_link(source: Path, target: Path, root: Path) -> LinkResolution:
    """Resolve a relative link target from source and enforce root containment.

    Resolution uses real paths so symlinks leaving the skill workspace report as
    escaped rather than existing.

    Args:
        source: Document path containing the Markdown link.
        target: Decoded local relative target path.
        root: Enclosing skill workspace root boundary.

    Returns:
        LinkResolution with status `exists`, `missing`, or `escaped`.
    """
    try:
        resolved_root = resolve_path(root)
        candidate = resolve_path(source.parent / target)
    except FileReadError:
        return LinkResolution(status=LinkStatus.ESCAPED, path=None)
    if not is_within(candidate, resolved_root):
        return LinkResolution(status=LinkStatus.ESCAPED, path=candidate)
    if not candidate.is_file():
        return LinkResolution(status=LinkStatus.MISSING, path=candidate)
    return LinkResolution(status=LinkStatus.EXISTS, path=candidate)


def check_links(
    workspace: SkillWorkspace,
    *,
    link_resolver: Callable[[Path, Path, Path], LinkResolution] = resolve_link,
) -> list[Diagnostic]:
    """Report every broken or escaping relative link across scoped documents.

    Both the entrypoint and selected disclosure documents are checked. Exact
    non-Markdown local targets are checked for existence. URI, absolute, home,
    image, fragment-only, inline-code, and fenced targets are ignored.

    Args:
        workspace: Selected skill workspace to validate.
        link_resolver: Callable resolving one relative link target against the
            workspace root. Defaults to `resolve_link`.

    Returns:
        List of `LINK-001` error diagnostics.
    """
    diagnostics: list[Diagnostic] = []
    for document in workspace.documents:
        loaded = workspace.read_document(document)
        if loaded.text is None:
            diagnostics.append(
                Diagnostic(
                    rule=RuleId.LINK_001,
                    severity=Severity.ERROR,
                    message="document could not be read",
                    path=workspace.display(document),
                )
            )
            continue
        for link in iter_link_targets(loaded.text):
            if link.is_image:
                continue
            target = local_relative_path(link.target)
            if target is None:
                continue
            resolution = link_resolver(document, target, workspace.root)
            match resolution.status:
                case LinkStatus.EXISTS:
                    continue
                case LinkStatus.ESCAPED:
                    message = f"link target escapes the skill workspace: {link.target}"
                case LinkStatus.MISSING:
                    message = f"linked file does not exist: {link.target}"
                case _:
                    assert_never(resolution.status)
            diagnostics.append(
                Diagnostic(
                    rule=RuleId.LINK_001,
                    severity=Severity.ERROR,
                    message=message,
                    path=workspace.display(document),
                    line=link.line,
                )
            )
    return diagnostics


check_link_closure = check_links
