"""FM-001, BODY-001, STEP-001, and ROLE-001 checks for one skill entrypoint.

Frontmatter parsing is delegated to `lib.markdown.parse_frontmatter` and metadata
contract validation is delegated to `lib.skill_metadata`. Only the `SKILL.md`
entrypoint carries the class step-shape rule; explanatory lists in references pass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from lib.fs import FileBoundaryError, FileReadError, read_utf8_text
from lib.markdown import (
    FrontmatterError,
    mask_inline_code,
    parse_frontmatter,
    prose_text,
)
from lib.skill_metadata import (
    SkillClass,
    SkillMetadataError,
    SkillRole,
    normalize_skill_metadata,
    validate_selection_schema,
)

from .diagnostics import Diagnostic, RuleId, Severity

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from lib.skill_metadata import SchemaIssue, SkillMetadata

    from .scope import SkillWorkspace

_ORDERED_ITEM = re.compile(r"(?m)^ {0,3}\d+[.)][ \t]+\S")


@dataclass(frozen=True, slots=True, kw_only=True)
class ParsedEntrypoint:
    """Parsed frontmatter, normalized profile, and body facts for one `SKILL.md`.

    Attributes:
        text: Full UTF-8 text of the entrypoint file.
        data: Read-only top-level frontmatter mapping, or None on parse failure.
        profile: Validated SkillMetadata domain model, or None when invalid.
        profile_error: Metadata normalization error message, or None when valid.
        body: Markdown body following the closing delimiter, or None when frontmatter
            parsing failed before a body boundary could be determined.
        body_offset: Zero-based character offset where body begins in text.
        error: Frontmatter structural or YAML parse error message, or None.
    """

    text: str
    data: Mapping[str, object] | None
    profile: SkillMetadata | None
    profile_error: str | None
    body: str | None
    body_offset: int
    error: str | None


def parse_entrypoint_text(text: str) -> ParsedEntrypoint:
    """Parse raw `SKILL.md` text into frontmatter, metadata profile, and body facts.

    Args:
        text: Decoded UTF-8 content of a `SKILL.md` file.

    Returns:
        Frozen ParsedEntrypoint containing parsed data, normalized profile, or error
        details without raising on malformed user content.
    """
    try:
        frontmatter = parse_frontmatter(text)
    except FrontmatterError as exc:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=None,
            body_offset=len(text),
            error=str(exc),
        )
    if frontmatter.data is None:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=frontmatter.body,
            body_offset=frontmatter.body_offset,
            error="frontmatter must start with '---'",
        )

    profile: SkillMetadata | None = None
    profile_error: str | None = None
    try:
        profile = normalize_skill_metadata(frontmatter.data)
    except (SkillMetadataError, TypeError) as exc:
        profile_error = str(exc)

    return ParsedEntrypoint(
        text=text,
        data=frontmatter.data,
        profile=profile,
        profile_error=profile_error,
        body=frontmatter.body,
        body_offset=frontmatter.body_offset,
        error=None,
    )


def parse_entrypoint(
    path: Path,
    *,
    root: Path | None = None,
) -> ParsedEntrypoint | None:
    """Read and parse a contained `SKILL.md` file, returning None if unreadable.

    Args:
        path: Path to the `SKILL.md` file to inspect.
        root: Optional enclosing directory boundary; defaults to the file's parent.

    Returns:
        ParsedEntrypoint when the file is contained and readable UTF-8, else None.
    """
    boundary = root if root is not None else path.parent
    try:
        text = read_utf8_text(path, root=boundary)
    except (FileBoundaryError, FileReadError):
        return None
    return parse_entrypoint_text(text)


def _parse_workspace_entrypoint(workspace: SkillWorkspace) -> ParsedEntrypoint | None:
    loaded = workspace.read_document(workspace.entrypoint)
    if loaded.text is None:
        return None
    return parse_entrypoint_text(loaded.text)


def _format_schema_issue(issue: SchemaIssue) -> str:
    location = ".".join(issue.path)
    return f"{location}: {issue.message}" if location else issue.message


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
    if parsed.error is not None:
        return [_entrypoint_diagnostic(workspace, RuleId.FM_001, parsed.error)]
    if parsed.data is None:
        return [
            _entrypoint_diagnostic(
                workspace,
                RuleId.FM_001,
                "frontmatter must be a mapping",
            )
        ]

    issues = validate_selection_schema(parsed.data)
    diagnostics = [
        _entrypoint_diagnostic(workspace, RuleId.FM_001, _format_schema_issue(issue))
        for issue in issues
    ]
    if not diagnostics and parsed.profile_error is not None:
        diagnostics.append(
            _entrypoint_diagnostic(
                workspace,
                RuleId.FM_001,
                f"selection profile is invalid: {parsed.profile_error}",
            )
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
    if parsed is None or parsed.body is None:
        return []
    if parsed.body.strip():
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
