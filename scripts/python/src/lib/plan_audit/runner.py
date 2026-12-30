"""Read-only orchestrator for deterministic plan-audit verification."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import FileReadError, SystemClock, is_within, resolve_path

from .diagnostics import make_diagnostic, rollup_status
from .errors import AuditInputError, AuditOutputBoundaryError
from .manifest import (
    build_tree_manifest,
    check_snapshot_drift,
    combine_manifests,
    sha256_json,
)
from .models import AuditResult, AuditStatus, CheckFamily, FindingStatus
from .proposal_structure import check_proposal
from .render import render_audit_markdown, write_audit_report
from .skill_checks import check_skills
from .skill_collector import run_fresh_collector
from .task_checks import check_tasks

if TYPE_CHECKING:
    from lib.fs import Clock

    from .protocols import SkillCollectorProtocol


@dataclass(frozen=True, slots=True, kw_only=True)
class _ResolvedAuditPaths:
    """Validated resolved paths for a single plan-audit invocation."""

    workspace_root: Path
    plan_dir: Path
    proposal_dir: Path
    output_path: Path | None


def _blocked_path_result(
    plan_dir: Path,
    proposal_dir: Path,
    location: str,
    error: FileReadError,
    active_clock: Clock,
) -> AuditResult:
    diag = make_diagnostic(
        CheckFamily.INTEGRITY,
        FindingStatus.BLOCKED,
        "PATH-UNRESOLVABLE",
        location,
        "resolvable filesystem path",
        str(error),
        "path resolution failed (for example, symlink loop)",
    )
    return AuditResult(
        audit_id=f"audit-{sha256_json([location, str(error)])[:12]}",
        timestamp=active_clock.now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
        plan_dir=str(plan_dir),
        proposal_dir=str(proposal_dir),
        output_path=None,
        overall=AuditStatus.BLOCKED,
        integrity=(diag,),
    )


def _resolve_output_target(
    *,
    root: Path,
    resolved_plan: Path,
    resolved_proposal: Path,
    output_path: Path | None,
    write_report: bool,
    active_clock: Clock,
) -> Path | None:
    audit_root = resolve_path(root / ".audit")
    resolved_output: Path | None = None
    if output_path is not None:
        candidate = output_path if output_path.is_absolute() else root / output_path
        resolved_output = resolve_path(candidate)
    elif write_report:
        epoch_ms = active_clock.now_epoch_ms()
        resolved_output = audit_root / f"{epoch_ms}-{resolved_plan.name}.md"

    if resolved_output is None:
        return None
    if not is_within(resolved_output, audit_root):
        raise AuditOutputBoundaryError(
            f"audit output must resolve under {audit_root}: {resolved_output}"
        )
    if is_within(resolved_output, resolved_plan) or is_within(
        resolved_output, resolved_proposal
    ):
        raise AuditOutputBoundaryError("audit output cannot lie inside audited trees")
    return resolved_output


def _resolve_audit_inputs(
    *,
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None,
    workspace_root: Path | None,
    write_report: bool,
    active_clock: Clock,
) -> _ResolvedAuditPaths | AuditResult:
    try:
        root = resolve_path(workspace_root or Path.cwd())
        resolved_plan = resolve_path(
            plan_dir if plan_dir.is_absolute() else root / plan_dir
        )
        resolved_proposal = resolve_path(
            proposal_dir if proposal_dir.is_absolute() else root / proposal_dir
        )
    except FileReadError as exc:
        return _blocked_path_result(
            plan_dir, proposal_dir, str(exc.path), exc, active_clock
        )

    if not resolved_plan.is_dir():
        raise AuditInputError(f"plan directory not found: {resolved_plan}")
    if not resolved_proposal.is_dir():
        raise AuditInputError(f"proposal directory not found: {resolved_proposal}")

    try:
        resolved_output = _resolve_output_target(
            root=root,
            resolved_plan=resolved_plan,
            resolved_proposal=resolved_proposal,
            output_path=output_path,
            write_report=write_report,
            active_clock=active_clock,
        )
    except FileReadError as exc:
        return _blocked_path_result(
            resolved_plan, resolved_proposal, str(exc.path), exc, active_clock
        )

    return _ResolvedAuditPaths(
        workspace_root=root,
        plan_dir=resolved_plan,
        proposal_dir=resolved_proposal,
        output_path=resolved_output,
    )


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
    Markdown reports atomically via exclusive file creation. Symlink cycles
    encountered during path resolution return a structured `BLOCKED` AuditResult.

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
    active_clock: Clock = clock if clock is not None else SystemClock()
    resolved = _resolve_audit_inputs(
        plan_dir=plan_dir,
        proposal_dir=proposal_dir,
        output_path=output_path,
        workspace_root=workspace_root,
        write_report=write_report,
        active_clock=active_clock,
    )
    if isinstance(resolved, AuditResult):
        return resolved

    before_plan = build_tree_manifest(resolved.plan_dir, "plan")
    before_proposal = build_tree_manifest(resolved.proposal_dir, "proposal")
    before_all = combine_manifests(before_plan, before_proposal)

    proposal_check, metadata, evidence_gaps = check_proposal(
        resolved.proposal_dir, before_plan, before_proposal
    )
    task_check, packet = check_tasks(resolved.plan_dir, repo_root=repo_root)
    collector_result = (
        collector(resolved.workspace_root)
        if collector is not None
        else run_fresh_collector(resolved.workspace_root)
    )
    skill_check = check_skills(packet, collector_result)

    after_all = combine_manifests(
        build_tree_manifest(resolved.plan_dir, "plan"),
        build_tree_manifest(resolved.proposal_dir, "proposal"),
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
        plan_dir=str(resolved.plan_dir),
        proposal_dir=str(resolved.proposal_dir),
        output_path=(
            str(resolved.output_path) if resolved.output_path is not None else None
        ),
        overall=overall,
        proposal_metadata=metadata,
        checks=checks,
        integrity=integrity,
        manifest=before_all,
        collector_digest=collector_result.digest,
        collector_count=len(collector_result.items),
        evidence_gaps=evidence_gaps,
    )

    if write_report and resolved.output_path is not None:
        markdown = render_audit_markdown(result)
        write_audit_report(resolved.output_path, markdown)
        result = replace(result, report_markdown=markdown)

    return result
