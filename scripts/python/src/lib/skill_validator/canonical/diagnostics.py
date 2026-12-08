"""Diagnostic records for the canonical skill rule engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Severity = Literal["error", "warning"]


@dataclass(frozen=True, order=True)
class Diagnostic:
    """One rule result tied to a document location."""

    rule: str
    severity: Severity
    message: str
    path: str
    line: int | None = None

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-compatible representation of the diagnostic."""
        result: dict[str, object] = {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
            "path": self.path,
        }
        if self.line is not None:
            result["line"] = self.line
        return result


def sort_diagnostics(values: list[Diagnostic]) -> tuple[Diagnostic, ...]:
    """Return diagnostics in deterministic rule, path, and line order."""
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
