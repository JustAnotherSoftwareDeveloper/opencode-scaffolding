"""Sorted SHA-256 tree manifests and snapshot drift verification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib.shared.files import sha256_bytes, sha256_json

from .models import AuditDiagnostic, make_diagnostic


def build_tree_manifest(root: Path, label: str) -> list[dict[str, Any]]:
    """Compute deterministic SHA-256 entries for regular files under *root*."""
    entries: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            entries.append(
                {
                    "label": label,
                    "path": path.relative_to(root).as_posix(),
                    "bytes": len(data),
                    "sha256": sha256_bytes(data),
                }
            )
    return entries


def combine_manifests(
    plan_manifest: list[dict[str, Any]],
    proposal_manifest: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return a sorted combined manifest across plan and proposal snapshots."""
    return sorted(
        plan_manifest + proposal_manifest,
        key=lambda entry: (entry["label"], entry["path"]),
    )


def check_snapshot_drift(
    before: list[dict[str, Any]],
    after: list[dict[str, Any]],
) -> list[AuditDiagnostic]:
    """Emit a ``BLOCKED`` integrity diagnostic if input digests drifted."""
    if before == after:
        return []
    return [
        make_diagnostic(
            "INT",
            "BLOCKED",
            "INPUT-DRIFT",
            "snapshot",
            sha256_json(before)[:12],
            sha256_json(after)[:12],
            "audited files changed during verification",
        )
    ]
