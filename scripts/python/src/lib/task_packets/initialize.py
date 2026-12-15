"""Atomic no-overwrite publication of canonical task packets."""

from __future__ import annotations

import json
import time
from pathlib import Path

from lib.shared.files import create_exclusive_text
from lib.shared.schema import load_task_packet_schema

from .models import InvalidTaskPacketError, TaskPacketSchemaError
from .validate import validate_root


def initialize_task_packet(
    packet: object,
    output_dir: Path | None = None,
    *,
    output_file: Path | None = None,
    repo_root: Path | None = None,
) -> Path:
    """Validate *packet* and atomically create its JSON file on disk."""
    if output_file is not None and output_dir is not None:
        raise ValueError("specify either output_dir or output_file, not both")
    if output_file is None and output_dir is None:
        output_dir = Path(".tasks")

    try:
        schema = load_task_packet_schema(repo_root=repo_root)
    except Exception as exc:
        raise TaskPacketSchemaError(
            f"failed to load canonical task-packet schema: {exc}"
        ) from exc

    valid, errors = validate_root(packet, schema)
    if not valid:
        raise InvalidTaskPacketError(
            "packet must satisfy the canonical task-packet schema: "
            + "; ".join(errors)
        )
    assert isinstance(packet, dict)
    slug = str(packet["slug"])

    if output_file is not None:
        destination = output_file
    else:
        assert output_dir is not None
        timestamp = time.time_ns() // 1_000_000
        destination = output_dir / f"{timestamp}-{slug}.json"

    payload = json.dumps(packet, indent=2) + "\n"
    create_exclusive_text(destination, payload)
    return destination
