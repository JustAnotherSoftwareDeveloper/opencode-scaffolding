"""Integration tests for breakdown-tasks, canonical schemas, and task CLIs."""

from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, cast

import pytest

from lib.task_packets import load_task_packet_schema, validate
from tests.helpers import REPO_ROOT, load_worker_result_schema

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.integration

ROOT = REPO_ROOT
SCRIPTS_PY = ROOT / "scripts" / "python"
BREAKDOWN = ROOT / "skills" / "breakdown-tasks"
TASK_SCHEMA = ROOT / "schemas" / "task-packet.schema.json"
RESULT_SCHEMA = ROOT / "schemas" / "worker-result.schema.json"


def _collect(skill_class: str) -> list[dict[str, object]]:
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(SCRIPTS_PY),
            "collect-skills",
            "--class",
            skill_class,
            "--config-dir",
            str(ROOT),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    raw_records: object = json.loads(result.stdout)
    assert isinstance(raw_records, list)
    records = cast("list[dict[str, object]]", raw_records)
    assert all(record.get("class") == skill_class for record in records)
    return records


def _sample_packet() -> dict[str, object]:
    return {
        "summary": ("Add --timeout flag to CLI client and cover with unit tests."),
        "slug": "add-cli-timeout",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Default timeout is 30.0 seconds."],
            "sharedContracts": ["CLI flag --timeout FLOAT must be > 0."],
        },
        "tasks": [
            {
                "taskId": "implement-timeout",
                "purpose": (
                    "Add --timeout CLI option, pass through client, and add unit tests."
                ),
                "context": (
                    "Click CLI under src/cli.py. Non-goal: retry backoff changes."
                ),
                "contracts": [
                    "CLI option --timeout FLOAT (default 30.0, > 0)",
                    "Client.fetch(..., timeout: float = 30.0)",
                ],
                "filesToRead": ["src/cli.py", "src/client.py"],
                "filesToWrite": [
                    "src/cli.py",
                    "src/client.py",
                    "tests/test_cli.py",
                ],
                "skills": ["enterprise-python-writer"],
                "executionInstructions": [
                    {
                        "step": 1,
                        "action": "Add --timeout option in src/cli.py.",
                    },
                    {"step": 2, "action": "Thread timeout into Client.fetch."},
                    {"step": 3, "action": "Add unit tests and run pytest."},
                ],
                "verification": ["uv run pytest tests/test_cli.py -q"],
                "expectedOutput": (
                    "Summary of timeout plumbing and pytest pass count."
                ),
                "dependencies": [],
            }
        ],
    }


def test_canonical_schemas_live_under_top_level_schemas_dir() -> None:
    """Verify shared schemas live under schemas/ and load cleanly."""
    assert TASK_SCHEMA.is_file()
    assert RESULT_SCHEMA.is_file()
    assert not (BREAKDOWN / "schema").exists()
    assert load_task_packet_schema()["title"] == "TaskPacketDocument"
    assert load_worker_result_schema()["title"] == "WorkerResultEnvelope"


def test_breakdown_workflow_uses_canonical_collectors_and_schemas() -> None:
    """Verify breakdown-tasks wires collection, publication, and schemas."""
    text = (BREAKDOWN / "SKILL.md").read_text(encoding="utf-8")
    for required in (
        "collect-skills --class planning",
        "collect-skills --class operation",
        "collect-skills --class documentation",
        "init-task-packet",
        "validate-task-structure",
        "schemas/task-packet.schema.json",
        "schemas/worker-result.schema.json",
        "--output-dir .tasks",
    ):
        assert required in text


def test_collectors_return_planning_operation_and_documentation_records() -> None:
    """Verify collect-skills returns planning, operation, and doc records."""
    planning = _collect("planning")
    operations = _collect("operation")
    documentation = _collect("documentation")

    assert any(r["name"] == "python-domain-planning" for r in planning)
    assert any(r["name"] == "generic-executor" for r in operations)
    assert any(r["name"] == "task-contract" for r in documentation)


def test_end_to_end_init_and_validate_task_packet(tmp_path: Path) -> None:
    """Verify init-task-packet and validate-task-structure accept a packet."""
    packet = _sample_packet()
    valid, errors = validate(packet, load_task_packet_schema())
    assert valid is True, errors

    publish = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(SCRIPTS_PY),
            "init-task-packet",
            "--output-dir",
            ".tasks",
        ],
        cwd=tmp_path,
        input=json.dumps(packet),
        check=True,
        capture_output=True,
        text=True,
    )
    published_rel = publish.stdout.strip()
    assert published_rel.startswith(".tasks/")
    assert published_rel.endswith("-add-cli-timeout.json")

    check = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(SCRIPTS_PY),
            "validate-task-structure",
            "--state-file",
            published_rel,
            "--schema",
            str(TASK_SCHEMA),
            "--auto-fix",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(check.stdout) == {"valid": True, "fixed": False}
