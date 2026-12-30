"""Repository root discovery and canonical task-packet schema loading."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

from lib.json_schema import SchemaError, load_schema

from .errors import TaskPacketSchemaError

TASK_PACKET_SCHEMA_RELPATH: Final[Path] = Path("schemas") / "task-packet.schema.json"
REPO_ROOT_ENV_VAR: Final[str] = "OPENCODE_REPO_ROOT"


def default_repo_root() -> Path:
    """Resolve the OpenCode repository root containing canonical schemas.

    Checks OPENCODE_REPO_ROOT first so non-editable wheel installs can locate
    repository schemas, then falls back to the editable source-tree ancestor.

    Returns:
        Resolved path to the OpenCode repository root directory.
    """
    env_override = os.environ.get(REPO_ROOT_ENV_VAR, "").strip()
    if env_override:
        return Path(env_override).expanduser().resolve()
    # Editable layout: <repo>/scripts/python/src/lib/task_packets/schema.py (5 deep).
    return Path(__file__).resolve().parents[5]


def load_task_packet_schema(*, repo_root: Path | None = None) -> dict[str, object]:
    """Load the canonical task-packet JSON Schema document from disk.

    Args:
        repo_root: Optional repository root overriding default_repo_root().

    Returns:
        Parsed Draft-07 task-packet JSON Schema mapping.

    Raises:
        TaskPacketSchemaError: If the schema file cannot be read or parsed.
    """
    root = repo_root if repo_root is not None else default_repo_root()
    schema_path = root / TASK_PACKET_SCHEMA_RELPATH
    try:
        return load_schema(schema_path)
    except SchemaError as exc:
        raise TaskPacketSchemaError(str(exc)) from exc
