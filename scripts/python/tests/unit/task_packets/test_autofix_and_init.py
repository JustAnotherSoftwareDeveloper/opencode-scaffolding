"""Unit tests for lib.task_packets autofix and atomic initialization."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest

from lib.task_packets import (
    AutoFixResult,
    InvalidTaskPacketError,
    TaskPacketSchemaError,
    auto_fix,
    auto_fix_task_structure,
    initialize_task_packet,
    load_task_packet_schema,
    repair_task_skills,
)
from tests.fakes import FakeClock

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _make_task(
    task_id: str = "T1",
    *,
    files_to_write: list[str] | None = None,
    skills: list[str] | None = None,
) -> dict[str, object]:
    return {
        "taskId": task_id,
        "purpose": "Deliver one verified slice",
        "context": "Observed repository facts.",
        "contracts": ["CLI exits 0 on success"],
        "filesToRead": ["README.md"],
        "filesToWrite": (
            [f"src/{task_id.lower()}.py"] if files_to_write is None else files_to_write
        ),
        "skills": ["generic-executor"] if skills is None else skills,
        "executionInstructions": [{"step": 1, "action": "Implement the module"}],
        "verification": ["pytest -m unit"],
        "expectedOutput": "Concise verified summary.",
        "dependencies": [],
    }


def _make_packet(
    *,
    slug: str = "demo-packet",
    tasks: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "summary": "Implement the demo feature.",
        "slug": slug,
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Python 3.12+ is available"],
            "sharedContracts": ["All JSON outputs use UTF-8"],
        },
        "tasks": [_make_task()] if tasks is None else tasks,
    }


def _write_json(path: Path, payload: object) -> Path:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


class TestAutoFix:
    def test_repair_task_skills_and_auto_fix_handle_unhashables(self) -> None:
        repaired, changed = repair_task_skills(
            [
                "",
                {"unhashable": 1},
                ["nested"],
                None,
                "alpha",
                "beta",
                "alpha",
                "gamma",
                "delta",
                "epsilon",
            ]
        )
        assert repaired == ["alpha", "beta", "gamma", "delta"]
        assert changed is True

        assert repair_task_skills(["alpha", "beta"]) == (["alpha", "beta"], False)

        tasks: list[dict[str, object]] = [
            {"taskId": "T1", "skills": "not-a-list"},
            {"taskId": "T2", "skills": ["a", "b"]},
        ]
        assert auto_fix(tasks) is False

        tasks.append({"taskId": "T3", "skills": ["a", "", "a", {"bad": 1}]})
        assert auto_fix(tasks) is True
        assert tasks[2]["skills"] == ["a"]

    def test_auto_fix_task_structure_repairs_skills_atomically(
        self,
        tmp_path: Path,
    ) -> None:
        schema = load_task_packet_schema()
        packet = _make_packet(
            tasks=[
                _make_task(
                    skills=[
                        "owner-skill",
                        "",
                        "doc-a",
                        "owner-skill",
                        "doc-b",
                        "doc-c",
                        "doc-extra",
                    ]
                )
            ]
        )
        state = _write_json(tmp_path / "state.json", packet)

        assert auto_fix_task_structure(state, schema) == AutoFixResult(
            valid=True, fixed=True
        )
        persisted = cast(
            "dict[str, object]", json.loads(state.read_text(encoding="utf-8"))
        )
        tasks = cast("list[dict[str, object]]", persisted["tasks"])
        assert tasks[0]["skills"] == ["owner-skill", "doc-a", "doc-b", "doc-c"]

        assert auto_fix_task_structure(state, schema) == AutoFixResult(
            valid=True, fixed=False
        )

    def test_auto_fix_rejects_non_repairable_and_shape_errors(
        self,
        tmp_path: Path,
    ) -> None:
        schema = load_task_packet_schema()

        missing_summary = _make_packet()
        del missing_summary["summary"]
        p1 = _write_json(tmp_path / "missing_summary.json", missing_summary)
        assert not auto_fix_task_structure(p1, schema).valid

        empty_skills = _make_packet(tasks=[_make_task(skills=[])])
        p2 = _write_json(tmp_path / "empty_skills.json", empty_skills)
        assert not auto_fix_task_structure(p2, schema).valid

        bad_item = _make_packet()
        cast("list[dict[str, object]]", bad_item["tasks"])[0]["skills"] = [{"k": 1}]
        p3 = _write_json(tmp_path / "bad_item.json", bad_item)
        assert not auto_fix_task_structure(p3, schema).valid

        only_empty = _make_packet(tasks=[_make_task(skills=[""])])
        p4 = _write_json(tmp_path / "only_empty.json", only_empty)
        before = p4.read_text(encoding="utf-8")
        assert not auto_fix_task_structure(p4, schema).valid
        assert p4.read_text(encoding="utf-8") == before

        bad_graph = _make_packet(
            tasks=[
                _make_task("T1", files_to_write=["shared.py"]),
                _make_task("T2", files_to_write=["shared.py"]),
            ]
        )
        p5 = _write_json(tmp_path / "bad_graph.json", bad_graph)
        r5 = auto_fix_task_structure(p5, schema)
        assert not r5.valid
        assert any("write-target-conflict" in err for err in r5.errors)

        assert auto_fix_task_structure(
            _write_json(tmp_path / "list.json", ["x"]), {}
        ).errors == ("<root>: task packet must be a JSON object",)
        assert auto_fix_task_structure(
            _write_json(tmp_path / "bad_tasks.json", {"tasks": "nope"}), {}
        ).errors == ("tasks: expected a list of task objects",)
        assert auto_fix_task_structure(
            _write_json(tmp_path / "bad_entry.json", {"tasks": ["x"]}), {}
        ).errors == ("tasks: every task entry must be a JSON object",)


class TestInitializeTaskPacket:
    def test_initialize_with_fake_clock_default_and_exact_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        packet = _make_packet(slug="feature-alpha")
        clock = FakeClock(epoch_ms=1_767_123_456_789)
        out_dir = tmp_path / "out"

        dest = initialize_task_packet(packet, out_dir, clock=clock)
        assert dest == out_dir / "1767123456789-feature-alpha.json"
        assert json.loads(dest.read_text(encoding="utf-8")) == packet

        with pytest.raises(FileExistsError, match="destination already exists"):
            initialize_task_packet(packet, out_dir, clock=clock)

        monkeypatch.chdir(tmp_path)
        default_dest = initialize_task_packet(_make_packet(slug="default-dir"))
        assert default_dest.name.endswith("-default-dir.json")
        assert default_dest.is_file()

        exact = tmp_path / "custom" / "packet.json"
        assert initialize_task_packet(packet, output_file=exact) == exact

    def test_initialize_error_conditions(self, tmp_path: Path) -> None:
        packet = _make_packet()
        with pytest.raises(ValueError, match="not both"):
            initialize_task_packet(
                packet, output_dir=tmp_path / "d", output_file=tmp_path / "f.json"
            )
        with pytest.raises(TaskPacketSchemaError, match="failed to load"):
            initialize_task_packet(packet, tmp_path, repo_root=tmp_path)
        with pytest.raises(InvalidTaskPacketError, match="canonical task-packet"):
            initialize_task_packet(_make_packet(slug="BAD SLUG"), tmp_path)
