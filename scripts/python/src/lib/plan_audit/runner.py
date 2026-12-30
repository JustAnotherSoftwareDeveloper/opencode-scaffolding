"""Read-only orchestrator for deterministic plan-audit verification."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import SystemClock, is_within

from .errors import AuditInputError, AuditOutputBoundaryError
from .manifest import (
    build_tree_manifest,
    check_snapshot_drift,
    combine_manifests,
    sha256_json,
)
from .models import AuditResult, rollup_status
from .proposal_structure import check_proposal
from .render import render_audit_markdown, write_audit_report
from .skill_checks import check_skills, run_fresh_collector
from .task_checks import check_tasks

if TYPE_CHECKING:
    from lib.fs import Clock

    from .protocols import SkillCollectorProtocol


def audit_plan(
    *,
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None = None,
    workspace_root: Path | None = None,
    collector: SkillCollectorProtocol | None = None,
    clock: Clock | None = None,
    write_report: bool = False,
    repo_root: Path | None = None,
) -> AuditResult:
    """Run deterministic read-only checks on one proposal-linked plan snapshot.

    Hashes both audited directories before and after verification to detect
    mid-audit mutation, enforces `.audit/` output containment, and writes new
    Markdown reports atomically via exclusive file creation.

    Args:
        plan_dir: Plan snapshot directory containing `tasks.json`.
        proposal_dir: Authoritative proposal baseline directory containing
            `PROPOSAL.md`.
        output_path: Optional destination report path under repository `.audit/`.
        workspace_root: Optional repository root directory (defaults to CWD).
        collector: Optional injectable fresh skill collector protocol.
        clock: Optional injectable UTC clock for deterministic timestamps and
            auto-named report filenames.
        write_report: When True, render and exclusively write the Markdown report.
        repo_root: Optional OpenCode repository root override for schema loading.

    Returns:
        Immutable AuditResult summarizing all checks, integrity findings,
        manifest entries, and optional rendered report Markdown.

    Raises:
        AuditInputError: If input directories are missing or the target report
            file already exists.
        AuditOutputBoundaryError: If output_path escapes repository `.audit/`
            or lies inside either audited directory.
        AuditIOError: If snapshot hashing or report writing fails unexpectedly.
    """
    root = (workspace_root or Path.cwd()).resolve()
    resolved_plan = (plan_dir if plan_dir.is_absolute() else root / plan_dir).resolve()
    resolved_proposal = (
        proposal_dir if proposal_dir.is_absolute() else root / proposal_dir
    ).resolve()

    if not resolved_plan.is_dir():
        raise AuditInputError(f"plan directory not found: {resolved_plan}")
    if not resolved_proposal.is_dir():
        raise AuditInputError(f"proposal directory not found: {resolved_proposal}")

    active_clock: Clock = clock if clock is not None else SystemClock()
    audit_root = (root / ".audit").resolve()
    resolved_output: Path | None = None
    if output_path is not None:
        resolved_output = (
            output_path if output_path.is_absolute() else root / output_path
        ).resolve()
    elif write_report:
        epoch_ms = active_clock.now_epoch_ms()
        resolved_output = audit_root / f"{epoch_ms}-{resolved_plan.name}.md"

    if resolved_output is not None:
        if not is_within(resolved_output, audit_root):
            raise AuditOutputBoundaryError(
                f"audit output must resolve under {audit_root}: {resolved_output}"
            )
        if is_within(resolved_output, resolved_plan) or is_within(
            resolved_output, resolved_proposal
        ):
            raise AuditOutputBoundaryError(
                "audit output cannot lie inside audited trees"
            )

    before_plan = build_tree_manifest(resolved_plan, "plan")
    before_proposal = build_tree_manifest(resolved_proposal, "proposal")
    before_all = combine_manifests(before_plan, before_proposal)

    proposal_check, metadata, evidence_gaps = check_proposal(
        resolved_proposal, before_plan, before_proposal
    )
    task_check, packet = check_tasks(resolved_plan, repo_root=repo_root)
    collector_result = (
        collector(root) if collector is not None else run_fresh_collector(root)
    )
    skill_check = check_skills(packet, collector_result)

    after_all = combine_manifests(
        build_tree_manifest(resolved_plan, "plan"),
        build_tree_manifest(resolved_proposal, "proposal"),
    )
    integrity = check_snapshot_drift(before_all, after_all)

    checks = (proposal_check, task_check, skill_check)
    overall = rollup_status(
        [*(check.status for check in checks), *(diag.status for diag in integrity)]
    )
    before_wire = [entry.to_dict() for entry in before_all]
    audit_id = f"audit-{sha256_json([before_wire, collector_result.digest])[:12]}"
    timestamp = active_clock.now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")

    result = AuditResult(
        audit_id=audit_id,
        timestamp=timestamp,
        plan_dir=str(resolved_plan),
        proposal_dir=str(resolved_proposal),
        output_path=str(resolved_output) if resolved_output is not None else None,
        overall=overall,
        proposal_metadata=metadata,
        checks=checks,
        integrity=integrity,
        manifest=before_all,
        collector_digest=collector_result.digest,
        collector_count=len(collector_result.items),
        evidence_gaps=evidence_gaps,
    )

    if write_report and resolved_output is not None:
        markdown = render_audit_markdown(result)
        write_audit_report(resolved_output, markdown)
        result = replace(result, report_markdown=markdown)

    return result
