"""Repository root discovery and clean-wheel task-packet schema loading."""

from __future__ import annotations

import json
import os
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast

from lib.fs import FileReadError, resolve_path
from lib.json_schema import SchemaError, load_schema

from .errors import TaskPacketSchemaError

if TYPE_CHECKING:
    from collections.abc import Callable

TASK_PACKET_SCHEMA_RELPATH: Final[Path] = Path("schemas") / "task-packet.schema.json"
PACKAGED_SCHEMA_FILENAME: Final[str] = "task-packet.schema.json"
REPO_ROOT_ENV_VAR: Final[str] = "OPENCODE_REPO_ROOT"
MAX_ANCESTOR_DEPTH: Final[int] = 12


def _walk_for_repo_root(
    start: Path,
    *,
    max_depth: int = MAX_ANCESTOR_DEPTH,
) -> Path | None:
    try:
        current = resolve_path(start)
    except FileReadError:
        return None
    if current.is_file():
        current = current.parent
    for _ in range(max_depth + 1):
        if (current / TASK_PACKET_SCHEMA_RELPATH).is_file():
            return current
        parent = current.parent
        if parent == current:
            break
        current = parent
    return None


def _env_repo_root() -> Path | None:
    env_override = os.environ.get(REPO_ROOT_ENV_VAR, "").strip()
    if not env_override:
        return None
    try:
        return resolve_path(Path(env_override).expanduser())
    except FileReadError as exc:
        raise TaskPacketSchemaError(
            f"failed to resolve {REPO_ROOT_ENV_VAR}: {exc}"
        ) from exc


def _walk_search(*, cwd: Path | None, module_path: Path | None) -> Path | None:
    search_cwd = cwd if cwd is not None else Path.cwd()
    found = _walk_for_repo_root(search_cwd)
    if found is not None:
        return found
    origin = module_path if module_path is not None else Path(__file__)
    return _walk_for_repo_root(origin)


def find_repo_root(
    *,
    cwd: Path | None = None,
    module_path: Path | None = None,
) -> Path | None:
    """Locate the OpenCode repository root via env override or bounded upward walk.

    Does not raise IndexError on shallow wheel installation paths.

    Args:
        cwd: Optional working directory starting point (defaults to Path.cwd()).
        module_path: Optional module file path for editable-checkout ancestor walk
            (defaults to this module's ``__file__``).

    Returns:
        Resolved repository root Path if found, or None when running outside a
        checkout without OPENCODE_REPO_ROOT set.

    Raises:
        TaskPacketSchemaError: If OPENCODE_REPO_ROOT is set but cannot be resolved.
    """
    env_root = _env_repo_root()
    if env_root is not None:
        return env_root
    return _walk_search(cwd=cwd, module_path=module_path)


def default_repo_root(
    *,
    cwd: Path | None = None,
    module_path: Path | None = None,
) -> Path:
    """Resolve the OpenCode repository root containing canonical schemas.

    Args:
        cwd: Optional working directory starting point.
        module_path: Optional module path for editable-checkout ancestor walk.

    Returns:
        Resolved path to the OpenCode repository root directory.

    Raises:
        TaskPacketSchemaError: If no repository root can be located.
    """
    root = find_repo_root(cwd=cwd, module_path=module_path)
    if root is None:
        raise TaskPacketSchemaError(
            f"unable to locate {TASK_PACKET_SCHEMA_RELPATH}; "
            f"set {REPO_ROOT_ENV_VAR} or run inside the repository checkout"
        )
    return root


def _read_packaged_schema_text() -> str:
    resource = resources.files("lib.task_packets").joinpath(PACKAGED_SCHEMA_FILENAME)
    return resource.read_text(encoding="utf-8")


def _parse_schema_text(raw_text: str, source_label: str) -> dict[str, object]:
    try:
        loaded: object = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise TaskPacketSchemaError(f"invalid JSON in {source_label}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise TaskPacketSchemaError(f"{source_label} must be a JSON object")
    return cast("dict[str, object]", loaded)


def load_task_packet_schema(
    *,
    repo_root: Path | None = None,
    cwd: Path | None = None,
    module_path: Path | None = None,
    resource_loader: Callable[[], str] | None = None,
) -> dict[str, object]:
    """Load the canonical task-packet JSON Schema with clean-wheel fallback.

    Resolution order:
        1. Explicit ``repo_root`` argument (fails closed if schema is missing).
        2. ``OPENCODE_REPO_ROOT`` environment variable (fails closed if missing).
        3. Bounded upward walk from ``cwd`` and ``module_path`` ancestors.
        4. Packaged ``task-packet.schema.json`` via ``importlib.resources``.

    Args:
        repo_root: Optional repository root overriding discovery and fallback.
        cwd: Optional working directory starting point for upward walk.
        module_path: Optional module path for editable-checkout upward walk.
        resource_loader: Optional callable returning packaged schema JSON text
            for hermetic testing of the packaged fallback tier.

    Returns:
        Parsed Draft-07 task-packet JSON Schema mapping.

    Raises:
        TaskPacketSchemaError: If the schema cannot be located, read, or parsed.
    """
    explicit_root = repo_root if repo_root is not None else _env_repo_root()
    target_root = (
        explicit_root
        if explicit_root is not None
        else _walk_search(cwd=cwd, module_path=module_path)
    )
    if target_root is not None:
        try:
            return load_schema(target_root / TASK_PACKET_SCHEMA_RELPATH)
        except SchemaError as exc:
            raise TaskPacketSchemaError(str(exc)) from exc

    loader = (
        resource_loader if resource_loader is not None else _read_packaged_schema_text
    )
    try:
        raw_text = loader()
    except OSError as exc:
        raise TaskPacketSchemaError(
            f"failed to read packaged {PACKAGED_SCHEMA_FILENAME}: {exc}"
        ) from exc
    return _parse_schema_text(raw_text, f"packaged {PACKAGED_SCHEMA_FILENAME}")
