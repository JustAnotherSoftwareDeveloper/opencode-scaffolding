"""Immutable domain models, enums, diagnostics, and wire serializers for plan-audit."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from lib.skill_catalog import Skill

COLLECTOR_COMMAND: Final[str] = (
    "uv run --project ~/.config/opencode/scripts/python collect-skills "
    "--class operation --class documentation"
)


class AuditStatus(StrEnum):
    """Overall disposition statuses for deterministic plan-audit checks."""

    PASS = "PASS"  # noqa: S105
    CONDITIONAL_PASS = "CONDITIONAL PASS"  # noqa: S105
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"


class FindingStatus(StrEnum):
    """Severity levels emitted on individual plan-audit diagnostics."""

    PASS = "PASS"  # noqa: S105
    WARNING = "WARNING"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"


class CheckFamily(StrEnum):
    """Canonical check-family prefixes used in deterministic finding IDs."""

    PROPOSAL = "PC"
    TASK_STRUCTURE = "TS"
    SKILL_ASSIGNMENT = "SA"
    INTEGRITY = "INT"


PRECEDENCE: Final[Mapping[str, int]] = MappingProxyType(
    {
        AuditStatus.PASS: 0,
        AuditStatus.CONDITIONAL_PASS: 1,
        AuditStatus.FAIL: 2,
        AuditStatus.BLOCKED: 3,
    }
)


def _empty_metadata() -> Mapping[str, object]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True, kw_only=True)
class ManifestEntry:
    """One hashed regular file entry inside an audited snapshot tree.

    Attributes:
        label: Snapshot tree label (`plan` or `proposal`).
        path: POSIX relative path within the labeled snapshot root.
        bytes: Regular file byte length.
        sha256: Lowercase hexadecimal SHA-256 digest of file contents.
    """

    label: str
    path: str
    bytes: int
    sha256: str

    def to_dict(self) -> dict[str, object]:
        """Serialize this manifest entry into its canonical JSON wire mapping.

        Returns:
            Dictionary containing label, path, bytes, and sha256 keys.
        """
        return {
            "label": self.label,
            "path": self.path,
            "bytes": self.bytes,
            "sha256": self.sha256,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class AuditDiagnostic:
    """One deterministic plan-audit finding with a stable SHA-256 identifier.

    Attributes:
        finding_id: Deterministic finding identifier with 8-char SHA-256 suffix.
        family: Check-family code (`PC`, `TS`, `SA`, or `INT`).
        status: Finding severity level (`WARNING`, `FAIL`, `BLOCKED`, or `PASS`).
        criterion: Stable machine-readable criterion name.
        location: Artifact or field location where the defect occurred.
        expected: Expected invariant or baseline value.
        observed: Observed value or condition.
        impact: Concise explanation of why the finding matters.
    """

    finding_id: str
    family: CheckFamily | str
    status: FindingStatus | str
    criterion: str
    location: str
    expected: str
    observed: str
    impact: str

    def to_dict(self) -> dict[str, str]:
        """Serialize this finding into its canonical JSON wire mapping.

        Returns:
            Dictionary containing all eight deterministic diagnostic fields.
        """
        return {
            "finding_id": self.finding_id,
            "family": str(self.family),
            "status": str(self.status),
            "criterion": self.criterion,
            "location": self.location,
            "expected": self.expected,
            "observed": self.observed,
            "impact": self.impact,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckResult:
    """Aggregated outcome of one deterministic audit check family.

    Attributes:
        name: Human-readable title for the check family.
        status: Rolled-up disposition status across diagnostics.
        diagnostics: Immutable tuple of findings emitted by the check.
    """

    name: str
    status: AuditStatus
    diagnostics: tuple[AuditDiagnostic, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serialize this check result into its canonical JSON wire mapping.

        Returns:
            Dictionary containing name, status, and serialized diagnostics list.
        """
        return {
            "name": self.name,
            "status": str(self.status),
            "diagnostics": [diag.to_dict() for diag in self.diagnostics],
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class CollectorResult:
    """Outcome of one fresh skill catalog collection run.

    Attributes:
        ok: Whether skill discovery succeeded without fail-closed errors.
        command: Canonical CLI command string representing the collector invocation.
        items: Immutable tuple of serialized skill catalog wire mappings.
        digest: Canonical SHA-256 hex digest of items, or empty string on failure.
        stderr: Diagnostic error output when ok is False.
        skills: Optional tuple of typed Skill records from in-process discovery.
    """

    ok: bool
    command: str
    items: tuple[Mapping[str, object], ...] = ()
    digest: str = ""
    stderr: str = ""
    skills: tuple[Skill, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class AuditResult:
    """Complete deterministic outcome of one read-only plan-audit run.

    Attributes:
        audit_id: Deterministic audit identifier derived from snapshot and collector
            digests.
        timestamp: UTC ISO-8601 timestamp string (`YYYY-MM-DDTHH:MM:SSZ`).
        plan_dir: Resolved string path to the audited plan snapshot directory.
        proposal_dir: Resolved string path to the authoritative proposal baseline.
        output_path: Resolved report destination path, or None when unset.
        overall: Rolled-up disposition across all checks and integrity diagnostics.
        proposal_metadata: Read-only summary of extracted PROPOSAL.md metadata.
        checks: Immutable tuple of deterministic check-family results.
        integrity: Immutable tuple of snapshot-drift integrity diagnostics.
        manifest: Immutable tuple of hashed regular files across both trees.
        collector_digest: Canonical SHA-256 digest of fresh skill inventory items.
        collector_count: Number of records returned by the fresh skill collector.
        evidence_gaps: Immutable tuple of blocking evidence gaps from Questions.
        report_markdown: Rendered Markdown report text when written, else None.
    """

    audit_id: str
    timestamp: str
    plan_dir: str
    proposal_dir: str
    output_path: str | None
    overall: AuditStatus
    proposal_metadata: Mapping[str, object] = field(default_factory=_empty_metadata)
    checks: tuple[CheckResult, ...] = ()
    integrity: tuple[AuditDiagnostic, ...] = ()
    manifest: tuple[ManifestEntry, ...] = ()
    collector_digest: str = ""
    collector_count: int = 0
    evidence_gaps: tuple[str, ...] = ()
    report_markdown: str | None = None

    def __post_init__(self) -> None:
        """Freeze proposal_metadata mapping so audit results stay immutable."""
        if not isinstance(self.proposal_metadata, MappingProxyType):
            object.__setattr__(
                self,
                "proposal_metadata",
                MappingProxyType(dict(self.proposal_metadata)),
            )

    def to_dict(self) -> dict[str, object]:
        """Serialize this audit result into the frozen JSON wire envelope.

        Returns:
            JSON-serializable dictionary matching the canonical plan-audit schema.
        """
        return serialize_audit_result(self)


def _wire_metadata(metadata: Mapping[str, object]) -> dict[str, object]:
    serialized: dict[str, object] = {}
    for key, value in metadata.items():
        if isinstance(value, tuple):
            serialized[key] = list(cast("tuple[object, ...]", value))
        else:
            serialized[key] = value
    return serialized


def serialize_audit_result(result: AuditResult) -> dict[str, object]:
    """Serialize an AuditResult into the canonical JSON wire dictionary.

    Args:
        result: Immutable AuditResult produced by audit_plan.

    Returns:
        JSON-serializable dictionary preserving the exact plan-audit wire schema.
    """
    return {
        "audit_id": result.audit_id,
        "timestamp": result.timestamp,
        "plan_dir": result.plan_dir,
        "proposal_dir": result.proposal_dir,
        "output_path": result.output_path,
        "overall": str(result.overall),
        "proposal_metadata": _wire_metadata(result.proposal_metadata),
        "checks": [check.to_dict() for check in result.checks],
        "integrity": [diag.to_dict() for diag in result.integrity],
        "manifest": [entry.to_dict() for entry in result.manifest],
        "collector_digest": result.collector_digest,
        "collector_count": result.collector_count,
        "evidence_gaps": list(result.evidence_gaps),
        "report_markdown": result.report_markdown,
    }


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
