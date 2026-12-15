"""Deterministic read-only verifier for proposal-linked plan snapshots."""

from __future__ import annotations

from .manifest import (
    build_tree_manifest,
    check_snapshot_drift,
    combine_manifests,
)
from .models import (
    COLLECTOR_COMMAND,
    PRECEDENCE,
    AuditDiagnostic,
    AuditInputError,
    AuditResult,
    CheckResult,
    CollectorResult,
    make_diagnostic,
    rollup_status,
)
from .proposal_checks import (
    REQUIRED_FRONTMATTER,
    REQUIRED_H2S,
    VALID_READINESS,
    check_proposal,
    parse_frontmatter,
)
from .render import render_audit_markdown, write_audit_report
from .runner import audit_plan
from .skill_checks import check_skills, run_fresh_collector
from .task_checks import bounded_path_matches, check_tasks

__all__ = [
    "COLLECTOR_COMMAND",
    "PRECEDENCE",
    "REQUIRED_FRONTMATTER",
    "REQUIRED_H2S",
    "VALID_READINESS",
    "AuditDiagnostic",
    "AuditInputError",
    "AuditResult",
    "CheckResult",
    "CollectorResult",
    "audit_plan",
    "bounded_path_matches",
    "build_tree_manifest",
    "check_proposal",
    "check_skills",
    "check_snapshot_drift",
    "check_tasks",
    "combine_manifests",
    "make_diagnostic",
    "parse_frontmatter",
    "render_audit_markdown",
    "rollup_status",
    "run_fresh_collector",
    "write_audit_report",
]
