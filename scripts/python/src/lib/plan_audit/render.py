"""Markdown report rendering and exclusive atomic publishing for plan-audit."""

from __future__ import annotations

from pathlib import Path

from lib.shared.files import create_exclusive_text

from .models import AuditInputError, AuditResult


def render_audit_markdown(result: AuditResult) -> str:
    """Render one :class:`AuditResult` as deterministic Markdown."""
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
        f"- **Fresh Collector Digest:** `{digest}`"
        f" ({result.collector_count} records)",
        f"- **Manifest Entries:** {len(result.manifest)} regular files hashed",
        "",
        "## Overall Disposition",
        "",
        f"**{result.overall}**",
    ]

    for check in result.checks:
        lines.extend(
            ["", f"## {check.name}", "", f"- **Status:** `{check.status}`"]
        )
        if not check.diagnostics:
            lines.append("- No deterministic violations found.")
        for diag in check.diagnostics:
            lines.append(
                f"- **`{diag.finding_id}`** (`{diag.status}`) at "
                f"`{diag.location}` — expected {diag.expected}; observed "
                f"{diag.observed}. Impact: {diag.impact}."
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
        if diag.status in ("FAIL", "BLOCKED", "WARNING")
    ]
    if actionable:
        for diag in actionable:
            lines.append(
                f"- `{diag.finding_id}` -> `plan-writer` target "
                f"`{diag.location}` ({diag.impact})"
            )
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"


def write_audit_report(path: Path, content: str) -> None:
    """Atomically publish a new audit report without overwriting."""
    try:
        create_exclusive_text(path, content)
    except FileExistsError as exc:
        raise AuditInputError(f"report already exists: {path}") from exc
