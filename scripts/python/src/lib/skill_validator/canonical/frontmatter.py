"""FM-001, BODY-001, STEP-001, and ROLE-001 checks for one entrypoint.

The metadata contract is owned by ``lib.skill_metadata``; this module applies
it rather than duplicating its grammar. Only the entrypoint carries the class
step shape; explanatory lists in references are allowed.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from lib.skill_metadata import (
    SkillMetadata,
    SkillMetadataError,
    load_skill_metadata_schema,
    normalize_skill_metadata,
)

from .diagnostics import Diagnostic
from .markdown import mask_fenced_code, mask_html_comments, mask_inline_code
from .scope import SkillWorkspace, read_text

_ACTIVE_CLASSES = frozenset({"operation", "delegated", "inline"})
_PASSIVE_CLASSES = frozenset({"planning", "documentation"})
_CLASSES = _ACTIVE_CLASSES | _PASSIVE_CLASSES
_ORDERED_ITEM = re.compile(r"(?m)^ {0,3}\d+[.)][ \t]+\S")


@dataclass(frozen=True)
class ParsedEntrypoint:
    """Private parsed facts for one ``SKILL.md`` file."""

    text: str
    data: object | None
    profile: SkillMetadata | None
    profile_error: str | None
    body: str
    body_offset: int
    error: str | None


def parse_entrypoint(
    path: Path, *, root: Path | None = None
) -> ParsedEntrypoint | None:
    """Parse an entrypoint, returning None when it cannot be read safely.

    The real path must stay inside *root*, which defaults to the entrypoint's
    parent directory, before any read occurs.
    """
    text = read_text(path, root=root or path.parent)
    if text is None:
        return None
    if not text.startswith("---\n"):
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=text,
            body_offset=0,
            error="frontmatter must start with '---'",
        )
    end = text.find("\n---", 4)
    if end < 0:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body="",
            body_offset=len(text),
            error="frontmatter closing delimiter is missing",
        )
    body_offset = end + 4
    body = text[body_offset:]
    try:
        loaded = yaml.safe_load(text[4:end])
    except yaml.YAMLError as exc:
        return ParsedEntrypoint(
            text=text,
            data=None,
            profile=None,
            profile_error=None,
            body=body,
            body_offset=body_offset,
            error=f"frontmatter YAML parse error: {exc}",
        )
    data: object | None = (
        dict(loaded) if isinstance(loaded, Mapping) else loaded
    )
    profile: SkillMetadata | None = None
    profile_error: str | None = None
    if isinstance(data, Mapping):
        try:
            profile = normalize_skill_metadata(data)
        except (SkillMetadataError, TypeError) as exc:
            profile_error = str(exc)
    return ParsedEntrypoint(
        text=text,
        data=data,
        profile=profile,
        profile_error=profile_error,
        body=body,
        body_offset=body_offset,
        error=None,
    )


@lru_cache(maxsize=1)
def _schema_validator() -> Draft202012Validator:
    """Return the published metadata schema validator."""
    return Draft202012Validator(load_skill_metadata_schema())


def _schema_message(error: ValidationError) -> str:
    """Return one compact schema error message with its JSON path."""
    location = ".".join(str(part) for part in error.absolute_path)
    if location:
        return f"{location}: {error.message}"
    return error.message


def _schema_messages(data: Any) -> list[str]:
    """Return deterministic profile schema errors for *data*."""
    errors = list(_schema_validator().iter_errors(data))
    errors.sort(
        key=lambda item: (
            tuple(str(part) for part in item.absolute_path),
            item.message,
        )
    )
    return [_schema_message(error) for error in errors]


def _entrypoint_diagnostic(
    workspace: SkillWorkspace,
    rule: str,
    message: str,
    line: int | None = None,
) -> Diagnostic:
    """Build a diagnostic for the workspace entrypoint."""
    return Diagnostic(
        rule,
        "error",
        message,
        workspace.display(workspace.entrypoint),
        line,
    )


def check_frontmatter(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply FM-001 to the entrypoint profile and directory identity."""
    parsed = parse_entrypoint(workspace.entrypoint)
    if parsed is None:
        return [
            _entrypoint_diagnostic(
                workspace, "FM-001", "SKILL.md could not be read"
            )
        ]
    if parsed.error is not None:
        return [_entrypoint_diagnostic(workspace, "FM-001", parsed.error)]
    if not isinstance(parsed.data, Mapping):
        return [
            _entrypoint_diagnostic(
                workspace, "FM-001", "frontmatter must be a mapping"
            )
        ]
    diagnostics = [
        _entrypoint_diagnostic(workspace, "FM-001", message)
        for message in _schema_messages(parsed.data)
    ]
    if not diagnostics and parsed.profile_error is not None:
        diagnostics.append(
            _entrypoint_diagnostic(
                workspace,
                "FM-001",
                f"selection profile is invalid: {parsed.profile_error}",
            )
        )
    name = parsed.data.get("name")
    if isinstance(name, str) and name != workspace.root.name:
        diagnostics.append(
            _entrypoint_diagnostic(
                workspace,
                "FM-001",
                f"name '{name}' does not match directory "
                f"'{workspace.root.name}'",
            )
        )
    return diagnostics


def check_body_nonempty(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply BODY-001: the entrypoint body must not be empty."""
    parsed = parse_entrypoint(workspace.entrypoint)
    if parsed is None:
        return []
    if parsed.body.strip():
        return []
    return [
        _entrypoint_diagnostic(workspace, "BODY-001", "body must not be empty")
    ]


def _class_name(parsed: ParsedEntrypoint) -> str | None:
    """Return the valid class name from metadata, or None."""
    if parsed.profile is not None:
        return parsed.profile.skill_class
    if isinstance(parsed.data, Mapping):
        value = parsed.data.get("class")
        if isinstance(value, str) and value in _CLASSES:
            return value
    return None


def _line_in_body(parsed: ParsedEntrypoint, offset: int) -> int:
    """Return the one-based line number of a body offset."""
    return parsed.text.count("\n", 0, parsed.body_offset + offset) + 1


def check_step_shape(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply STEP-001 to the entrypoint class step shape.

    Numbered items inside fenced code, HTML comments, and inline code do not
    count. The check runs only on the entrypoint, so explanatory lists in
    reference documents are allowed.
    """
    parsed = parse_entrypoint(workspace.entrypoint)
    if parsed is None:
        return []
    class_name = _class_name(parsed)
    if class_name is None:
        return []
    live = mask_inline_code(mask_html_comments(mask_fenced_code(parsed.body)))
    match = _ORDERED_ITEM.search(live)
    if class_name in _ACTIVE_CLASSES and match is None:
        return [
            _entrypoint_diagnostic(
                workspace,
                "STEP-001",
                "active classes must define numbered execution steps",
            )
        ]
    if class_name in _PASSIVE_CLASSES and match is not None:
        return [
            _entrypoint_diagnostic(
                workspace,
                "STEP-001",
                "planning and documentation classes must not define "
                "execution steps",
                _line_in_body(parsed, match.start()),
            )
        ]
    return []


def check_passive_role(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Apply ROLE-001: passive classes use the reference selection role."""
    parsed = parse_entrypoint(workspace.entrypoint)
    if parsed is None or parsed.profile is None:
        return []
    profile = parsed.profile
    if (
        profile.skill_class in _PASSIVE_CLASSES
        and profile.selection.role != "reference"
    ):
        return [
            _entrypoint_diagnostic(
                workspace,
                "ROLE-001",
                "planning and documentation classes must use "
                "selection.role reference",
            )
        ]
    return []
