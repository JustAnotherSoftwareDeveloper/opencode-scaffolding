"""NUL-delimited selected-path stream serialization and adapter orchestration.

Workspace containment, document selection, and `--require-list` parsing live in
`.selection`. This module encodes and atomically writes the selected Markdown path
stream for downstream lint consumers (`PLACE-001` and `TABLE-001`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import atomic_write_bytes

from .diagnostics import Severity
from .engine import validate_workspace
from .errors import ProducerError, SelectionError, ValidationFailureError
from .selection import (
    AdapterSelection,
    parse_require_list,
    resolve_effective_root,
    resolve_reference_inventory,
    resolve_skill_path,
    select_documents,
    select_workspace,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from .diagnostics import Diagnostic


@dataclass(frozen=True, slots=True, kw_only=True)
class AdapterResult:
    """Successful adapter execution result including advisory diagnostics.

    Attributes:
        selection: Validated adapter inputs and selected document paths.
        diagnostics: All diagnostics emitted by the passing rule run.
        selected_paths_file: Destination path where the NUL stream was written.
    """

    selection: AdapterSelection
    diagnostics: tuple[Diagnostic, ...]
    selected_paths_file: Path

    @property
    def warnings(self) -> tuple[Diagnostic, ...]:
        """Advisory diagnostics emitted during a passing validation run."""
        return tuple(
            value for value in self.diagnostics if value.severity == Severity.WARNING
        )


def encode_selected_paths(paths: Iterable[Path]) -> bytes:
    """Encode selected paths as a complete NUL-terminated UTF-8 byte stream.

    Every entry, including the final entry, is followed by a single NUL byte.

    Args:
        paths: Selected document paths to serialize.

    Returns:
        Non-empty NUL-terminated byte payload.

    Raises:
        SelectionError: If paths is empty or any encoded path contains a NUL byte.
    """
    entries: list[bytes] = []
    for path in paths:
        payload = os.fsencode(str(path))
        if b"\x00" in payload:
            raise SelectionError(f"selected path contains a NUL byte: {path}")
        entries.append(payload)
    if not entries:
        raise SelectionError("no selected paths to encode")
    return b"".join(entry + b"\x00" for entry in entries)


def write_selected_paths(
    paths: Sequence[Path],
    destination: str | Path,
) -> Path:
    """Atomically write the NUL-terminated selected-path stream to destination.

    Propagates SelectionError if paths cannot be encoded into a valid non-empty
    stream.

    Args:
        paths: Non-empty sequence of selected document paths.
        destination: Target file path whose parent directory must already exist.

    Returns:
        Destination Path written atomically via temporary sibling replacement.

    Raises:
        ProducerError: If atomic file replacement fails due to filesystem errors.
    """
    payload = encode_selected_paths(paths)
    target = Path(destination)
    try:
        atomic_write_bytes(target, payload, create_parents=False)
    except OSError as exc:
        raise ProducerError(
            f"cannot write the selected-path stream: {destination}"
        ) from exc
    return target


def run_adapter(
    root: str | Path,
    skill: str | Path,
    require_list: str | None,
    selected_paths: str | Path,
) -> AdapterResult:
    """Validate one skill workspace and emit its selected-path stream on success.

    Canonical error diagnostics fail before any stream file is written so downstream
    consumers never receive partial results. Advisory warnings still pass and emit
    the complete path stream.

    Propagates InvalidInputError if root, skill, workspace, or require_list is
    invalid, SelectionError if no valid document selection can be formed, and
    ProducerError if writing the selected-path stream fails.

    Args:
        root: Effective repository root directory acting as containment boundary.
        skill: Repo-relative or absolute skill directory or file inside one.
        require_list: Optional colon-separated required disclosure detail paths.
        selected_paths: Output file path for the NUL-terminated selected path stream.

    Returns:
        AdapterResult containing the validated selection, diagnostics, and output path.

    Raises:
        ValidationFailureError: If any canonical rule emits an error diagnostic.
    """
    effective_root = resolve_effective_root(root)
    skill_path = resolve_skill_path(effective_root, skill)
    workspace = select_workspace(effective_root, skill_path)
    required_details = parse_require_list(workspace, require_list)
    selected = select_documents(workspace)
    inventory = resolve_reference_inventory(effective_root)
    diagnostics = validate_workspace(
        workspace,
        skills_root=inventory,
        required_details=required_details,
    )
    errors = tuple(value for value in diagnostics if value.severity == Severity.ERROR)
    if errors:
        raise ValidationFailureError(errors)
    destination = write_selected_paths(selected, selected_paths)
    return AdapterResult(
        selection=AdapterSelection(
            root=effective_root,
            workspace=workspace,
            required_details=required_details,
            selected_paths=selected,
        ),
        diagnostics=diagnostics,
        selected_paths_file=destination,
    )
