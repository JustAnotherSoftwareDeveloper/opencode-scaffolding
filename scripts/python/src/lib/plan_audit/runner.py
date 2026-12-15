"""Read-only orchestrator for deterministic plan-audit verification."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from lib.shared.files import is_within, sha256_json

from .manifest import (
    build_tree_manifest,
    check_snapshot_drift,
    combine_manifests,
)
from .models import (
    AuditInputError,
    AuditResult,
    CollectorResult,
    rollup_status,
)
from .proposal_checks import check_proposal
from .render import render_audit_markdown, write_audit_report
from .skill_checks import check_skills, run_fresh_collector
from .task_checks import check_tasks


def audit_plan(
    *,
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None = None,
    workspace_root: Path | None = None,
    collector_runner: Callable[[Path], CollectorResult] | None = None,
    write_report: bool = False,
    repo_root: Path | None = None,
) -> AuditResult:
    """Run deterministic read-only checks on one plan/proposal snapshot."""
    root = (workspace_root or Path.cwd()).resolve()
    resolved_plan = (
        plan_dir if plan_dir.is_absolute() else root / plan_dir
    ).resolve()
    resolved_proposal = (
        proposal_dir if proposal_dir.is_absolute() else root / proposal_dir
    ).resolve()

    if not resolved_plan.is_dir():
        raise AuditInputError(f"plan directory not found: {resolved_plan}")
    if not resolved_proposal.is_dir():
        raise AuditInputError(
            f"proposal directory not found: {resolved_proposal}"
        )

    audit_root = (root / ".audit").resolve()
    resolved_output: Path | None = None
    if output_path is not None:
        resolved_output = (
            output_path if output_path.is_absolute() else root / output_path
        ).resolve()
    elif write_report:
        epoch_ms = time.time_ns() // 1_000_000
        resolved_output = audit_root / f"{epoch_ms}-{resolved_plan.name}.md"

    if resolved_output is not None:
        if not is_within(resolved_output, audit_root):
            raise AuditInputError(
                f"audit output must resolve under {audit_root}: "
                f"{resolved_output}"
            )
        if is_within(resolved_output, resolved_plan) or is_within(
            resolved_output, resolved_proposal
        ):
            raise AuditInputError(
                "audit output cannot lie inside audited trees"
            )
        if resolved_output.exists():
            raise AuditInputError(
                f"audit output already exists: {resolved_output}"
            )

    before_plan = build_tree_manifest(resolved_plan, "plan")
    before_proposal = build_tree_manifest(resolved_proposal, "proposal")
    before_all = combine_manifests(before_plan, before_proposal)

    proposal_check, metadata, evidence_gaps = check_proposal(
        resolved_proposal, before_plan, before_proposal
    )
    task_check, packet = check_tasks(resolved_plan, repo_root=repo_root)
    collector = (
        collector_runner(root)
        if collector_runner is not None
        else run_fresh_collector(root)
    )
    skill_check = check_skills(packet, collector)

    after_all = combine_manifests(
        build_tree_manifest(resolved_plan, "plan"),
        build_tree_manifest(resolved_proposal, "proposal"),
    )
    integrity = check_snapshot_drift(before_all, after_all)

    checks = [proposal_check, task_check, skill_check]
    overall = rollup_status(
        [*(c.status for c in checks), *(d.status for d in integrity)]
    )
    audit_id = f"audit-{sha256_json([before_all, collector.digest])[:12]}"
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    result = AuditResult(
        audit_id=audit_id,
        timestamp=timestamp,
        plan_dir=str(resolved_plan),
        proposal_dir=str(resolved_proposal),
        output_path=str(resolved_output) if resolved_output else None,
        overall=overall,
        proposal_metadata=metadata,
        checks=checks,
        integrity=integrity,
        manifest=before_all,
        collector_digest=collector.digest,
        collector_count=len(collector.items),
        evidence_gaps=evidence_gaps,
    )

    if write_report and resolved_output is not None:
        markdown = render_audit_markdown(result)
        write_audit_report(resolved_output, markdown)
        result = AuditResult(**{**result.__dict__, "report_markdown": markdown})

    return result
