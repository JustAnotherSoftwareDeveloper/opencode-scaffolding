"""Canonical skill workspace validation engine and selected-path transport.

Exports SkillValidatorError, InvalidInputError, SelectionError,
ValidationFailureError, and ProducerError for domain failures; Diagnostic, RuleId,
Severity, and sort_diagnostics for rule reporting; LoadedDocument, SkillWorkspace,
discover_workspace, is_excluded_path, and is_markdown_file for pruned single-read
scope discovery; rule checks for FM-001, BODY-001, STEP-001, ROLE-001, LINK-001,
REF-001, ROUTE-001, and SCRIPT-001; validate_workspace and validate_skill_workspace
for full workspace runs; and transport primitives for NUL-delimited path emission.
"""

from __future__ import annotations

from .diagnostics import Diagnostic as Diagnostic
from .diagnostics import RuleId as RuleId
from .diagnostics import Severity as Severity
from .diagnostics import sort_diagnostics as sort_diagnostics
from .engine import EXTERNAL_RULES as EXTERNAL_RULES
from .engine import IMPLEMENTED_RULES as IMPLEMENTED_RULES
from .engine import REVIEW_ONLY_RULES as REVIEW_ONLY_RULES
from .engine import validate_skill_workspace as validate_skill_workspace
from .engine import validate_workspace as validate_workspace
from .errors import InvalidInputError as InvalidInputError
from .errors import ProducerError as ProducerError
from .errors import SelectionError as SelectionError
from .errors import SkillValidatorError as SkillValidatorError
from .errors import ValidationFailureError as ValidationFailureError
from .frontmatter import ParsedEntrypoint as ParsedEntrypoint
from .frontmatter import check_body_nonempty as check_body_nonempty
from .frontmatter import check_frontmatter as check_frontmatter
from .frontmatter import check_passive_role as check_passive_role
from .frontmatter import check_step_shape as check_step_shape
from .frontmatter import parse_entrypoint as parse_entrypoint
from .frontmatter import parse_entrypoint_text as parse_entrypoint_text
from .links import LinkResolution as LinkResolution
from .links import LinkStatus as LinkStatus
from .links import check_link_closure as check_link_closure
from .links import check_links as check_links
from .links import resolve_link as resolve_link
from .references import CanonicalReference as CanonicalReference
from .references import check_cross_references as check_cross_references
from .references import default_skills_root as default_skills_root
from .references import iter_canonical_references as iter_canonical_references
from .routes import RouteEvidence as RouteEvidence
from .routes import analyze_routes as analyze_routes
from .routes import check_disclosure_routes as check_disclosure_routes
from .scope import EXCLUDED_DIRECTORIES as EXCLUDED_DIRECTORIES
from .scope import EXCLUDED_NAME_SUFFIXES as EXCLUDED_NAME_SUFFIXES
from .scope import LoadedDocument as LoadedDocument
from .scope import SkillWorkspace as SkillWorkspace
from .scope import discover_workspace as discover_workspace
from .scope import is_excluded_path as is_excluded_path
from .scope import is_markdown_file as is_markdown_file
from .scripts import FORBIDDEN_SCRIPT_SUFFIXES as FORBIDDEN_SCRIPT_SUFFIXES
from .scripts import check_no_stray_scripts as check_no_stray_scripts
from .transport import AdapterResult as AdapterResult
from .transport import AdapterSelection as AdapterSelection
from .transport import encode_selected_paths as encode_selected_paths
from .transport import parse_require_list as parse_require_list
from .transport import resolve_effective_root as resolve_effective_root
from .transport import resolve_reference_inventory as resolve_reference_inventory
from .transport import resolve_skill_path as resolve_skill_path
from .transport import run_adapter as run_adapter
from .transport import select_documents as select_documents
from .transport import select_workspace as select_workspace
from .transport import write_selected_paths as write_selected_paths

__all__ = [
    "EXCLUDED_DIRECTORIES",
    "EXCLUDED_NAME_SUFFIXES",
    "EXTERNAL_RULES",
    "FORBIDDEN_SCRIPT_SUFFIXES",
    "IMPLEMENTED_RULES",
    "REVIEW_ONLY_RULES",
    "AdapterResult",
    "AdapterSelection",
    "CanonicalReference",
    "Diagnostic",
    "InvalidInputError",
    "LinkResolution",
    "LinkStatus",
    "LoadedDocument",
    "ParsedEntrypoint",
    "ProducerError",
    "RouteEvidence",
    "RuleId",
    "SelectionError",
    "Severity",
    "SkillValidatorError",
    "SkillWorkspace",
    "ValidationFailureError",
    "analyze_routes",
    "check_body_nonempty",
    "check_cross_references",
    "check_disclosure_routes",
    "check_frontmatter",
    "check_link_closure",
    "check_links",
    "check_no_stray_scripts",
    "check_passive_role",
    "check_step_shape",
    "default_skills_root",
    "discover_workspace",
    "encode_selected_paths",
    "is_excluded_path",
    "is_markdown_file",
    "iter_canonical_references",
    "parse_entrypoint",
    "parse_entrypoint_text",
    "parse_require_list",
    "resolve_effective_root",
    "resolve_link",
    "resolve_reference_inventory",
    "resolve_skill_path",
    "run_adapter",
    "select_documents",
    "select_workspace",
    "sort_diagnostics",
    "validate_skill_workspace",
    "validate_workspace",
    "write_selected_paths",
]
