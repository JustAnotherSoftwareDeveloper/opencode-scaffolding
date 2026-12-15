"""Canonical Python rule engine for skill disclosure validation.

Rule ownership in this package:

- ``FM-001`` frontmatter, profile schema, name-directory match, and class:
  :mod:`frontmatter`
- ``BODY-001`` nonempty body: :mod:`frontmatter`
- ``STEP-001`` numbered class shape outside code and comments:
  :mod:`frontmatter`
- ``ROLE-001`` passive reference role: :mod:`frontmatter`
- ``LINK-001`` realpath-contained relative linked file existence:
  :mod:`links`
- ``REF-001`` canonical cross-skill reference grammar: :mod:`references`
- ``ROUTE-001`` disclosure route witnesses: :mod:`routes`
- ``SCRIPT-001`` centralized-only script placement (zero executable scripts
  under ``skills/<name>/``): :mod:`scripts`

``PLACE-001`` and ``TABLE-001`` are intentionally absent; the Bun skill
profile owns them. Voice, description-prefix, and examples-heading checks are
also intentionally absent. H1 style, heading style, duplicate numbering,
anchors, length, duplication, and semantic discoverability remain review-only
and are not implemented here. No shared serialized AST is produced.

Scope is one skill workspace: its entrypoint and applicable nonexcluded
workspace disclosure Markdown, including unlinked and nested documents. No
repository-wide walk selects local sources. Templates, schemas, fixtures,
generated files, assets, examples, and vendor internals are excluded from the
disclosure scope; a live link to an excluded file still closes under
``LINK-001``, and non-Markdown targets are not route candidates.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from .diagnostics import Diagnostic, Severity, sort_diagnostics
from .frontmatter import (
    check_body_nonempty,
    check_frontmatter,
    check_passive_role,
    check_step_shape,
)
from .links import check_link_closure
from .references import check_cross_references
from .routes import (
    RouteEvidence,
    analyze_routes,
    check_disclosure_routes,
)
from .scope import SkillWorkspace, discover_workspace
from .scripts import FORBIDDEN_SCRIPT_SUFFIXES, check_no_stray_scripts

IMPLEMENTED_RULES = frozenset(
    {
        "FM-001",
        "BODY-001",
        "STEP-001",
        "ROLE-001",
        "LINK-001",
        "REF-001",
        "ROUTE-001",
        "SCRIPT-001",
    }
)
EXTERNAL_RULES = frozenset({"PLACE-001", "TABLE-001"})
REVIEW_ONLY_RULES = frozenset(
    {
        "H1-001",
        "HEAD-001",
        "STEP-002",
        "DISC-002",
    }
)

__all__ = [
    "EXTERNAL_RULES",
    "FORBIDDEN_SCRIPT_SUFFIXES",
    "IMPLEMENTED_RULES",
    "REVIEW_ONLY_RULES",
    "Diagnostic",
    "RouteEvidence",
    "Severity",
    "SkillWorkspace",
    "analyze_routes",
    "check_body_nonempty",
    "check_cross_references",
    "check_disclosure_routes",
    "check_frontmatter",
    "check_link_closure",
    "check_no_stray_scripts",
    "check_passive_role",
    "check_step_shape",
    "discover_workspace",
    "sort_diagnostics",
    "validate_skill_workspace",
    "validate_workspace",
]


def validate_workspace(
    workspace: SkillWorkspace,
    *,
    skills_root: Path | None = None,
    required_details: Iterable[str | Path] = (),
) -> tuple[Diagnostic, ...]:
    """Run every canonical Python rule for one already selected workspace.

    This is the single-worker binding used by callers that have already
    resolved the workspace and its document set, such as the selected-path
    transport. It deliberately does not rediscover the workspace from a path,
    so the checked documents and the emitted stream describe one selection.

    Args:
        workspace: The selected skill workspace.
        skills_root: Optional skills inventory root for REF-001 targets.
        required_details: Invocation-scoped details that must have a route
            witness. File presence alone never creates a hard requirement.

    Returns:
        Deterministic diagnostics. Errors indicate failure; warnings are
        advisory candidate routes.
    """
    diagnostics: list[Diagnostic] = []
    diagnostics.extend(check_frontmatter(workspace))
    diagnostics.extend(check_body_nonempty(workspace))
    diagnostics.extend(check_step_shape(workspace))
    diagnostics.extend(check_passive_role(workspace))
    diagnostics.extend(check_link_closure(workspace))
    diagnostics.extend(
        check_cross_references(workspace, skills_root=skills_root)
    )
    diagnostics.extend(
        check_disclosure_routes(
            workspace, required_details=tuple(required_details)
        )
    )
    diagnostics.extend(check_no_stray_scripts(workspace))
    return sort_diagnostics(diagnostics)


def validate_skill_workspace(
    target: str | Path,
    *,
    skills_root: Path | None = None,
    required_details: Iterable[str | Path] = (),
) -> tuple[Diagnostic, ...]:
    """Select a workspace from *target* and run every canonical Python rule.

    Args:
        target: A skill directory or a file inside the skill workspace.
        skills_root: Optional skills inventory root for REF-001 targets.
        required_details: Invocation-scoped details that must have a route
            witness. File presence alone never creates a hard requirement.

    Returns:
        Deterministic diagnostics. Errors indicate failure; warnings are
        advisory candidate routes.
    """
    workspace = discover_workspace(target)
    return validate_workspace(
        workspace,
        skills_root=skills_root,
        required_details=required_details,
    )
