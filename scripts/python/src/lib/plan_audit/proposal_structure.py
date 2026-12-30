"""Proposal frontmatter, canonical H2 layout, readiness, and evidence-gap checks."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import FrontmatterError, extract_section_body, parse_frontmatter

from .diagnostics import make_diagnostic, rollup_status
from .models import AuditStatus, CheckFamily, CheckResult, FindingStatus
from .proposal_dto import (
    REQUIRED_FRONTMATTER,
    VALID_READINESS,
    validate_proposal_frontmatter_dto,
)
from .proposal_headings import (
    REQUIRED_H2S,
    check_proposal_headings,
    extract_blocking_evidence_gaps,
)
from .proposal_sources import check_proposal_sources

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from .models import AuditDiagnostic, ManifestEntry
    from .proposal_dto import ProposalFrontmatterDTO

PROPOSAL_CHECK_NAME: Final[str] = "Proposal baseline and source integrity"

__all__ = [
    "PROPOSAL_CHECK_NAME",
    "REQUIRED_FRONTMATTER",
    "REQUIRED_H2S",
    "VALID_READINESS",
    "check_proposal",
    "check_proposal_headings",
    "extract_blocking_evidence_gaps",
]


def _load_proposal_text(
    proposal_dir: Path,
) -> tuple[str | None, AuditDiagnostic | None, str | None]:
    proposal_md = proposal_dir / "PROPOSAL.md"
    if not proposal_md.is_file() or proposal_md.is_symlink():
        return (
            None,
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.BLOCKED,
                "PROPOSAL-MISSING",
                "PROPOSAL.md",
                "regular PROPOSAL.md in proposalDir",
                "missing or symlink",
                "proposal baseline is unavailable",
            ),
            "PROPOSAL.md is missing from proposalDir",
        )
    try:
        return read_utf8_text(proposal_md, root=proposal_dir), None, None
    except (FileReadError, FileBoundaryError, UnicodeDecodeError) as exc:
        return (
            None,
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.BLOCKED,
                "PROPOSAL-UNREADABLE",
                "PROPOSAL.md",
                "readable UTF-8 PROPOSAL.md in proposalDir",
                str(exc),
                "proposal baseline cannot be read as UTF-8",
            ),
            "PROPOSAL.md cannot be read as UTF-8",
        )


def _parse_frontmatter_section(
    text: str,
    diagnostics: list[AuditDiagnostic],
) -> tuple[Mapping[str, object], ProposalFrontmatterDTO | None, str]:
    try:
        fm_result = parse_frontmatter(text)
    except FrontmatterError as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "FRONTMATTER-INVALID",
                "PROPOSAL.md",
                "valid YAML frontmatter mapping",
                str(exc),
                "proposal metadata cannot be verified",
            )
        )
        return {}, None, text
    if fm_result.data is None:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "FRONTMATTER-INVALID",
                "PROPOSAL.md",
                "valid YAML frontmatter mapping",
                "missing opening --- frontmatter delimiter",
                "proposal metadata cannot be verified",
            )
        )
        return {}, None, fm_result.body
    dto, dto_error = validate_proposal_frontmatter_dto(fm_result.data)
    if dto_error is not None:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "FRONTMATTER-INVALID",
                "PROPOSAL.md",
                "valid ProposalFrontmatterDTO",
                dto_error,
                "proposal metadata types failed validation",
            )
        )
    return fm_result.data, dto, fm_result.body


def _check_frontmatter_fields(
    fm_data: Mapping[str, object],
    dto: ProposalFrontmatterDTO | None,
    diagnostics: list[AuditDiagnostic],
) -> str:
    for field_name in REQUIRED_FRONTMATTER:
        val = fm_data.get(field_name)
        if field_name not in fm_data or val is None or val == "" or val == []:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.PROPOSAL,
                    FindingStatus.FAIL,
                    "FRONTMATTER-MISSING",
                    f"PROPOSAL.md:{field_name}",
                    f"non-empty frontmatter field '{field_name}'",
                    "missing or empty",
                    "proposal metadata is incomplete",
                )
            )
    readiness = dto.readiness if dto is not None and dto.readiness is not None else ""
    if readiness and readiness not in VALID_READINESS:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "READINESS-INVALID",
                "PROPOSAL.md:readiness",
                ", ".join(VALID_READINESS),
                readiness,
                "proposal readiness value is invalid",
            )
        )
    return readiness


def check_proposal(
    proposal_dir: Path,
    plan_manifest: Sequence[ManifestEntry],
    proposal_manifest: Sequence[ManifestEntry],
) -> tuple[CheckResult, dict[str, object], tuple[str, ...]]:
    """Verify PROPOSAL.md frontmatter, layout, readiness, sources, and drift.

    Args:
        proposal_dir: Resolved authoritative proposal baseline directory.
        plan_manifest: Regular-file manifest hashed from the plan snapshot.
        proposal_manifest: Regular-file manifest hashed from the proposal baseline.

    Returns:
        Tuple of `(check_result, metadata, evidence_gaps)` summarizing proposal
        verification findings, extracted frontmatter metadata, and blocking
        evidence gaps.
    """
    text, load_diag, load_gap = _load_proposal_text(proposal_dir)
    if text is None:
        return (
            CheckResult(
                name=PROPOSAL_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=(load_diag,) if load_diag is not None else (),
            ),
            {},
            (load_gap,) if load_gap is not None else (),
        )

    diagnostics: list[AuditDiagnostic] = []
    fm_data, dto, body = _parse_frontmatter_section(text, diagnostics)
    readiness = _check_frontmatter_fields(fm_data, dto, diagnostics)

    diagnostics.extend(check_proposal_headings(body))
    declared_raw: object = (
        dto.source_documents if dto is not None else fm_data.get("source-documents")
    )
    declared, source_diagnostics = check_proposal_sources(
        proposal_dir,
        body,
        declared_raw,
        plan_manifest,
        proposal_manifest,
    )
    diagnostics.extend(source_diagnostics)

    questions_body = extract_section_body(body, "Questions") or ""
    gaps = extract_blocking_evidence_gaps(questions_body)
    if readiness == "decision-ready" and gaps:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "READINESS-CONFLICT",
                "PROPOSAL.md:readiness",
                "no blocking Evidence Gap when readiness is decision-ready",
                f"{len(gaps)} blocking Evidence Gap(s) present",
                "proposal claims decision-ready despite blocking evidence gaps",
            )
        )

    metadata = (
        dto.to_metadata(declared_sources=declared).to_dict()
        if dto is not None
        else {
            "title": fm_data.get("title"),
            "slug": fm_data.get("slug"),
            "status": fm_data.get("status"),
            "readiness": fm_data.get("readiness"),
            "source-documents": declared,
        }
    )
    return (
        CheckResult(
            name=PROPOSAL_CHECK_NAME,
            status=rollup_status(diag.status for diag in diagnostics),
            diagnostics=tuple(diagnostics),
        ),
        metadata,
        gaps,
    )
