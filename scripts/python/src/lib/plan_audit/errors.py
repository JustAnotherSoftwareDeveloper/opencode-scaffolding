"""Domain exception hierarchy for deterministic plan-audit verification."""

from __future__ import annotations

from lib.errors import OpenCodeScriptError


class PlanAuditError(OpenCodeScriptError):
    """Base error for plan-audit capability failures."""


class AuditInputError(PlanAuditError):
    """Raised when audit input paths or output destinations are invalid."""


class AuditOutputBoundaryError(AuditInputError):
    """Raised when an audit output path escapes the repository .audit/ boundary."""


class AuditIOError(PlanAuditError):
    """Raised when reading or writing audit artifacts fails unexpectedly."""
