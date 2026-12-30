"""ROUTE-001: static two-hop progressive-disclosure route witness analysis.

Route evidence is separate from `LINK-001` closure. A hard route witness is either
a direct live link from `SKILL.md` to a permitted detail document or a two-hop chain
`SKILL.md` -> index -> detail. Bare reference definitions, image-only links, and
legacy inline code paths do not satisfy hard routes. Unrouted candidates emit
advisory warnings; errors apply only to explicitly supplied required details.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import FileReadError, is_within, resolve_path
from lib.markdown import iter_inline_code, iter_route_links, local_relative_path

from .diagnostics import Diagnostic, RuleId, Severity
from .links import LinkStatus, resolve_link
from .references import iter_canonical_references
from .scope import is_excluded_path, is_markdown_file

if TYPE_CHECKING:
    from .scope import SkillWorkspace


@dataclass(frozen=True, slots=True, kw_only=True)
class RouteEvidence:
    """Observed hard route witnesses, soft compatibility evidence, and candidates.

    Attributes:
        direct: Permitted Markdown documents linked directly from `SKILL.md`.
        indexed: Permitted Markdown documents reached in two hops via direct indexes.
        candidates: Unrouted non-excluded disclosure documents outside direct/indexed.
        soft_references: Cross-skill arrow destinations observed in `SKILL.md`.
        soft_direct: Legacy inline-code local Markdown paths observed in `SKILL.md`.
    """

    direct: tuple[Path, ...]
    indexed: tuple[Path, ...]
    candidates: tuple[Path, ...]
    soft_references: tuple[str, ...]
    soft_direct: tuple[Path, ...] = ()


def _permitted_edge(
    workspace: SkillWorkspace,
    source: Path,
    raw_target: str,
) -> Path | None:
    target = local_relative_path(raw_target)
    if target is None:
        return None
    resolution = resolve_link(source, target, workspace.root)
    if resolution.status != LinkStatus.EXISTS or resolution.path is None:
        return None
    resolved = resolution.path
    try:
        resolved_source = resolve_path(source)
    except FileReadError:
        return None
    if resolved == resolved_source:
        return None
    if not is_markdown_file(resolved):
        return None
    if is_excluded_path(resolved, workspace.root):
        return None
    return resolved


def _edges_from_text(
    workspace: SkillWorkspace,
    document: Path,
    text: str,
) -> set[Path]:
    edges: set[Path] = set()
    for link in iter_route_links(text):
        target = _permitted_edge(workspace, document, link.target)
        if target is not None:
            edges.add(target)
    return edges


def _document_edges(workspace: SkillWorkspace, document: Path) -> set[Path]:
    loaded = workspace.read_document(document)
    if loaded.text is None:
        return set()
    return _edges_from_text(workspace, document, loaded.text)


def _inline_edges(
    workspace: SkillWorkspace,
    document: Path,
    text: str,
) -> set[Path]:
    edges: set[Path] = set()
    for span in iter_inline_code(text):
        content = span.text.strip()
        if not content or "->" in content:
            continue
        target = _permitted_edge(workspace, document, content)
        if target is not None:
            edges.add(target)
    return edges


def _sorted_paths(values: set[Path]) -> tuple[Path, ...]:
    return tuple(sorted(values, key=lambda item: item.as_posix()))


def analyze_routes(workspace: SkillWorkspace) -> RouteEvidence:
    """Collect hard link witnesses, soft evidence, and unrouted candidates.

    Only live local Markdown link usages create hard route witnesses. Legacy
    entrypoint inline paths and canonical cross-skill arrow spans remain soft
    compatibility evidence and never satisfy a required detail.

    Args:
        workspace: Selected skill workspace to analyze.

    Returns:
        Frozen RouteEvidence summarizing direct, indexed, candidate, and soft edges.
    """
    entrypoint = workspace.entrypoint
    entry_doc = workspace.read_document(entrypoint)
    direct: set[Path] = set()
    soft_direct: set[Path] = set()
    soft_references: tuple[str, ...] = ()
    if entry_doc.text is not None:
        direct |= _edges_from_text(workspace, entrypoint, entry_doc.text)
        soft_direct |= _inline_edges(workspace, entrypoint, entry_doc.text)
        soft_references = tuple(
            reference.destination
            for reference in iter_canonical_references(entry_doc.text)
        )

    indexed: set[Path] = set()
    for index_doc in direct:
        for target in _document_edges(workspace, index_doc):
            if target != entrypoint:
                indexed.add(target)

    reachable = direct | indexed
    candidates = {
        document
        for document in workspace.disclosure_documents
        if document not in reachable and document != entrypoint
    }
    return RouteEvidence(
        direct=_sorted_paths(direct),
        indexed=_sorted_paths(indexed),
        candidates=_sorted_paths(candidates),
        soft_references=soft_references,
        soft_direct=_sorted_paths(soft_direct),
    )


def _required_path(workspace: SkillWorkspace, value: str | Path) -> Path | None:
    raw = str(value).strip()
    path_part = raw.split("#", 1)[0]
    path = Path(path_part)
    if not path.is_absolute():
        path = workspace.root / path
    try:
        return resolve_path(path)
    except FileReadError:
        return None


def _route_diagnostic(
    workspace: SkillWorkspace,
    path: Path,
    message: str,
    severity: Severity = Severity.ERROR,
) -> Diagnostic:
    return Diagnostic(
        rule=RuleId.ROUTE_001,
        severity=severity,
        message=message,
        path=workspace.display(path),
    )


def check_disclosure_routes(
    workspace: SkillWorkspace,
    *,
    required_details: tuple[str | Path, ...] = (),
) -> list[Diagnostic]:
    """Apply `ROUTE-001` to explicitly required details and advisory candidates.

    Missing route witnesses are errors only for `required_details`. Any other
    unrouted non-excluded disclosure document produces an advisory warning.

    Args:
        workspace: Selected skill workspace to check.
        required_details: Invocation-scoped detail paths requiring a route witness.

    Returns:
        List of `ROUTE-001` error and warning diagnostics.
    """
    evidence = analyze_routes(workspace)
    reachable = set(evidence.direct) | set(evidence.indexed)
    diagnostics: list[Diagnostic] = []
    required_paths: set[Path] = set()
    for value in required_details:
        required = _required_path(workspace, value)
        permitted = (
            required is not None
            and is_within(required, workspace.root)
            and is_markdown_file(required)
            and not is_excluded_path(required, workspace.root)
            and required.is_file()
        )
        if not permitted or required is None:
            diagnostics.append(
                _route_diagnostic(
                    workspace,
                    workspace.root,
                    f"required disclosure detail is not a permitted document: {value}",
                )
            )
            continue
        required_paths.add(required)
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
                Severity.WARNING,
            )
        )
    return diagnostics
