"""Unit tests for pure validate-task-structure workflow helpers."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from lib.task_packets import (
    ValidationStatus,
    default_repo_root,
    load_task_packet_schema,
    run_validate_task_structure,
    validate_task_structure_payload,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _make_packet(
    *,
    slug: str = "demo-packet",
    skills: list[str] | None = None,
) -> dict[str, object]:
    return {
        "summary": "Implement the demo feature.",
        "slug": slug,
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Python 3.12+ is available"],
            "sharedContracts": ["All JSON outputs use UTF-8"],
        },
        "tasks": [
            {
                "taskId": "T1",
                "purpose": "Deliver one verified slice",
                "context": "Observed repository facts.",
                "contracts": ["CLI exits 0 on success"],
                "filesToRead": ["README.md"],
                "filesToWrite": ["src/t1.py"],
                "skills": ["generic-executor"] if skills is None else skills,
                "executionInstructions": [{"step": 1, "action": "Implement"}],
                "verification": ["pytest -m unit"],
                "expectedOutput": "Concise verified summary.",
                "dependencies": [],
            }
        ],
    }


def _write_json(path: Path, payload: object) -> Path:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


class TestValidateTaskStructureWorkflow:
    def test_flag_conflicts_and_schema_errors(self, tmp_path: Path) -> None:
        schema = default_repo_root() / "schemas" / "task-packet.schema.json"
        pkt = _write_json(tmp_path / "pkt.json", _make_packet())

        assert (
            run_validate_task_structure(
                schema_path=schema, file_path=pkt, state_file=pkt
            ).status
            is ValidationStatus.USAGE_ERROR
        )
        assert (
            run_validate_task_structure(
                schema_path=schema, state_file=pkt, stdin_text="{}"
            ).status
            is ValidationStatus.USAGE_ERROR
        )
        assert (
            run_validate_task_structure(
                schema_path=schema, file_path=pkt, stdin_text="{}"
            ).status
            is ValidationStatus.USAGE_ERROR
        )
        assert (
            run_validate_task_structure(schema_path=schema).status
            is ValidationStatus.USAGE_ERROR
        )
        assert (
            run_validate_task_structure(
                schema_path=schema, file_path=pkt, auto_fix_enabled=True
            ).status
            is ValidationStatus.USAGE_ERROR
        )

        bad_schema = tmp_path / "bad_schema.json"
        bad_schema.write_text("{broken", encoding="utf-8")
        assert (
            run_validate_task_structure(schema_path=bad_schema, file_path=pkt).status
            is ValidationStatus.ENVIRONMENT_ERROR
        )

    def test_autofix_file_state_and_stdin_paths(self, tmp_path: Path) -> None:
        schema_path = default_repo_root() / "schemas" / "task-packet.schema.json"
        schema = load_task_packet_schema()

        fixable = _write_json(
            tmp_path / "fixable.json",
            _make_packet(skills=["owner", "", "owner", "doc"]),
        )
        res_fix = run_validate_task_structure(
            schema_path=schema_path, state_file=fixable, auto_fix_enabled=True
        )
        assert res_fix.status is ValidationStatus.VALID
        assert res_fix.payload == {"valid": True, "fixed": True}

        unfixable = _write_json(
            tmp_path / "unfixable.json", _make_packet(slug="INVALID")
        )
        assert (
            run_validate_task_structure(
                schema_path=schema_path, state_file=unfixable, auto_fix_enabled=True
            ).status
            is ValidationStatus.INVALID
        )

        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{broken", encoding="utf-8")
        assert (
            run_validate_task_structure(
                schema_path=schema_path, state_file=bad_json, auto_fix_enabled=True
            ).status
            is ValidationStatus.USAGE_ERROR
        )

        bad_utf8 = tmp_path / "bad_utf8.json"
        bad_utf8.write_bytes(b"\xff\xfe")
        assert (
            run_validate_task_structure(
                schema_path=schema_path, state_file=bad_utf8, auto_fix_enabled=True
            ).status
            is ValidationStatus.ENVIRONMENT_ERROR
        )
        assert (
            run_validate_task_structure(
                schema_path=schema_path, file_path=bad_utf8
            ).status
            is ValidationStatus.ENVIRONMENT_ERROR
        )

        valid_file = _write_json(tmp_path / "valid.json", _make_packet())
        assert run_validate_task_structure(
            schema_path=schema_path, state_file=valid_file
        ).payload == {"valid": True}
        assert run_validate_task_structure(
            schema_path=schema_path, file_path=valid_file
        ).payload == {"valid": True}
        assert (
            run_validate_task_structure(
                schema_path=schema_path,
                stdin_text=json.dumps(_make_packet()),
            ).status
            is ValidationStatus.VALID
        )
        assert (
            validate_task_structure_payload("{bad", schema).status
            is ValidationStatus.USAGE_ERROR
        )
        assert (
            validate_task_structure_payload("{}", {"type": 123}).status
            is ValidationStatus.ENVIRONMENT_ERROR
        )
        assert (
            validate_task_structure_payload(
                json.dumps(_make_packet(slug="BAD")), schema
            ).status
            is ValidationStatus.INVALID
        )
