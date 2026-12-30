"""Selected-path transport for the canonical skill validation adapter.

Validates one effective repository root and one selected skill workspace, executes
the canonical Python rules, and atomically emits the workspace's selected Markdown
paths as a complete non-empty NUL-terminated UTF-8 byte stream for downstream lint
consumers (`PLACE-001` and `TABLE-001`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from lib.fs import FileBoundaryError, atomic_write_bytes, contain_path, is_within

from .diagnostics import Severity
from .engine import validate_workspace
from .errors import (
    InvalidInputError,
    ProducerError,
    SelectionError,
    ValidationFailureError,
)
from .scope import discover_workspace

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from .diagnostics import Diagnostic
    from .scope import SkillWorkspace


@dataclass(frozen=True, slots=True, kw_only=True)
class AdapterSelection:
    """Validated adapter inputs and the selected workspace document paths.

    Attributes:
        root: Resolved effective repository root boundary.
        workspace: Discovered skill workspace bound to both rules and stream emission.
        required_details: Resolved skill-relative required disclosure detail paths.
        selected_paths: Deterministically sorted non-empty Markdown document paths.
    """

    root: Path
    workspace: SkillWorkspace
    required_details: tuple[Path, ...]
    selected_paths: tuple[Path, ...]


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


def resolve_effective_root(value: str | Path) -> Path:
    """Resolve and validate the effective repository root directory.

    Args:
        value: Directory path serving as the containment boundary.

    Returns:
        Resolved Path pointing to an existing directory.

    Raises:
        InvalidInputError: If value is blank, unresolvable, or not a directory.
    """
    if not str(value).strip():
        raise InvalidInputError("effective root must not be empty")
    try:
        root = Path(value).resolve()
    except (OSError, RuntimeError) as exc:
        raise InvalidInputError(f"effective root cannot be resolved: {value}") from exc
    if not root.is_dir():
        raise InvalidInputError(f"effective root is not a directory: {value}")
    return root


def resolve_skill_path(root: Path, value: str | Path) -> Path:
    """Resolve a repo-relative or absolute skill path strictly inside root.

    Relative paths are interpreted against `root` rather than the process working
    directory. Absolute paths and symlinks are accepted only when their real path
    stays inside `root`.

    Args:
        root: Resolved effective repository root boundary.
        value: Repo-relative or absolute path selecting a skill or file inside one.

    Returns:
        Resolved existing path contained within root.

    Raises:
        InvalidInputError: If value is blank, escapes root, fails resolution, or does
            not exist.
    """
    if not str(value).strip():
        raise InvalidInputError("skill path must not be empty")
    try:
        resolved = contain_path(root, Path(value))
    except FileBoundaryError as exc:
        raise InvalidInputError(
            f"skill path escapes the effective root: {value}"
        ) from exc
    if not resolved.exists():
        raise InvalidInputError(f"skill path does not exist: {value}")
    return resolved


def select_workspace(root: Path, skill_path: Path) -> SkillWorkspace:
    """Discover the skill workspace for skill_path and verify root containment.

    Rejects generic directories without a contained `SKILL.md`, loose files without a
    skill ancestor, escaping entrypoint symlinks, and workspaces outside `root`.

    Args:
        root: Resolved effective repository root boundary.
        skill_path: Resolved path inside root selecting a skill directory or file.

    Returns:
        Contained SkillWorkspace with a valid regular `SKILL.md` entrypoint.

    Raises:
        InvalidInputError: If no contained skill workspace can be selected.
    """
    workspace = discover_workspace(skill_path)
    try:
        entrypoint = workspace.entrypoint.resolve()
    except (OSError, RuntimeError) as exc:
        raise InvalidInputError(
            f"skill workspace cannot be resolved: {skill_path}"
        ) from exc
    if not is_within(workspace.root, root):
        raise InvalidInputError(
            f"skill workspace is outside the effective root: {skill_path}"
        )
    if not entrypoint.is_file() or not is_within(entrypoint, workspace.root):
        raise InvalidInputError(
            f"skill path does not select a skill workspace: {skill_path}"
        )
    return workspace


def resolve_reference_inventory(effective_root: Path) -> Path:
    """Return a contained `REF-001` skills inventory directory inside effective_root.

    Uses `<effective_root>/skills` only when it exists as a directory whose real path
    stays inside `effective_root`; otherwise falls back to `effective_root`.

    Args:
        effective_root: Resolved effective repository root boundary.

    Returns:
        Contained Path for resolving canonical cross-skill references.
    """
    candidate = effective_root / "skills"
    try:
        resolved = candidate.resolve()
    except (OSError, RuntimeError):
        return effective_root
    if candidate.is_dir() and is_within(resolved, effective_root):
        return resolved
    return effective_root


def select_documents(workspace: SkillWorkspace) -> tuple[Path, ...]:
    """Return the complete, non-empty, deterministic selected Markdown path tuple.

    Args:
        workspace: Validated skill workspace whose scoped documents are selected.

    Returns:
        Deterministically sorted tuple of existing Markdown file paths.

    Raises:
        SelectionError: If no documents were selected, the entrypoint is missing from
            the selection, or any selected path is not a regular file.
    """
    documents = tuple(sorted(workspace.documents, key=lambda item: item.as_posix()))
    if not documents:
        raise SelectionError("skill workspace selected no document paths")
    try:
        resolved_entrypoint = workspace.entrypoint.resolve()
    except (OSError, RuntimeError) as exc:
        raise SelectionError("skill workspace entrypoint cannot be resolved") from exc
    if resolved_entrypoint not in documents:
        raise SelectionError("skill workspace entrypoint is not a selected document")
    for document in documents:
        if not document.is_file():
            raise SelectionError(f"selected document is not a file: {document}")
    return documents


def parse_require_list(
    workspace: SkillWorkspace,
    value: str | None,
) -> tuple[Path, ...]:
    """Parse an optional colon-separated list of skill-relative required detail paths.

    Empty segments are ignored, fragment suffixes (`#...`) are stripped, and resolved
    paths are deduplicated in declaration order. Absolute or escaping entries fail
    fast as invalid input.

    Args:
        workspace: Selected skill workspace anchoring relative paths.
        value: Raw colon-separated `--require-list` option value, or None.

    Returns:
        Deduplicated tuple of resolved paths contained within the skill workspace.

    Raises:
        InvalidInputError: If any entry is fragment-only, absolute, unresolvable, or
            escapes the skill workspace.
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
            resolved = contain_path(workspace.root, candidate)
        except FileBoundaryError as exc:
            raise InvalidInputError(
                f"require list entry escapes the skill workspace: {entry}"
            ) from exc
        if resolved not in seen:
            seen.add(resolved)
            details.append(resolved)
    return tuple(details)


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

    Args:
        paths: Non-empty sequence of selected document paths.
        destination: Target file path whose parent directory must already exist.

    Returns:
        Destination Path written atomically via temporary sibling replacement.

    Raises:
        SelectionError: If paths cannot be encoded into a valid non-empty stream.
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

    Args:
        root: Effective repository root directory acting as containment boundary.
        skill: Repo-relative or absolute skill directory or file inside one.
        require_list: Optional colon-separated required disclosure detail paths.
        selected_paths: Output file path for the NUL-terminated selected path stream.

    Returns:
        AdapterResult containing the validated selection, diagnostics, and output path.

    Raises:
        InvalidInputError: If root, skill, workspace, or require_list is invalid.
        SelectionError: If no valid document selection can be formed.
        ValidationFailureError: If any canonical rule emits an error diagnostic.
        ProducerError: If writing the selected-path stream fails.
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
