"""Selected-path transport for the canonical skill check adapter.

The adapter validates one effective repository root and one selected skill
workspace, runs the canonical Python rules for scope, metadata, body, role,
closure, and route evidence, and then writes the workspace's selected document
set as a complete nonempty NUL-terminated path stream.

Only that stream is shared with the Bun skill profile. Bun owns ``PLACE-001``
and ``TABLE-001`` and rejects a malformed nonempty stream before it reads a
document. This module deliberately does not pre-validate or reinterpret the
emitted stream, and it does not persist an authored manifest.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from . import validate_workspace
from .diagnostics import Diagnostic
from .scope import SkillWorkspace, discover_workspace


class TransportError(Exception):
    """Base class for adapter failures."""


class InvalidInputError(TransportError):
    """The effective root, skill selection, or require list is invalid."""


class SelectionError(TransportError):
    """The validated workspace has no selectable document paths."""


class ValidationFailureError(TransportError):
    """Canonical Python rules reported at least one error diagnostic."""

    def __init__(self, diagnostics: Sequence[Diagnostic]) -> None:
        """Store the error diagnostics that blocked the stream."""
        self.diagnostics = tuple(diagnostics)
        super().__init__("canonical skill rules reported errors")


class ProducerError(TransportError):
    """The selected-path stream could not be written."""


@dataclass(frozen=True)
class AdapterSelection:
    """Validated adapter input and the document set selected from it."""

    root: Path
    workspace: SkillWorkspace
    required_details: tuple[Path, ...]
    selected_paths: tuple[Path, ...]


@dataclass(frozen=True)
class AdapterResult:
    """Successful adapter result, including advisory diagnostics."""

    selection: AdapterSelection
    diagnostics: tuple[Diagnostic, ...]
    selected_paths_file: Path

    @property
    def warnings(self) -> tuple[Diagnostic, ...]:
        """Return advisory diagnostics; errors never reach a result."""
        return tuple(
            value for value in self.diagnostics if value.severity == "warning"
        )


def resolve_effective_root(value: str | Path) -> Path:
    """Return the resolved effective root, or raise ``InvalidInputError``.

    The root must name an existing directory. It is the containment boundary
    for the skill selection and for the selected skill workspace.
    """
    if not str(value).strip():
        raise InvalidInputError("effective root must not be empty")
    try:
        root = Path(value).resolve()
    except OSError as exc:
        raise InvalidInputError(
            f"effective root cannot be resolved: {value}"
        ) from exc
    if not root.is_dir():
        raise InvalidInputError(f"effective root is not a directory: {value}")
    return root


def resolve_skill_path(root: Path, value: str | Path) -> Path:
    """Resolve a repo-relative or absolute skill path inside *root*.

    A relative path is interpreted from the effective root, not the process
    working directory. Absolute paths and symlinks are accepted only when
    their real path stays inside the root.
    """
    if not str(value).strip():
        raise InvalidInputError("skill path must not be empty")
    raw = Path(value)
    candidate = raw if raw.is_absolute() else root / raw
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise InvalidInputError(
            f"skill path cannot be resolved: {value}"
        ) from exc
    if not resolved.is_relative_to(root):
        raise InvalidInputError(
            f"skill path escapes the effective root: {value}"
        )
    if not resolved.exists():
        raise InvalidInputError(f"skill path does not exist: {value}")
    return resolved


def select_workspace(root: Path, skill_path: Path) -> SkillWorkspace:
    """Select the skill workspace for *skill_path* and validate containment.

    A generic directory that has no contained ``SKILL.md`` is not a skill
    workspace and is rejected, as is a file that has no contained skill
    ancestor or a workspace that resolves outside the effective root.
    """
    workspace = discover_workspace(skill_path)
    try:
        entrypoint = workspace.entrypoint.resolve()
    except OSError as exc:
        raise InvalidInputError(
            f"skill workspace cannot be resolved: {skill_path}"
        ) from exc
    if not workspace.root.is_relative_to(root):
        raise InvalidInputError(
            f"skill workspace is outside the effective root: {skill_path}"
        )
    if not entrypoint.is_file() or not entrypoint.is_relative_to(
        workspace.root
    ):
        raise InvalidInputError(
            f"skill path does not select a skill workspace: {skill_path}"
        )
    return workspace


def resolve_reference_inventory(effective_root: Path) -> Path:
    """Return a REF-001 inventory path contained in the effective root.

    The conventional ``skills`` directory is used only when it exists and its
    real path stays inside the effective root. A symlinked inventory that
    escapes the root is rejected, and a workspace that is itself the effective
    root falls back to that root rather than to a parent directory outside it.
    """
    candidate = effective_root / "skills"
    try:
        resolved = candidate.resolve()
    except OSError:
        return effective_root
    if candidate.is_dir() and resolved.is_relative_to(effective_root):
        return resolved
    return effective_root


def select_documents(workspace: SkillWorkspace) -> tuple[Path, ...]:
    """Return the complete, nonempty, deterministic selected document set."""
    documents = tuple(
        sorted(workspace.documents, key=lambda item: item.as_posix())
    )
    if not documents:
        raise SelectionError("skill workspace selected no document paths")
    if workspace.entrypoint.resolve() not in documents:
        raise SelectionError(
            "skill workspace entrypoint is not a selected document"
        )
    for document in documents:
        if not document.is_file():
            raise SelectionError(f"selected document is not a file: {document}")
    return documents


def parse_require_list(
    workspace: SkillWorkspace, value: str | None
) -> tuple[Path, ...]:
    """Resolve the optional skill-relative colon-separated require list.

    Empty segments are ignored, including a trailing separator. Absolute or
    escaping entries are invalid input rather than rule findings. Existence,
    document type, and route witnesses remain the canonical rule's concern.
    """
    if value is None:
        return ()
    details: list[Path] = []
    seen: set[Path] = set()
    for raw in value.split(":"):
        entry = raw.strip()
        if not entry:
            continue
        path_part = entry.split("#", 1)[0].strip()
        if not path_part:
            raise InvalidInputError(
                f"require list entry is not a document path: {entry}"
            )
        candidate = Path(path_part)
        if candidate.is_absolute():
            raise InvalidInputError(
                f"require list entry must be skill-relative: {entry}"
            )
        try:
            resolved = (workspace.root / candidate).resolve()
        except OSError as exc:
            raise InvalidInputError(
                f"require list entry cannot be resolved: {entry}"
            ) from exc
        if not resolved.is_relative_to(workspace.root):
            raise InvalidInputError(
                f"require list entry escapes the skill workspace: {entry}"
            )
        if resolved not in seen:
            seen.add(resolved)
            details.append(resolved)
    return tuple(details)


def encode_selected_paths(paths: Iterable[Path]) -> bytes:
    """Encode paths as a complete NUL-terminated stream.

    Every entry, including the last, is followed by a NUL byte. An empty
    selection fails because Bun must never run without a document.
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
    paths: Sequence[Path], destination: str | Path
) -> Path:
    """Write *paths* to *destination* atomically and return the target.

    A temporary file in the destination directory is replaced into place, so
    a successful write leaves only the requested output. Any temporary file
    is removed when the write fails. No manifest or other authored file is
    created.
    """
    payload = encode_selected_paths(paths)
    target = Path(destination)
    try:
        descriptor, temporary = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
    except OSError as exc:
        raise ProducerError(
            f"cannot create the selected-path stream: {destination}"
        ) from exc
    temporary_path = Path(temporary)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
        os.replace(temporary_path, target)
    except OSError as exc:
        with contextlib.suppress(OSError):
            temporary_path.unlink(missing_ok=True)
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
    """Validate one skill and emit its selected-path stream.

    Canonical error diagnostics fail the adapter before the stream is written,
    so Bun never receives a partial result. Advisory warnings are returned to
    the caller and still count as success. The emitted stream is constructed
    here; a malformed nonempty stream is a Bun-consumer concern.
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
    errors = tuple(value for value in diagnostics if value.severity == "error")
    if errors:
        raise ValidationFailureError(errors)
    destination = write_selected_paths(selected, selected_paths)
    return AdapterResult(
        AdapterSelection(
            root=effective_root,
            workspace=workspace,
            required_details=required_details,
            selected_paths=selected,
        ),
        diagnostics,
        destination,
    )
