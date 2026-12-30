"""Unit tests for lib.task_packets models, Pydantic DTOs, and schema loading."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest

from lib.task_packets import (
    MAX_DOCUMENTATION_SKILLS,
    MAX_TASK_SKILLS,
    AutoFixResult,
    DiagnosticLevel,
    InvalidTaskPacketError,
    TaskCriterion,
    TaskDiagnostic,
    TaskPacket,
    TaskPacketSchemaError,
    default_repo_root,
    find_repo_root,
    load_task_packet_schema,
    parse_task_packet,
    parse_task_packet_json,
    task_packet_to_dict,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _sample_packet(*, slug: str = "demo-packet") -> dict[str, object]:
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
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {
                        "step": 1,
                        "action": "Implement the module",
                        "verification": "Run unit tests",
                    },
                    {"step": 2, "action": "Verify formatting"},
                ],
                "verification": ["pytest -m unit"],
                "expectedOutput": "Concise verified summary.",
                "dependencies": [{"taskId": "T0", "handoff": "Bootstrap contract"}],
            }
        ],
    }


class TestModelsAndDTOs:
    def test_constants_and_models_formatting(self) -> None:
        assert MAX_DOCUMENTATION_SKILLS == 3
        assert MAX_TASK_SKILLS == 4

        diag = TaskDiagnostic(
            level=DiagnosticLevel.ERROR,
            criterion=TaskCriterion.IDENTITY,
            path="tasks",
            message="duplicate",
        )
        assert diag.formatted == "ERROR [identity] tasks: duplicate"

        assert AutoFixResult(valid=True, fixed=False).to_payload() == {
            "valid": True,
            "fixed": False,
        }
        assert AutoFixResult(valid=True, fixed=True).to_payload() == {
            "valid": True,
            "fixed": True,
        }
        assert AutoFixResult(valid=False, errors=("tasks: broken",)).to_payload() == {
            "valid": False,
            "errors": ["tasks: broken"],
        }

    def test_parse_and_dump_task_packet_roundtrip(self) -> None:
        raw = _sample_packet()
        domain = parse_task_packet(raw)
        assert isinstance(domain, TaskPacket)
        assert domain.slug == "demo-packet"
        assert domain.tasks[0].task_id == "T1"
        assert domain.tasks[0].dependencies[0].task_id == "T0"
        assert domain.tasks[0].execution_instructions[0].verification == (
            "Run unit tests"
        )
        assert domain.tasks[0].execution_instructions[1].verification is None
        assert task_packet_to_dict(domain) == raw

        from_json = parse_task_packet_json(json.dumps(raw))
        assert from_json == domain

    def test_parse_rejects_invalid_and_strict_type_mismatches(self) -> None:
        with pytest.raises(InvalidTaskPacketError, match="TaskPacketDocument model"):
            parse_task_packet({"summary": "incomplete"})

        bad_step = _sample_packet()
        first_task = cast("list[dict[str, object]]", bad_step["tasks"])[0]
        bad_step["tasks"] = [
            {
                **first_task,
                "executionInstructions": [{"step": True, "action": "bad bool"}],
            }
        ]
        with pytest.raises(InvalidTaskPacketError, match="TaskPacketDocument model"):
            parse_task_packet(bad_step)

        with pytest.raises(InvalidTaskPacketError, match="TaskPacketDocument model"):
            parse_task_packet_json("{not-json")


class TestSchemaResolution:
    def test_explicit_root_and_env_override_fail_closed(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("OPENCODE_REPO_ROOT", raising=False)
        repo_root = default_repo_root()
        assert (repo_root / "schemas" / "task-packet.schema.json").is_file()
        assert load_task_packet_schema()["title"] == "TaskPacketDocument"

        with pytest.raises(TaskPacketSchemaError):
            load_task_packet_schema(repo_root=tmp_path)

        monkeypatch.setenv("OPENCODE_REPO_ROOT", f"  {tmp_path}  ")
        assert default_repo_root() == tmp_path.resolve()
        with pytest.raises(TaskPacketSchemaError):
            load_task_packet_schema()

    def test_env_symlink_loop_raises_schema_error(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        loop_a = tmp_path / "loop_a"
        loop_b = tmp_path / "loop_b"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)

        monkeypatch.setenv("OPENCODE_REPO_ROOT", str(loop_a))
        with pytest.raises(TaskPacketSchemaError, match="failed to resolve"):
            find_repo_root()

    def test_upward_walk_finds_checkout_from_cwd_and_module_path(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("OPENCODE_REPO_ROOT", raising=False)
        fake_root = tmp_path / "repo"
        schema_dir = fake_root / "schemas"
        schema_dir.mkdir(parents=True)
        (schema_dir / "task-packet.schema.json").write_text(
            json.dumps({"title": "WalkedSchema"}),
            encoding="utf-8",
        )
        nested = fake_root / "a" / "b"
        nested.mkdir(parents=True)
        fake_module = nested / "schema.py"
        fake_module.write_text("", encoding="utf-8")

        assert find_repo_root(cwd=nested, module_path=tmp_path) == fake_root.resolve()
        loaded = load_task_packet_schema(cwd=nested, module_path=tmp_path)
        assert loaded == {"title": "WalkedSchema"}

        isolated = tmp_path / "isolated"
        isolated.mkdir()
        assert (
            find_repo_root(cwd=isolated, module_path=fake_module) == fake_root.resolve()
        )

    def test_walk_returns_none_on_missing_or_symlink_loop_and_falls_back(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("OPENCODE_REPO_ROOT", raising=False)
        isolated = tmp_path / "outside"
        isolated.mkdir()
        loop_a = tmp_path / "cyc_a"
        loop_b = tmp_path / "cyc_b"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)

        assert find_repo_root(cwd=loop_a, module_path=isolated) is None
        deep_dir = isolated
        for idx in range(14):
            deep_dir = deep_dir / f"d{idx}"
        deep_dir.mkdir(parents=True)
        assert find_repo_root(cwd=deep_dir, module_path=isolated) is None
        with pytest.raises(TaskPacketSchemaError, match="unable to locate"):
            default_repo_root(cwd=isolated, module_path=isolated)

        # Tier 4 real packaged resource fallback works outside checkout.
        packaged = load_task_packet_schema(cwd=isolated, module_path=isolated)
        assert packaged["title"] == "TaskPacketDocument"

        # Tier 4 injectable loader handles valid, OSError, bad JSON, and non-object.
        custom = load_task_packet_schema(
            cwd=isolated,
            module_path=isolated,
            resource_loader=lambda: '{"title": "Injected"}',
        )
        assert custom == {"title": "Injected"}

        def _missing() -> str:
            raise OSError("resource missing")

        with pytest.raises(TaskPacketSchemaError, match="failed to read packaged"):
            load_task_packet_schema(
                cwd=isolated,
                module_path=isolated,
                resource_loader=_missing,
            )

        with pytest.raises(TaskPacketSchemaError, match="invalid JSON in packaged"):
            load_task_packet_schema(
                cwd=isolated,
                module_path=isolated,
                resource_loader=lambda: "{broken",
            )

        with pytest.raises(TaskPacketSchemaError, match="must be a JSON object"):
            load_task_packet_schema(
                cwd=isolated,
                module_path=isolated,
                resource_loader=lambda: "[1, 2]",
            )
