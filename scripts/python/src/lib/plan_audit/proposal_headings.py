"""Proposal canonical H2 heading checks and blocking evidence-gap extraction."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from lib.markdown import extract_headings

from .diagnostics import make_diagnostic
from .models import CheckFamily, FindingStatus

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .models import AuditDiagnostic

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


def _check_duplicate_h2s(h2s: Sequence[str]) -> list[AuditDiagnostic]:
    diagnostics: list[AuditDiagnostic] = []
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
    return diagnostics


def _check_h2_order(h2s: Sequence[str]) -> list[AuditDiagnostic]:
    diagnostics: list[AuditDiagnostic] = []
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
    return diagnostics


def check_proposal_headings(proposal_body: str) -> tuple[AuditDiagnostic, ...]:
    """Validate canonical H2 uniqueness, presence, ordering, and optional placement.

    Args:
        proposal_body: PROPOSAL.md body text outside YAML frontmatter.

    Returns:
        Immutable tuple of heading-structure diagnostics.
    """
    h2s = [heading.title for heading in extract_headings(proposal_body, level=2)]
    diagnostics = _check_duplicate_h2s(h2s)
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
    diagnostics.extend(_check_h2_order(h2s))
    return tuple(diagnostics)
