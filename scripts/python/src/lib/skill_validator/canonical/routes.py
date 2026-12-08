"""ROUTE-001: progressive-disclosure route witnesses.

Route evidence is deliberately separate from LINK-001 closure. A route is a
direct ``SKILL.md`` to detail document edge or two live local permitted
document edges ``SKILL.md`` to index to detail. Only live link usages create a
hard witness; bare definitions, image-only uses, and soft legacy inline-path
mentions do not. Self, backlink, and cycle edges are not shortcuts, and a
linked stub cannot prove a second hop.

The check is static and has no historical baseline, so historic route deletion
cannot be proven without an explicit invocation-scoped required-detail input.
It is not runtime loader or anchor proof. Unrouted candidates are advisory
warnings; a hard error applies only to an explicitly required detail.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .diagnostics import Diagnostic, Severity
from .links import resolve_link
from .markdown import (
    iter_inline_code,
    iter_route_links,
    local_relative_path,
)
from .references import iter_canonical_references
from .scope import (
    SkillWorkspace,
    is_excluded_path,
    is_markdown_file,
    read_text,
)


@dataclass(frozen=True)
class RouteEvidence:
    """Observed hard route witnesses, soft evidence, and candidates."""

    direct: tuple[Path, ...]
    indexed: tuple[Path, ...]
    candidates: tuple[Path, ...]
    soft_references: tuple[str, ...]
    soft_direct: tuple[Path, ...] = ()


def _permitted_edge(
    workspace: SkillWorkspace, source: Path, raw_target: str
) -> Path | None:
    """Return a live local permitted Markdown edge target, or None."""
    target = local_relative_path(raw_target)
    if target is None:
        return None
    resolution = resolve_link(source, target, workspace.root)
    if resolution.status != "exists" or resolution.path is None:
        return None
    resolved = resolution.path
    if resolved == source.resolve():
        return None
    if not is_markdown_file(resolved):
        return None
    if is_excluded_path(resolved, workspace.root):
        return None
    return resolved


def _document_edges(workspace: SkillWorkspace, document: Path) -> set[Path]:
    """Return live permitted Markdown link-usage edges from *document*.

    Bare reference definitions are declaration-only for this purpose; only
    inline links and live text reference-style usages are route edges.
    """
    text = read_text(document, root=workspace.root)
    if text is None:
        return set()
    edges: set[Path] = set()
    for link in iter_route_links(text):
        target = _permitted_edge(workspace, document, link.target)
        if target is not None:
            edges.add(target)
    return edges


def _inline_edges(
    workspace: SkillWorkspace, document: Path, text: str
) -> set[Path]:
    """Return soft legacy resolving entrypoint inline-path evidence."""
    edges: set[Path] = set()
    for span in iter_inline_code(text):
        content = span.text.strip()
        if not content or content.count("->") != 0:
            continue
        target = _permitted_edge(workspace, document, content)
        if target is not None:
            edges.add(target)
    return edges


def _sorted_paths(values: set[Path]) -> tuple[Path, ...]:
    """Return paths in deterministic string order."""
    return tuple(sorted(values, key=lambda item: item.as_posix()))


def analyze_routes(workspace: SkillWorkspace) -> RouteEvidence:
    """Collect hard link witnesses, soft evidence, and advisory candidates.

    Only live local Markdown link usages create hard route witnesses. Legacy
    entrypoint inline paths and canonical skill arrow spans remain soft
    compatibility evidence and never satisfy a required detail.
    """
    entrypoint = workspace.entrypoint
    text = read_text(entrypoint, root=workspace.root)
    direct: set[Path] = set()
    soft_direct: set[Path] = set()
    soft_references: tuple[str, ...] = ()
    if text is not None:
        direct |= _document_edges(workspace, entrypoint)
        soft_direct |= _inline_edges(workspace, entrypoint, text)
        soft_references = tuple(
            reference.destination
            for reference in iter_canonical_references(text)
        )
    indexed: set[Path] = set()
    for index in direct:
        for target in _document_edges(workspace, index):
            if target != entrypoint:
                indexed.add(target)
    reachable = direct | indexed
    candidates = {
        document
        for document in workspace.disclosure_documents
        if document not in reachable
        if document != entrypoint
    }
    return RouteEvidence(
        direct=_sorted_paths(direct),
        indexed=_sorted_paths(indexed),
        candidates=_sorted_paths(candidates),
        soft_references=soft_references,
        soft_direct=_sorted_paths(soft_direct),
    )


def _required_path(workspace: SkillWorkspace, value: str | Path) -> Path:
    """Resolve one invocation-scoped required detail path."""
    raw = str(value).strip()
    path_part = raw.split("#", 1)[0]
    path = Path(path_part)
    if not path.is_absolute():
        path = workspace.root / path
    return path.resolve()


def _route_diagnostic(
    workspace: SkillWorkspace,
    path: Path,
    message: str,
    severity: Severity = "error",
) -> Diagnostic:
    """Build a ROUTE-001 diagnostic for one document."""
    return Diagnostic(
        "ROUTE-001",
        severity,
        message,
        workspace.display(path),
    )


def check_disclosure_routes(
    workspace: SkillWorkspace,
    *,
    required_details: tuple[str | Path, ...] = (),
) -> list[Diagnostic]:
    """Apply ROUTE-001 to required details and advisory candidates.

    Missing witnesses are errors only for *required_details*, which the final
    writer supplies explicitly. Every other unrouted document is a warning.
    """
    evidence = analyze_routes(workspace)
    reachable = set(evidence.direct) | set(evidence.indexed)
    diagnostics: list[Diagnostic] = []
    required_paths: set[Path] = set()
    for value in required_details:
        required = _required_path(workspace, value)
        required_paths.add(required)
        permitted = (
            required.is_relative_to(workspace.root)
            and is_markdown_file(required)
            and not is_excluded_path(required, workspace.root)
            and required.is_file()
        )
        if not permitted:
            diagnostics.append(
                _route_diagnostic(
                    workspace,
                    workspace.root,
                    "required disclosure detail is not a permitted document: "
                    f"{value}",
                )
            )
            continue
        if required not in reachable:
            diagnostics.append(
                _route_diagnostic(
                    workspace,
                    required,
                    "required disclosure detail has no route witness from "
                    "SKILL.md within two hops",
                )
            )
    for candidate in evidence.candidates:
        if candidate in required_paths:
            continue
        diagnostics.append(
            _route_diagnostic(
                workspace,
                candidate,
                "candidate disclosure document has no route witness from "
                "SKILL.md within two hops",
                "warning",
            )
        )
    return diagnostics
