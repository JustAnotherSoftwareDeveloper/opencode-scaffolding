"""Repo-relative JSON Schema loading and validation helpers."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import jsonschema

_DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[5]


def default_repo_root() -> Path:
    """Return the repository root inferred from this package location."""
    return _DEFAULT_REPO_ROOT


def load_schema(path: str | Path) -> dict[str, Any]:
    """Load a JSON Schema object from *path*."""
    with Path(path).open("r", encoding="utf-8") as handle:
        schema = json.load(handle)
    if not isinstance(schema, dict):
        raise ValueError(f"Schema must contain a JSON object: {path}")
    return schema


def _load_repo_schema(
    name: str, repo_root: Path | None = None
) -> dict[str, Any]:
    """Load ``schemas/<name>`` relative to *repo_root* or this repository."""
    root = (repo_root or _DEFAULT_REPO_ROOT).resolve()
    schema_path = root / "schemas" / name
    return load_schema(schema_path)


def load_task_packet_schema(repo_root: Path | None = None) -> dict[str, Any]:
    """Load the canonical task-packet JSON Schema from the repository."""
    return _load_repo_schema("task-packet.schema.json", repo_root=repo_root)


def load_worker_result_schema(repo_root: Path | None = None) -> dict[str, Any]:
    """Load the canonical worker-result JSON Schema from the repository."""
    return _load_repo_schema("worker-result.schema.json", repo_root=repo_root)


def validate_required_keys(
    data: Mapping[str, object],
    required: list[str],
) -> list[str]:
    """Return required keys missing from *data*."""
    return [key for key in required if key not in data]


def validate_type(
    data: Mapping[str, object],
    schema: Mapping[str, type[object]],
) -> list[str]:
    """Return type-mismatch errors for keys present in *data*."""
    errors: list[str] = []
    for key, expected_type in schema.items():
        if key in data and not isinstance(data[key], expected_type):
            actual = type(data[key]).__name__
            errors.append(
                f"Field {key!r}: expected {expected_type.__name__}, "
                f"got {actual}"
            )
    return errors


def validate_json_schema(
    instance: object,
    schema: dict[str, Any],
) -> list[str]:
    """Validate *instance* against *schema* using ``jsonschema``."""
    try:
        jsonschema.validate(instance, schema)
    except jsonschema.ValidationError as exc:
        return [exc.message]
    return []
