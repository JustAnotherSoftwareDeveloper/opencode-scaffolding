"""Repository-root schema helpers for contract and integration tests."""

from __future__ import annotations

from pathlib import Path

from lib.json_schema import load_schema

REPO_ROOT = Path(__file__).resolve().parents[4]


def load_worker_result_schema(
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    """Load the repository-level worker-result JSON Schema for contract tests."""
    root = repo_root if repo_root is not None else REPO_ROOT
    return load_schema(root / "schemas" / "worker-result.schema.json")
