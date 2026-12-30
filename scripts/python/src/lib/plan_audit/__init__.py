"""Deterministic read-only verifier for proposal-linked OpenCode plan snapshots.

Exports the PlanAuditError exception hierarchy; AuditStatus, FindingStatus,
CheckFamily, ManifestEntry, AuditDiagnostic, CheckResult, CollectorResult, and
AuditResult immutable models with wire serialization; ProposalFrontmatterDTO and
ProposalMetadata boundary models; SkillCollectorProtocol, HashFileProtocol, and
CatalogCollectProtocol for injectable collaborators; SHA-256 tree manifests and
snapshot drift verification; proposal structure, source-parity, task-graph, and
skill-assignment checks; Markdown report rendering and exclusive publishing; and
the top-level audit_plan orchestrator.
"""

from __future__ import annotations

from .diagnostics import make_diagnostic as make_diagnostic
from .diagnostics import rollup_status as rollup_status
from .errors import AuditInputError as AuditInputError
from .errors import AuditIOError as AuditIOError
from .errors import AuditOutputBoundaryError as AuditOutputBoundaryError
from .errors import PlanAuditError as PlanAuditError
from .manifest import build_tree_manifest as build_tree_manifest
from .manifest import check_snapshot_drift as check_snapshot_drift
from .manifest import combine_manifests as combine_manifests
from .manifest import sha256_bytes as sha256_bytes
from .manifest import sha256_json as sha256_json
from .models import COLLECTOR_COMMAND as COLLECTOR_COMMAND
from .models import PRECEDENCE as PRECEDENCE
from .models import AuditDiagnostic as AuditDiagnostic
from .models import AuditResult as AuditResult
from .models import AuditStatus as AuditStatus
from .models import CheckFamily as CheckFamily
from .models import CheckResult as CheckResult
from .models import CollectorResult as CollectorResult
from .models import FindingStatus as FindingStatus
from .models import ManifestEntry as ManifestEntry
from .models import serialize_audit_result as serialize_audit_result
from .path_match import bounded_path_matches as bounded_path_matches
from .proposal_dto import REQUIRED_FRONTMATTER as REQUIRED_FRONTMATTER
from .proposal_dto import VALID_READINESS as VALID_READINESS
from .proposal_dto import ProposalFrontmatterDTO as ProposalFrontmatterDTO
from .proposal_dto import ProposalMetadata as ProposalMetadata
from .proposal_headings import REQUIRED_H2S as REQUIRED_H2S
from .proposal_headings import check_proposal_headings as check_proposal_headings
from .proposal_headings import (
    extract_blocking_evidence_gaps as extract_blocking_evidence_gaps,
)
from .proposal_sources import check_proposal_sources as check_proposal_sources
from .proposal_sources import extract_internal_links as extract_internal_links
from .proposal_structure import check_proposal as check_proposal
from .protocols import CatalogCollectProtocol as CatalogCollectProtocol
from .protocols import HashFileProtocol as HashFileProtocol
from .protocols import SkillCollectorProtocol as SkillCollectorProtocol
from .render import render_audit_markdown as render_audit_markdown
from .render import write_audit_report as write_audit_report
from .runner import audit_plan as audit_plan
from .skill_checks import check_skills as check_skills
from .skill_collector import run_fresh_collector as run_fresh_collector
from .task_checks import check_tasks as check_tasks

__all__ = [
    "COLLECTOR_COMMAND",
    "PRECEDENCE",
    "REQUIRED_FRONTMATTER",
    "REQUIRED_H2S",
    "VALID_READINESS",
    "AuditDiagnostic",
    "AuditIOError",
    "AuditInputError",
    "AuditOutputBoundaryError",
    "AuditResult",
    "AuditStatus",
    "CatalogCollectProtocol",
    "CheckFamily",
    "CheckResult",
    "CollectorResult",
    "FindingStatus",
    "HashFileProtocol",
    "ManifestEntry",
    "PlanAuditError",
    "ProposalFrontmatterDTO",
    "ProposalMetadata",
    "SkillCollectorProtocol",
    "audit_plan",
    "bounded_path_matches",
    "build_tree_manifest",
    "check_proposal",
    "check_proposal_headings",
    "check_proposal_sources",
    "check_skills",
    "check_snapshot_drift",
    "check_tasks",
    "combine_manifests",
    "extract_blocking_evidence_gaps",
    "extract_internal_links",
    "make_diagnostic",
    "render_audit_markdown",
    "rollup_status",
    "run_fresh_collector",
    "serialize_audit_result",
    "sha256_bytes",
    "sha256_json",
    "write_audit_report",
]
