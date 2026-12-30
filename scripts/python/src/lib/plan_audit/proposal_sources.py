"""Proposal source-document link parity and SHA-256 baseline drift verification."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, cast

from lib.fs import FileReadError, is_within, sha256_file
from lib.markdown import (
    extract_section_body,
    iter_link_targets,
    normalize_relative_link,
)

from .models import (
    CheckFamily,
    FindingStatus,
    make_diagnostic,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from .models import AuditDiagnostic, ManifestEntry


def extract_internal_links(text: str) -> tuple[str, ...]:
    """Extract normalized workspace-relative internal links from live Markdown text.

    Ignores fenced code blocks, HTML comments, inline code spans, external URIs,
    and fragment-only links. Unsafe absolute or parent-traversal targets are
    preserved as empty strings so callers can distinguish them from ignored URIs.

    Args:
        text: Markdown section or document text to scan.

    Returns:
        Tuple of normalized internal link paths in document order.
    """
    found: list[str] = []
    for link in iter_link_targets(text):
        normalized = normalize_relative_link(link.target)
        if normalized is not None:
            found.append(normalized)
    return tuple(found)


def _resolve_expected_sha(
    proposal_dir: Path,
    rel: str,
    prop_by_path: Mapping[str, str],
    diagnostics: list[AuditDiagnostic],
) -> str | None:
    if rel in prop_by_path:
        return prop_by_path[rel]
    src_path = proposal_dir / rel
    if (
        not src_path.is_file()
        or src_path.is_symlink()
        or not is_within(src_path, proposal_dir)
    ):
        return None
    try:
        return sha256_file(src_path)
    except (FileReadError, OSError) as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "SOURCE-FILE-UNREADABLE",
                f"proposalDir/{rel}",
                "readable regular copied source file",
                str(exc),
                "declared source evidence could not be hashed",
            )
        )
        return None


def check_proposal_sources(
    proposal_dir: Path,
    proposal_body: str,
    declared_raw: object,
    plan_manifest: Sequence[ManifestEntry],
    proposal_manifest: Sequence[ManifestEntry],
) -> tuple[tuple[str, ...], tuple[AuditDiagnostic, ...]]:
    """Verify source-documents manifest safety, Sources section parity, and drift.

    Args:
        proposal_dir: Resolved authoritative proposal baseline directory.
        proposal_body: PROPOSAL.md body text following YAML frontmatter.
        declared_raw: Raw `source-documents` value extracted from frontmatter.
        plan_manifest: Regular-file manifest hashed from the plan snapshot.
        proposal_manifest: Regular-file manifest hashed from the proposal baseline.

    Returns:
        Tuple of `(declared_paths, diagnostics)` where declared_paths holds the
        validated workspace-relative source paths and diagnostics holds emitted
        findings.
    """
    diagnostics: list[AuditDiagnostic] = []
    declared: list[str] = []
    if isinstance(declared_raw, list):
        for entry in cast("list[object]", declared_raw):
            norm = normalize_relative_link(entry) if isinstance(entry, str) else ""
            if not norm:
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.PROPOSAL,
                        FindingStatus.FAIL,
                        "SOURCE-PATH-UNSAFE",
                        "PROPOSAL.md:source-documents",
                        "safe workspace-relative file path",
                        str(entry),
                        "unsafe source-documents manifest path",
                    )
                )
                continue
            declared.append(norm)
            src_path = proposal_dir / norm
            if (
                not src_path.is_file()
                or src_path.is_symlink()
                or not is_within(src_path, proposal_dir)
            ):
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.PROPOSAL,
                        FindingStatus.FAIL,
                        "SOURCE-FILE-MISSING",
                        f"proposalDir/{norm}",
                        "existing regular copied source file",
                        "missing or outside proposalDir",
                        "declared source evidence is absent",
                    )
                )

    sources_section = extract_section_body(proposal_body, "Sources") or ""
    sources_links = extract_internal_links(sources_section)
    for norm in declared:
        count = sources_links.count(norm)
        if count != 1:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.PROPOSAL,
                    FindingStatus.FAIL,
                    "SOURCE-MANIFEST-MISMATCH",
                    f"PROPOSAL.md:## Sources:{norm}",
                    "exactly one internal link matching source-documents",
                    f"found {count}",
                    "source manifest and Sources section disagree",
                )
            )
    diagnostics.extend(
        make_diagnostic(
            CheckFamily.PROPOSAL,
            FindingStatus.FAIL,
            "SOURCE-UNDECLARED",
            f"PROPOSAL.md:## Sources:{link}",
            "declared in frontmatter source-documents",
            "undeclared internal link",
            "Sources lists an undeclared copied file",
        )
        for link in sorted(set(sources_links))
        if link and link not in declared
    )

    prop_by_path = {entry.path: entry.sha256 for entry in proposal_manifest}
    plan_by_path = {entry.path: entry.sha256 for entry in plan_manifest}
    plan_by_name: dict[str, list[tuple[str, str]]] = {}
    for entry in plan_manifest:
        plan_by_name.setdefault(Path(entry.path).name, []).append(
            (entry.path, entry.sha256)
        )

    for rel in ("PROPOSAL.md", *declared):
        expected_sha = _resolve_expected_sha(
            proposal_dir, rel, prop_by_path, diagnostics
        )
        if not expected_sha:
            continue
        if rel in plan_by_path:
            if plan_by_path[rel] != expected_sha:
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.PROPOSAL,
                        FindingStatus.FAIL,
                        "SOURCE-DRIFT",
                        f"planDir/{rel}",
                        expected_sha,
                        plan_by_path[rel],
                        "plan copy drifted from proposal baseline",
                    )
                )
        else:
            candidates = plan_by_name.get(Path(rel).name, [])
            if candidates and all(sha != expected_sha for _, sha in candidates):
                diagnostics.append(
                    make_diagnostic(
                        CheckFamily.PROPOSAL,
                        FindingStatus.FAIL,
                        "SOURCE-DRIFT",
                        f"planDir/{candidates[0][0]}",
                        expected_sha,
                        candidates[0][1],
                        "plan copy drifted from proposal baseline",
                    )
                )

    return tuple(declared), tuple(diagnostics)
