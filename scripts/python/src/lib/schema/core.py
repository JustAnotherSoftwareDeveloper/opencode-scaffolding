"""Shared JSON Schema loading module.

Provides ``load_schema()`` (arbitrary path), ``load_task_packet_schema()``
(canonical task-packet schema), and ``load_worker_result_schema()`` (canonical
worker result envelope schema).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_OPENCODE_CONFIG = Path.home() / ".config" / "opencode"
_SCHEMA_PATH = _OPENCODE_CONFIG / "schemas" / "task-packet.schema.json"
_WORKER_RESULT_SCHEMA_PATH = (
    _OPENCODE_CONFIG / "schemas" / "worker-result.schema.json"
)


def load_schema(path: str | Path) -> dict[str, Any]:
    """Load a JSON Schema dict from a file path."""
    with Path(path).open("r", encoding="utf-8") as fh:
        schema: dict[str, Any] = json.load(fh)
    return schema


def load_task_packet_schema() -> dict[str, Any]:
    """Load the canonical task-packet schema from the repository."""
    with _SCHEMA_PATH.open("r", encoding="utf-8") as fh:
        schema = json.load(fh)
    if not isinstance(schema, dict):
        raise ValueError("task-packet schema must contain a JSON object")
    return schema


def load_worker_result_schema() -> dict[str, Any]:
    """Load the canonical worker-result schema from the repository."""
    with _WORKER_RESULT_SCHEMA_PATH.open("r", encoding="utf-8") as fh:
        schema = json.load(fh)
    if not isinstance(schema, dict):
        raise ValueError("worker-result schema must contain a JSON object")
    return schema
