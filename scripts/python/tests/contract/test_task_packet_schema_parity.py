"""Contract test verifying packaged task-packet schema parity with repo root."""

from __future__ import annotations

from importlib import resources

import pytest

from lib.task_packets import PACKAGED_SCHEMA_FILENAME
from tests.helpers import REPO_ROOT

pytestmark = pytest.mark.contract


def test_packaged_task_packet_schema_matches_canonical_bytes() -> None:
    canonical_path = REPO_ROOT / "schemas" / "task-packet.schema.json"
    packaged_resource = resources.files("lib.task_packets").joinpath(
        PACKAGED_SCHEMA_FILENAME
    )
    assert packaged_resource.read_bytes() == canonical_path.read_bytes()
