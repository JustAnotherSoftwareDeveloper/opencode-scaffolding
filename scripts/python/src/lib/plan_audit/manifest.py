"""Deterministic SHA-256 hashing, sorted tree manifests, and drift checks."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

from lib.fs import FileReadError, sha256_file

from .diagnostics import make_diagnostic
from .errors import AuditIOError
from .models import CheckFamily, FindingStatus, ManifestEntry

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from .models import AuditDiagnostic
    from .protocols import HashFileProtocol


def sha256_bytes(data: bytes) -> str:
    """Compute the lowercase hexadecimal SHA-256 digest of raw bytes.

    Args:
        data: Byte buffer to hash.

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.
    """
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: object) -> str:
    """Compute the canonical SHA-256 hexadecimal digest of a JSON-serializable value.

    Args:
        value: JSON-serializable payload encoded with sorted keys and compact
            separators.

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.
    """
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def build_tree_manifest(
    root: Path,
    label: str,
    *,
    hash_file: HashFileProtocol | None = None,
) -> tuple[ManifestEntry, ...]:
    """Compute deterministic SHA-256 manifest entries for regular files under root.

    Symlinks and directories are ignored. Files are hashed via streaming I/O so
    large or non-UTF-8 binary files are hashed safely without loading into memory.

    Args:
        root: Snapshot root directory to traverse.
        label: Tree label assigned to every emitted entry (`plan` or `proposal`).
        hash_file: Optional injectable file-hashing callable (defaults to
            `lib.fs.sha256_file`).

    Returns:
        Sorted immutable tuple of ManifestEntry records.

    Raises:
        AuditIOError: If any regular file cannot be stat'd or read for hashing.
    """
    active_hasher: HashFileProtocol = (
        hash_file if hash_file is not None else sha256_file
    )
    entries: list[ManifestEntry] = []
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_file() and not path.is_symlink():
            try:
                size = path.stat().st_size
                digest = active_hasher(path)
            except (FileReadError, OSError) as exc:
                raise AuditIOError(
                    f"failed to hash snapshot file {path}: {exc}"
                ) from exc
            entries.append(
                ManifestEntry(
                    label=label,
                    path=path.relative_to(root).as_posix(),
                    bytes=size,
                    sha256=digest,
                )
            )
    return tuple(entries)


def combine_manifests(
    plan_manifest: Sequence[ManifestEntry],
    proposal_manifest: Sequence[ManifestEntry],
) -> tuple[ManifestEntry, ...]:
    """Combine and sort plan and proposal manifests into one immutable sequence.

    Args:
        plan_manifest: Manifest entries hashed from the plan snapshot tree.
        proposal_manifest: Manifest entries hashed from the proposal baseline tree.

    Returns:
        Sorted immutable tuple ordered by `(label, path)`.
    """
    return tuple(
        sorted(
            (*plan_manifest, *proposal_manifest),
            key=lambda entry: (entry.label, entry.path),
        )
    )


def check_snapshot_drift(
    before: Sequence[ManifestEntry],
    after: Sequence[ManifestEntry],
) -> tuple[AuditDiagnostic, ...]:
    """Emit a BLOCKED integrity diagnostic if audited file digests drifted.

    Args:
        before: Combined snapshot manifest captured before verification checks.
        after: Combined snapshot manifest captured after verification checks.

    Returns:
        Empty tuple when snapshots match, or a single INPUT-DRIFT diagnostic.
    """
    before_tuple = tuple(before)
    after_tuple = tuple(after)
    if before_tuple == after_tuple:
        return ()
    before_wire = [entry.to_dict() for entry in before_tuple]
    after_wire = [entry.to_dict() for entry in after_tuple]
    return (
        make_diagnostic(
            CheckFamily.INTEGRITY,
            FindingStatus.BLOCKED,
            "INPUT-DRIFT",
            "snapshot",
            sha256_json(before_wire)[:12],
            sha256_json(after_wire)[:12],
            "audited files changed during verification",
        ),
    )
