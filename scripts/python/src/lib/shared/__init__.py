"""Workspace-wide domain-neutral primitives for OpenCode Python scripts."""

from __future__ import annotations

from .files import (
    atomic_write_bytes,
    atomic_write_text,
    contain_path,
    create_exclusive_text,
    is_within,
    read_text,
    resolve_path,
    sha256_bytes,
    sha256_json,
)
from .git import find_git_root
from .output import format_error, format_json, format_text_result
from .paths import VALID_RUNTIMES, ScriptRuntime, resolve_script_root
from .schema import (
    default_repo_root,
    load_schema,
    load_task_packet_schema,
    load_worker_result_schema,
    validate_json_schema,
    validate_required_keys,
    validate_type,
)

__all__ = [
    "VALID_RUNTIMES",
    "ScriptRuntime",
    "atomic_write_bytes",
    "atomic_write_text",
    "contain_path",
    "create_exclusive_text",
    "default_repo_root",
    "find_git_root",
    "format_error",
    "format_json",
    "format_text_result",
    "is_within",
    "load_schema",
    "load_task_packet_schema",
    "load_worker_result_schema",
    "read_text",
    "resolve_path",
    "resolve_script_root",
    "sha256_bytes",
    "sha256_json",
    "validate_json_schema",
    "validate_required_keys",
    "validate_type",
]
