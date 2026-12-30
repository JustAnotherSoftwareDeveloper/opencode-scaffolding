"""FM-001, BODY-001, STEP-001, and ROLE-001 checks for one skill entrypoint.

Metadata schema and semantic validation delegate to the unified `lib.skill_metadata`
pipeline; entrypoint parsing lives in `.entrypoint`. Only the `SKILL.md` entrypoint
carries the class step-shape rule; explanatory lists in references pass.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from lib.markdown import mask_inline_code, prose_text
from lib.skill_metadata import SkillClass, SkillRole, collect_metadata_errors

from .diagnostics import Diagnostic, RuleId, Severity
from .entrypoint import parse_entrypoint_text

if TYPE_CHECKING:
    from .entrypoint import ParsedEntrypoint
    from .scope import SkillWorkspace

_ORDERED_ITEM = re.compile(r"(?m)^ {0,3}\d+[.)][ \t]+\S")


def _parse_workspace_entrypoint(workspace: SkillWorkspace) -> ParsedEntrypoint | None:
    loaded = workspace.read_document(workspace.entrypoint)
    if loaded.text is None:
        return None
    return parse_entrypoint_text(loaded.text)


def _entrypoint_diagnostic(
    workspace: SkillWorkspace,
    rule: RuleId,
    message: str,
    line: int | None = None,
) -> Diagnostic:
    return Diagnostic(
        rule=rule,
        severity=Severity.ERROR,
        message=message,
        path=workspace.display(workspace.entrypoint),
        line=line,
    )


def check_frontmatter(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply `FM-001` to the entrypoint frontmatter, schema, and directory identity.

    Uses the unified `lib.skill_metadata` pipeline (Draft-2020-12 schema plus
    `SkillMetadataDTO` semantic rules) so `check-skill` and `validate-skill-meta`
    enforce one canonical contract.

    Args:
        workspace: Selected skill workspace to validate.

    Returns:
        List of `FM-001` error diagnostics (empty when valid).
    """
    parsed = _parse_workspace_entrypoint(workspace)
    if parsed is None:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.FM_001,
                "SKILL.md could not be read",
            )
        ]
    if parsed.error is not None or parsed.data is None:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.FM_001,
                parsed.error or "frontmatter must be a mapping",
            )
        ]

    diagnostics: list[Diagnostic] = []
    if parsed.profile is None:
        diagnostics.extend(
            _entrypoint_diagnostic(workspace, RuleId.FM_001, issue)
            for issue in collect_metadata_errors(parsed.data)
        )
    name = parsed.data.get("name")
    if isinstance(name, str) and name != workspace.root.name:
        diagnostics.append(
            _entrypoint_diagnostic(
                workspace,
                RuleId.FM_001,
                f"name '{name}' does not match directory '{workspace.root.name}'",
            )
        )
    return diagnostics


def check_body_nonempty(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply `BODY-001`: verify the entrypoint Markdown body is non-empty.

    Args:
        workspace: Selected skill workspace to validate.

    Returns:
        List containing a `BODY-001` diagnostic when the body is blank, else empty.
    """
    parsed = _parse_workspace_entrypoint(workspace)
    if parsed is None or parsed.body is None or parsed.body.strip():
        return []
    return [
        _entrypoint_diagnostic(
            workspace,
            RuleId.BODY_001,
            "body must not be empty",
        )
    ]


def _resolve_skill_class(parsed: ParsedEntrypoint) -> SkillClass | None:
    if parsed.profile is not None:
        return parsed.profile.skill_class
    if parsed.data is None:
        return None
    raw_class = parsed.data.get("class")
    if not isinstance(raw_class, str):
        return None
    try:
        return SkillClass(raw_class)
    except ValueError:
        return None


def _line_in_body(parsed: ParsedEntrypoint, offset: int) -> int:
    return parsed.text.count("\n", 0, parsed.body_offset + offset) + 1


def check_step_shape(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply `STEP-001`: enforce numbered step presence for active vs. passive classes.

    Numbered items inside fenced code blocks, HTML comments, and inline code spans are
    ignored. Only the entrypoint is checked so explanatory numbered lists in reference
    documents remain permitted.

    Args:
        workspace: Selected skill workspace to validate.

    Returns:
        List containing a `STEP-001` diagnostic on class/step mismatch, else empty.
    """
    parsed = _parse_workspace_entrypoint(workspace)
    if parsed is None or parsed.body is None:
        return []
    skill_class = _resolve_skill_class(parsed)
    if skill_class is None:
        return []
    live = mask_inline_code(prose_text(parsed.body))
    match = _ORDERED_ITEM.search(live)
    if skill_class.is_active and match is None:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.STEP_001,
                "active classes must define numbered execution steps",
            )
        ]
    if skill_class.is_passive and match is not None:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.STEP_001,
                "planning and documentation classes must not define execution steps",
                _line_in_body(parsed, match.start()),
            )
        ]
    return []


def check_passive_role(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply `ROLE-001`: require passive classes to declare `selection.role: reference`.

    Args:
        workspace: Selected skill workspace to validate.

    Returns:
        List containing a `ROLE-001` diagnostic on role mismatch, else empty.
    """
    parsed = _parse_workspace_entrypoint(workspace)
    if parsed is None or parsed.profile is None:
        return []
    profile = parsed.profile
    if profile.skill_class.is_passive and profile.selection.role != SkillRole.REFERENCE:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.ROLE_001,
                "planning and documentation classes must use selection.role reference",
            )
        ]
    return []
