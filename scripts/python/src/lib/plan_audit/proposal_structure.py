"""Proposal frontmatter, canonical H2 layout, readiness, and evidence-gap checks."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import (
    FrontmatterError,
    extract_headings,
    extract_section_body,
    parse_frontmatter,
)

from .models import (
    AuditStatus,
    CheckFamily,
    CheckResult,
    FindingStatus,
    make_diagnostic,
    rollup_status,
)
from .proposal_sources import check_proposal_sources

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from .models import AuditDiagnostic, ManifestEntry

PROPOSAL_CHECK_NAME: Final[str] = "Proposal baseline and source integrity"

REQUIRED_FRONTMATTER: Final[tuple[str, ...]] = (
    "title",
    "slug",
    "created",
    "created-at",
    "status",
    "readiness",
    "source-documents",
)
VALID_READINESS: Final[tuple[str, ...]] = (
    "not-ready",
    "review-ready",
    "decision-ready",
)
REQUIRED_H2S: Final[tuple[str, ...]] = (
    "Table of Contents",
    "Recommendation",
    "Technical Rationale",
    "Questions",
    "Options Considered",
    "Implementation Details",
    "Verification Criteria",
    "Sources",
)

_BULLET_PREFIX: Final[re.Pattern[str]] = re.compile(r"^\s*[-*]\s*")
_NON_BLOCKING_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(?:does not|doesn't|not)\s+block\b.*\b(?:decision|readiness)\b"
)


def extract_blocking_evidence_gaps(questions_body: str) -> tuple[str, ...]:
    """Extract blocking `Evidence Gap:` items from a proposal Questions section.

    Ignores blank items, explicit `None` markers, and items annotated as
    non-blocking for decision or readiness.

    Args:
        questions_body: Raw Markdown body of the `## Questions` section.

    Returns:
        Immutable tuple of blocking evidence-gap descriptions in document order.
    """
    gaps: list[str] = []
    for line in questions_body.splitlines():
        stripped = _BULLET_PREFIX.sub("", line).strip()
        if not stripped.startswith("Evidence Gap:"):
            continue
        payload = stripped.removeprefix("Evidence Gap:").strip()
        lowered = payload.lower()
        if not payload or lowered in ("none", "none."):
            continue
        if _NON_BLOCKING_PATTERN.search(lowered) or "non-blocking" in lowered:
            continue
        gaps.append(payload)
    return tuple(gaps)


def check_proposal_headings(proposal_body: str) -> tuple[AuditDiagnostic, ...]:
    """Validate canonical H2 uniqueness, presence, ordering, and optional placement.

    Args:
        proposal_body: PROPOSAL.md body text outside YAML frontmatter.

    Returns:
        Immutable tuple of heading-structure diagnostics.
    """
    diagnostics: list[AuditDiagnostic] = []
    h2s = [heading.title for heading in extract_headings(proposal_body, level=2)]
    seen: set[str] = set()
    for heading in h2s:
        if heading in seen:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.PROPOSAL,
                    FindingStatus.FAIL,
                    "DUPLICATE-H2",
                    f"PROPOSAL.md:## {heading}",
                    "unique H2 headings",
                    f"duplicate '{heading}'",
                    "proposal structure is ambiguous",
                )
            )
        seen.add(heading)

    missing = [heading for heading in REQUIRED_H2S if heading not in h2s]
    diagnostics.extend(
        make_diagnostic(
            CheckFamily.PROPOSAL,
            FindingStatus.FAIL,
            "H2-MISSING",
            "PROPOSAL.md",
            f"required H2 '## {heading}'",
            "missing",
            "proposal baseline is missing a required section",
        )
        for heading in missing
    )
    if missing:
        return tuple(diagnostics)

    positions = [h2s.index(heading) for heading in REQUIRED_H2S]
    if positions != sorted(positions):
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.FAIL,
                "H2-ORDER",
                "PROPOSAL.md",
                " -> ".join(REQUIRED_H2S),
                " -> ".join(h2s),
                "proposal H2 sections are out of canonical order",
            )
        )
    q_idx = h2s.index("Questions")
    opt_idx = h2s.index("Options Considered")
    for idx, heading in enumerate(h2s):
        if heading not in REQUIRED_H2S and not (q_idx < idx < opt_idx):
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.PROPOSAL,
                    FindingStatus.FAIL,
                    "OPTIONAL-H2-ORDER",
                    f"PROPOSAL.md:## {heading}",
                    "between Questions and Options Considered",
                    f"position {idx}",
                    "optional H2 violates canonical proposal layout",
                )
            )
    return tuple(diagnostics)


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
    diagnostics: list[AuditDiagnostic] = []
    proposal_md = proposal_dir / "PROPOSAL.md"
    if not proposal_md.is_file() or proposal_md.is_symlink():
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.BLOCKED,
                "PROPOSAL-MISSING",
                "PROPOSAL.md",
                "regular PROPOSAL.md in proposalDir",
                "missing or symlink",
                "proposal baseline is unavailable",
            )
        )
        return (
            CheckResult(
                name=PROPOSAL_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=tuple(diagnostics),
            ),
            {},
            ("PROPOSAL.md is missing from proposalDir",),
        )

    try:
        text = read_utf8_text(proposal_md, root=proposal_dir)
    except (FileReadError, FileBoundaryError, UnicodeDecodeError) as exc:
        diagnostics.append(
            make_diagnostic(
                CheckFamily.PROPOSAL,
                FindingStatus.BLOCKED,
                "PROPOSAL-UNREADABLE",
                "PROPOSAL.md",
                "readable UTF-8 PROPOSAL.md in proposalDir",
                str(exc),
                "proposal baseline cannot be read as UTF-8",
            )
        )
        return (
            CheckResult(
                name=PROPOSAL_CHECK_NAME,
                status=AuditStatus.BLOCKED,
                diagnostics=tuple(diagnostics),
            ),
            {},
            ("PROPOSAL.md cannot be read as UTF-8",),
        )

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
        fm_data: Mapping[str, object] = {}
        body = text
    else:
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
            fm_data = {}
        else:
            fm_data = fm_result.data
        body = fm_result.body

    for field in REQUIRED_FRONTMATTER:
        val = fm_data.get(field)
        if field not in fm_data or val is None or val == "" or val == []:
            diagnostics.append(
                make_diagnostic(
                    CheckFamily.PROPOSAL,
                    FindingStatus.FAIL,
                    "FRONTMATTER-MISSING",
                    f"PROPOSAL.md:{field}",
                    f"non-empty frontmatter field '{field}'",
                    "missing or empty",
                    "proposal metadata is incomplete",
                )
            )

    raw_readiness = fm_data.get("readiness")
    readiness = str(raw_readiness) if raw_readiness is not None else ""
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

    diagnostics.extend(check_proposal_headings(body))
    declared, source_diagnostics = check_proposal_sources(
        proposal_dir,
        body,
        fm_data.get("source-documents"),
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

    metadata: dict[str, object] = {
        "title": fm_data.get("title"),
        "slug": fm_data.get("slug"),
        "status": fm_data.get("status"),
        "readiness": fm_data.get("readiness"),
        "source-documents": declared,
    }
    return (
        CheckResult(
            name=PROPOSAL_CHECK_NAME,
            status=rollup_status(diag.status for diag in diagnostics),
            diagnostics=tuple(diagnostics),
        ),
        metadata,
        gaps,
    )
