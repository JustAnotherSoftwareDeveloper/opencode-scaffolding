"""Canonical Python rule engine orchestration for one skill workspace."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from .diagnostics import RuleId, sort_diagnostics
from .frontmatter import (
    check_body_nonempty,
    check_frontmatter,
    check_passive_role,
    check_step_shape,
)
from .links import check_links
from .references import check_cross_references
from .routes import check_disclosure_routes
from .scope import discover_workspace
from .scripts import check_no_stray_scripts

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from .diagnostics import Diagnostic
    from .scope import SkillWorkspace

IMPLEMENTED_RULES: Final[frozenset[RuleId]] = frozenset(RuleId)
EXTERNAL_RULES: Final[frozenset[str]] = frozenset({"PLACE-001", "TABLE-001"})
REVIEW_ONLY_RULES: Final[frozenset[str]] = frozenset(
    {"H1-001", "HEAD-001", "STEP-002", "DISC-002"}
)


def validate_workspace(
    workspace: SkillWorkspace,
    *,
    skills_root: Path | None = None,
    required_details: Iterable[str | Path] = (),
) -> tuple[Diagnostic, ...]:
    """Run every canonical Python rule against an already selected workspace.

    This single-workspace binding avoids rediscovering the filesystem so the checked
    documents and any emitted selected-path stream describe one coherent selection.

    Args:
        workspace: Already discovered skill workspace with cached document snapshots.
        skills_root: Optional skills inventory root for `REF-001` target resolution.
        required_details: Invocation-scoped detail paths that must have a route
            witness. File presence alone never creates a hard requirement.

    Returns:
        Deterministically sorted diagnostics. Errors indicate failure; warnings are
        advisory candidate routes.
    """
    diagnostics: list[Diagnostic] = []
    diagnostics.extend(check_frontmatter(workspace))
    diagnostics.extend(check_body_nonempty(workspace))
    diagnostics.extend(check_step_shape(workspace))
    diagnostics.extend(check_passive_role(workspace))
    diagnostics.extend(check_links(workspace))
    diagnostics.extend(check_cross_references(workspace, skills_root=skills_root))
    diagnostics.extend(
        check_disclosure_routes(workspace, required_details=tuple(required_details))
    )
    diagnostics.extend(check_no_stray_scripts(workspace))
    return sort_diagnostics(diagnostics)


def validate_skill_workspace(
    target: str | Path,
    *,
    skills_root: Path | None = None,
    required_details: Iterable[str | Path] = (),
) -> tuple[Diagnostic, ...]:
    """Discover a workspace from target and run every canonical Python rule.

    Args:
        target: Skill directory path or a file path inside a skill workspace.
        skills_root: Optional skills inventory root for `REF-001` target resolution.
        required_details: Invocation-scoped detail paths that must have a route
            witness.

    Returns:
        Deterministically sorted diagnostics. Errors indicate failure; warnings are
        advisory candidate routes.
    """
    workspace = discover_workspace(target)
    return validate_workspace(
        workspace,
        skills_root=skills_root,
        required_details=required_details,
    )
