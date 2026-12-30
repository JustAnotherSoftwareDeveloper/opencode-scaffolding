"""Diagnostic construction and severity rollup helpers for plan-audit."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

from .models import (
    PRECEDENCE,
    AuditDiagnostic,
    AuditStatus,
    FindingStatus,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .models import CheckFamily


def make_diagnostic(
    family: CheckFamily | str,
    status: FindingStatus | str,
    criterion: str,
    location: str,
    expected: str,
    observed: str,
    impact: str,
) -> AuditDiagnostic:
    """Construct a deterministic finding with a stable SHA-256 identifier.

    Args:
        family: Check-family code (`PC`, `TS`, `SA`, or `INT`).
        status: Finding severity status (`WARNING`, `FAIL`, `BLOCKED`, or `PASS`).
        criterion: Stable machine-readable criterion name.
        location: Artifact or field location where the finding occurred.
        expected: Expected invariant or baseline value.
        observed: Observed value or condition.
        impact: Concise explanation of why the finding matters.

    Returns:
        Frozen AuditDiagnostic with an 8-character SHA-256 suffix in finding_id.
    """
    family_str = str(family)
    seed = f"{family_str}|{criterion}|{location}|{expected}|{observed}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
    return AuditDiagnostic(
        finding_id=f"{family_str}-{criterion}-{digest}",
        family=family,
        status=status,
        criterion=criterion,
        location=location,
        expected=expected,
        observed=observed,
        impact=impact,
    )


def rollup_status(statuses: Iterable[str]) -> AuditStatus:
    """Compute the highest-severity audit disposition across statuses.

    Maps individual WARNING findings to CONDITIONAL PASS and selects the highest
    severity rank according to PRECEDENCE.

    Args:
        statuses: Iterable of finding or check status strings.

    Returns:
        Rolled-up AuditStatus value.
    """
    best = AuditStatus.PASS
    for status in statuses:
        mapped = (
            AuditStatus.CONDITIONAL_PASS if status == FindingStatus.WARNING else status
        )
        if PRECEDENCE.get(mapped, 0) > PRECEDENCE[best]:
            best = AuditStatus(mapped)
    return best
