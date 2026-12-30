"""Atomic no-overwrite publication of canonical task packets."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, cast

from lib.fs import SystemClock, create_exclusive_text
from lib.json_schema import SchemaError

from .dto import parse_task_packet
from .errors import InvalidTaskPacketError, TaskPacketSchemaError
from .schema import load_task_packet_schema
from .validate import validate_root

if TYPE_CHECKING:
    from lib.fs import Clock


def initialize_task_packet(
    packet: object,
    output_dir: Path | None = None,
    *,
    output_file: Path | None = None,
    repo_root: Path | None = None,
    clock: Clock | None = None,
) -> Path:
    """Validate a canonical task packet and atomically create its JSON file.

    Propagates OSError if directory creation or atomic file creation fails.

    Args:
        packet: Candidate canonical task-packet object to validate and publish.
        output_dir: Directory where `<epoch-ms>-<slug>.json` is created when
            output_file is omitted. Defaults to `.tasks`.
        output_file: Exact destination JSON path, mutually exclusive with output_dir.
        repo_root: Optional repository root for locating the canonical schema.
        clock: Optional injectable clock used to stamp epoch-ms filenames.

    Returns:
        Destination Path of the newly created task-packet JSON file.

    Raises:
        ValueError: If both output_dir and output_file are specified.
        TaskPacketSchemaError: If the canonical schema cannot be loaded.
        InvalidTaskPacketError: If packet fails canonical Draft-07 validation.
        FileExistsError: If the destination file already exists.
    """
    if output_file is not None and output_dir is not None:
        raise ValueError("specify either output_dir or output_file, not both")

    try:
        schema = load_task_packet_schema(repo_root=repo_root)
    except (TaskPacketSchemaError, SchemaError, OSError) as exc:
        raise TaskPacketSchemaError(
            f"failed to load canonical task-packet schema: {exc}"
        ) from exc

    valid, errors = validate_root(packet, schema)
    if not valid or not isinstance(packet, Mapping):
        raise InvalidTaskPacketError(
            "packet must satisfy the canonical task-packet schema: " + "; ".join(errors)
        )
    typed_packet = parse_task_packet(cast("Mapping[str, object]", packet))

    if output_file is not None:
        destination = output_file
    else:
        target_dir = output_dir if output_dir is not None else Path(".tasks")
        active_clock: Clock = clock if clock is not None else SystemClock()
        timestamp = active_clock.now_epoch_ms()
        destination = target_dir / f"{timestamp}-{typed_packet.slug}.json"

    payload = json.dumps(packet, indent=2, ensure_ascii=False) + "\n"
    try:
        create_exclusive_text(destination, payload)
    except FileExistsError as exc:
        raise FileExistsError(f"destination already exists: {destination}") from exc
    return destination
