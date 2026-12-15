"""Typed domain models, diagnostics, and status rollup for plan-audit."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from lib.shared.files import sha256_bytes

COLLECTOR_COMMAND = (
    "uv run --project ~/.config/opencode/scripts/python collect-skills "
    "--class operation --class documentation"
)
PRECEDENCE: dict[str, int] = {
    "PASS": 0,
    "CONDITIONAL PASS": 1,
    "FAIL": 2,
    "BLOCKED": 3,
}


class AuditInputError(ValueError):
    """Raised when audit input paths or output boundaries are invalid."""


@dataclass(frozen=True)
class AuditDiagnostic:
    """One deterministic plan-audit finding."""

    finding_id: str
    family: str
    status: str
    criterion: str
    location: str
    expected: str
    observed: str
    impact: str


@dataclass(frozen=True)
class CheckResult:
    """Result of one deterministic check family."""

    name: str
    status: str
    diagnostics: list[AuditDiagnostic]


@dataclass(frozen=True)
class CollectorResult:
    """Outcome of one fresh skill catalog collection."""

    ok: bool
    command: str
    items: list[dict[str, Any]]
    digest: str
    stderr: str = ""


@dataclass(frozen=True)
class AuditResult:
    """Complete deterministic plan-audit outcome."""

    audit_id: str
    timestamp: str
    plan_dir: str
    proposal_dir: str
    output_path: str | None
    overall: str
    proposal_metadata: dict[str, Any]
    checks: list[CheckResult]
    integrity: list[AuditDiagnostic]
    manifest: list[dict[str, Any]]
    collector_digest: str
    collector_count: int
    evidence_gaps: list[str]
    report_markdown: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize into a JSON-compatible dictionary."""
        return asdict(self)


def make_diagnostic(
    family: str,
    status: str,
    criterion: str,
    location: str,
    expected: str,
    observed: str,
    impact: str,
) -> AuditDiagnostic:
    """Construct a deterministic finding with a stable SHA-256 ID."""
    seed = f"{family}|{criterion}|{location}|{expected}|{observed}"
    digest = sha256_bytes(seed.encode("utf-8"))[:8]
    return AuditDiagnostic(
        finding_id=f"{family}-{criterion}-{digest}",
        family=family,
        status=status,
        criterion=criterion,
        location=location,
        expected=expected,
        observed=observed,
        impact=impact,
    )


def rollup_status(statuses: Iterable[str]) -> str:
    """Compute highest-severity status across *statuses*."""
    best = "PASS"
    for status in statuses:
        mapped = "CONDITIONAL PASS" if status == "WARNING" else status
        if PRECEDENCE.get(mapped, 0) > PRECEDENCE[best]:
            best = mapped
    return best
