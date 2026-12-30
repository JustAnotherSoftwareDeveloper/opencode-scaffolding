"""Markdown report rendering and exclusive atomic publishing for plan-audit."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lib.fs import create_exclusive_text

from .errors import AuditInputError, AuditIOError
from .models import FindingStatus

if TYPE_CHECKING:
    from pathlib import Path

    from .models import AuditResult


def render_audit_markdown(result: AuditResult) -> str:
    """Render one AuditResult as a deterministic Markdown audit report.

    Args:
        result: Immutable AuditResult produced by audit_plan.

    Returns:
        LF-terminated Markdown report containing provenance, disposition,
        per-check findings, evidence gaps, and remediation handoffs.
    """
    readiness = result.proposal_metadata.get("readiness")
    digest = result.collector_digest or "unavailable"
    lines = [
        f"# Plan Audit Report — {result.audit_id}",
        "",
        "## Audit Identity and Provenance",
        "",
        f"- **Audit ID:** `{result.audit_id}`",
        f"- **Timestamp:** `{result.timestamp}`",
        f"- **Plan Workspace:** `{result.plan_dir}`",
        f"- **Proposal Baseline:** `{result.proposal_dir}`",
        f"- **Proposal Status:** `{result.proposal_metadata.get('status')}`",
        f"- **Proposal Readiness:** `{readiness}`",
        f"- **Fresh Collector Digest:** `{digest}` ({result.collector_count} records)",
        f"- **Manifest Entries:** {len(result.manifest)} regular files hashed",
        "",
        "## Overall Disposition",
        "",
        f"**{result.overall}**",
    ]

    for check in result.checks:
        lines.extend(["", f"## {check.name}", "", f"- **Status:** `{check.status}`"])
        if not check.diagnostics:
            lines.append("- No deterministic violations found.")
        lines.extend(
            f"- **`{diag.finding_id}`** (`{diag.status}`) at "
            f"`{diag.location}` — expected {diag.expected}; observed "
            f"{diag.observed}. Impact: {diag.impact}."
            for diag in check.diagnostics
        )

    lines.extend(["", "## Evidence Gaps and Open Questions", ""])
    if result.evidence_gaps:
        lines.extend(f"- {gap}" for gap in result.evidence_gaps)
    else:
        lines.append("- None.")

    lines.extend(["", "## Remediation Handoff", ""])
    actionable = [
        diag
        for check in result.checks
        for diag in check.diagnostics
        if diag.status
        in (FindingStatus.FAIL, FindingStatus.BLOCKED, FindingStatus.WARNING)
    ]
    if actionable:
        lines.extend(
            f"- `{diag.finding_id}` -> `plan-writer` target "
            f"`{diag.location}` ({diag.impact})"
            for diag in actionable
        )
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"


def write_audit_report(path: Path, content: str) -> None:
    """Atomically publish a new audit report without overwriting existing files.

    Args:
        path: Destination Markdown report path under repository `.audit/`.
        content: Rendered Markdown report content to write.

    Raises:
        AuditInputError: If a report already exists at path.
        AuditIOError: If parent directory creation or exclusive write fails.
    """
    try:
        create_exclusive_text(path, content)
    except FileExistsError as exc:
        raise AuditInputError(f"audit output already exists: {path}") from exc
    except OSError as exc:
        raise AuditIOError(f"failed to write audit report {path}: {exc}") from exc
