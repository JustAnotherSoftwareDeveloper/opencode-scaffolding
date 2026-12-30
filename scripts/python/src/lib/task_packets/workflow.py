"""Pure workflow orchestration helpers for validate-task-structure."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import FileReadError, read_utf8_text
from lib.json_schema import SchemaError, load_schema

from .autofix import auto_fix_task_structure
from .models import ValidationOutcome, ValidationStatus
from .validate import validate

if TYPE_CHECKING:
    from collections.abc import Mapping


def _resolve_input_source(
    *,
    file_path: Path | None,
    state_file: Path | None,
    stdin_text: str | None,
    auto_fix_enabled: bool,
) -> Path | str | ValidationOutcome:
    if state_file is not None and (stdin_text is not None or file_path is not None):
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message=(
                "--state-file is mutually exclusive with file_path and --stdin."
            ),
        )
    if stdin_text is not None and file_path is not None:
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message="specify either a file path or --stdin, not both.",
        )
    if state_file is None and stdin_text is None and file_path is None:
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message="provide a file path, --stdin, or --state-file.",
        )
    if auto_fix_enabled and state_file is None:
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message="--auto-fix requires --state-file.",
        )
    if state_file is not None:
        return state_file
    if file_path is not None:
        return file_path
    return stdin_text if stdin_text is not None else ""


def _run_autofix_step(
    state_file: Path,
    schema: Mapping[str, object],
) -> ValidationOutcome:
    try:
        fix_result = auto_fix_task_structure(state_file, schema)
    except json.JSONDecodeError as exc:
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message=f"auto-fix failed: {exc}",
        )
    except (FileReadError, SchemaError, OSError) as exc:
        return ValidationOutcome(
            status=ValidationStatus.ENVIRONMENT_ERROR,
            error_message=f"auto-fix failed: {exc}",
        )
    status = ValidationStatus.VALID if fix_result.valid else ValidationStatus.INVALID
    return ValidationOutcome(status=status, payload=fix_result.to_payload())


def validate_task_structure_payload(
    raw_text: str,
    schema: Mapping[str, object],
) -> ValidationOutcome:
    """Decode raw JSON text and validate it against a loaded task-packet schema.

    Args:
        raw_text: UTF-8 JSON text representing a candidate task packet.
        schema: Parsed Draft-07 task-packet JSON Schema mapping.

    Returns:
        ValidationOutcome carrying VALID/INVALID payload or error details.
    """
    try:
        parsed: object = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return ValidationOutcome(
            status=ValidationStatus.USAGE_ERROR,
            error_message=f"invalid JSON input: {exc}",
        )

    try:
        valid, errors = validate(parsed, schema)
    except SchemaError as exc:
        return ValidationOutcome(
            status=ValidationStatus.ENVIRONMENT_ERROR,
            error_message=f"failed to load schema: {exc}",
        )

    if valid:
        return ValidationOutcome(
            status=ValidationStatus.VALID,
            payload={"valid": True},
        )
    return ValidationOutcome(
        status=ValidationStatus.INVALID,
        payload={"valid": False, "errors": errors},
    )


def run_validate_task_structure(
    *,
    schema_path: Path,
    file_path: Path | None = None,
    state_file: Path | None = None,
    stdin_text: str | None = None,
    auto_fix_enabled: bool = False,
) -> ValidationOutcome:
    """Execute the pure validate-task-structure workflow without CLI I/O.

    Args:
        schema_path: Path to the Draft-07 task-packet JSON Schema file.
        file_path: Optional positional input JSON file path.
        state_file: Optional state file path (required for auto-fix).
        stdin_text: Optional JSON text already read from standard input.
        auto_fix_enabled: Whether to run skills-only auto-fix on state_file.

    Returns:
        ValidationOutcome describing status, stdout payload, or stderr message.
    """
    source = _resolve_input_source(
        file_path=file_path,
        state_file=state_file,
        stdin_text=stdin_text,
        auto_fix_enabled=auto_fix_enabled,
    )
    if isinstance(source, ValidationOutcome):
        return source

    try:
        schema = load_schema(schema_path)
    except (SchemaError, OSError) as exc:
        return ValidationOutcome(
            status=ValidationStatus.ENVIRONMENT_ERROR,
            error_message=f"failed to load schema: {exc}",
        )

    if auto_fix_enabled and state_file is not None:
        return _run_autofix_step(state_file, schema)

    if isinstance(source, Path):
        try:
            raw_text = read_utf8_text(source)
        except (FileReadError, OSError, UnicodeDecodeError) as exc:
            return ValidationOutcome(
                status=ValidationStatus.ENVIRONMENT_ERROR,
                error_message=f"failed to read input: {exc}",
            )
    else:
        raw_text = source

    return validate_task_structure_payload(raw_text, schema)
