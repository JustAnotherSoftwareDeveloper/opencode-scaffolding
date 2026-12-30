"""Immutable diagnostic models, rule identifiers, and deterministic sorting."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable


class Severity(StrEnum):
    """Severity level assigned to a skill validation diagnostic."""

    ERROR = "error"
    WARNING = "warning"


class RuleId(StrEnum):
    """Canonical Python skill validation rule identifiers."""

    FM_001 = "FM-001"
    BODY_001 = "BODY-001"
    STEP_001 = "STEP-001"
    ROLE_001 = "ROLE-001"
    LINK_001 = "LINK-001"
    REF_001 = "REF-001"
    ROUTE_001 = "ROUTE-001"
    SCRIPT_001 = "SCRIPT-001"


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Diagnostic:
    """Single canonical rule finding tied to a workspace document location.

    Attributes:
        rule: Canonical rule identifier that emitted this diagnostic.
        severity: Diagnostic severity level (`error` or `warning`).
        message: Human-readable explanation of the finding.
        path: Workspace-relative POSIX document path, or absolute path if external.
        line: Optional one-based line number within the source document.
    """

    rule: RuleId
    severity: Severity
    message: str
    path: str
    line: int | None = None

    def as_dict(self) -> dict[str, object]:
        """Serialize this diagnostic into a JSON-compatible mapping.

        Returns:
            Dictionary containing `rule`, `severity`, `message`, `path`, and optional
            `line` keys.
        """
        result: dict[str, object] = {
            "rule": str(self.rule),
            "severity": str(self.severity),
            "message": self.message,
            "path": self.path,
        }
        if self.line is not None:
            result["line"] = self.line
        return result


def sort_diagnostics(values: Iterable[Diagnostic]) -> tuple[Diagnostic, ...]:
    """Order diagnostics deterministically by rule, path, line, and message.

    Args:
        values: Diagnostics collected across one or more rule checks.

    Returns:
        Deterministically ordered tuple of Diagnostic records.
    """
    return tuple(
        sorted(
            values,
            key=lambda item: (
                item.rule,
                item.path,
                item.line if item.line is not None else 0,
                item.message,
            ),
        )
    )
