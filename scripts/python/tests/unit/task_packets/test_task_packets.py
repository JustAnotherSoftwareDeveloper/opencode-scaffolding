"""Hermetic unit tests for lib.task_packets domain, validation, autofix, and render."""

from __future__ import annotations

import copy
import json
from typing import TYPE_CHECKING, cast

import pytest

from lib.json_schema import SchemaIssue
from lib.task_packets import (
    MAX_DOCUMENTATION_SKILLS,
    MAX_TASK_SKILLS,
    AutoFixResult,
    DiagnosticLevel,
    InvalidTaskPacketError,
    RenderValidationError,
    TaskCriterion,
    TaskDiagnostic,
    TaskPacketSchemaError,
    auto_fix,
    auto_fix_task_structure,
    default_repo_root,
    format_root_errors,
    initialize_task_packet,
    inline_text,
    load_task_packet_schema,
    render_markdown_text,
    render_task_markdown,
    repair_task_skills,
    root_schema_errors,
    validate,
    validate_root,
    validate_task_graph,
)
from lib.task_packets.validate import validate_post_schema
from tests.fakes import FakeClock

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _make_task(
    task_id: str = "T1",
    *,
    purpose: str = "Deliver one verified slice",
    context: str = "Observed repository facts.",
    contracts: list[str] | None = None,
    files_to_read: list[str] | None = None,
    files_to_write: list[str] | None = None,
    skills: list[str] | None = None,
    execution_instructions: list[dict[str, object]] | None = None,
    verification: list[str] | None = None,
    expected_output: str = "Concise verified summary.",
    dependencies: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "taskId": task_id,
        "purpose": purpose,
        "context": context,
        "contracts": ["CLI exits 0 on success"] if contracts is None else contracts,
        "filesToRead": ["README.md"] if files_to_read is None else files_to_read,
        "filesToWrite": (
            [f"src/{task_id.lower()}.py"] if files_to_write is None else files_to_write
        ),
        "skills": ["generic-executor"] if skills is None else skills,
        "executionInstructions": (
            [
                {
                    "step": 1,
                    "action": "Implement the module",
                    "verification": "Run unit tests",
                },
                {
                    "step": 2,
                    "action": "Verify formatting",
                },
            ]
            if execution_instructions is None
            else execution_instructions
        ),
        "verification": (["pytest -m unit"] if verification is None else verification),
        "expectedOutput": expected_output,
        "dependencies": [] if dependencies is None else dependencies,
    }


def _make_packet(
    *,
    slug: str = "demo-packet",
    summary: str = "Implement the demo feature.",
    planning_skills: list[str] | None = None,
    assumptions: list[str] | None = None,
    shared_contracts: list[str] | None = None,
    tasks: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "summary": summary,
        "slug": slug,
        "planningContext": {
            "planningSkills": (
                ["python-domain-planning"]
                if planning_skills is None
                else planning_skills
            ),
            "assumptions": (
                ["Python 3.12+ is available"] if assumptions is None else assumptions
            ),
            "sharedContracts": (
                ["All JSON outputs use UTF-8"]
                if shared_contracts is None
                else shared_contracts
            ),
        },
        "tasks": [_make_task()] if tasks is None else tasks,
    }


def _write_json(path: Path, payload: object) -> Path:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


class TestModelsAndSchema:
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

        ok_unchanged = AutoFixResult(valid=True, fixed=False)
        assert ok_unchanged.to_payload() == {"valid": True, "fixed": False}

        ok_fixed = AutoFixResult(valid=True, fixed=True)
        assert ok_fixed.to_payload() == {"valid": True, "fixed": True}

        failed = AutoFixResult(valid=False, errors=("tasks: broken",))
        assert failed.to_payload() == {"valid": False, "errors": ["tasks: broken"]}

    def test_default_repo_root_and_schema_loading(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("OPENCODE_REPO_ROOT", raising=False)
        repo_root = default_repo_root()
        assert (repo_root / "schemas" / "task-packet.schema.json").is_file()

        schema = load_task_packet_schema()
        assert schema["title"] == "TaskPacketDocument"

        monkeypatch.setenv("OPENCODE_REPO_ROOT", f"  {tmp_path}  ")
        assert default_repo_root() == tmp_path.resolve()

        with pytest.raises(TaskPacketSchemaError):
            load_task_packet_schema(repo_root=tmp_path)


class TestValidationAndPostSchema:
    def test_validate_root_and_validate_success_and_failures(self) -> None:
        schema = load_task_packet_schema()
        packet = _make_packet()

        assert root_schema_errors(packet, schema) == ()
        assert validate_root(packet, schema) == (True, [])
        assert validate(packet, schema) == (True, [])

        bad_packet = _make_packet(slug="NOT VALID SLUG")
        issues = root_schema_errors(bad_packet, schema)
        assert len(issues) == 1
        assert format_root_errors(issues) == [issues[0].formatted]
        valid_root, root_errs = validate_root(bad_packet, schema)
        assert not valid_root
        assert root_errs

        valid_full, full_errs = validate(bad_packet, schema)
        assert not valid_full
        assert full_errs == root_errs

    def test_validate_rejects_non_mapping_root_under_permissive_schema(self) -> None:
        valid, errors = validate(["not-an-object"], {})
        assert not valid
        assert errors == ["<root>: task packet must be a JSON object"]

    def test_validate_post_schema_handles_malformed_shapes_and_bug6_unhashables(
        self,
    ) -> None:
        assert validate_post_schema({"tasks": "not-a-list"}) == [
            "tasks: expected a list of task objects"
        ]

        # BUG-6: non-mapping tasks, non-list fields, and unhashable items.
        packet: dict[str, object] = {
            "tasks": [
                "not-a-mapping",
                {
                    "taskId": "T1",
                    "executionInstructions": "not-a-list",
                    "filesToRead": "not-a-list",
                    "filesToWrite": "not-a-list",
                },
                {
                    "taskId": "T2",
                    "executionInstructions": [
                        {"step": 1, "action": "first"},
                        {"step": 3, "action": "skipped"},
                        "not-a-mapping-step",
                    ],
                    "filesToRead": [
                        "",
                        "src/<placeholder>.py",
                        "src/${ENV_VAR}.py",
                        "src/{{template}}.py",
                        "src/a.py",
                        "src/a.py",
                        {"unhashable": "dict"},
                        ["unhashable", "list"],
                        None,
                    ],
                    "filesToWrite": [
                        "src/out.py",
                        {"bad": 1},
                        ["bad"],
                        None,
                    ],
                },
            ]
        }

        errors = validate_post_schema(packet)
        assert any("expected step 2, got 3" in err for err in errors)
        assert any("expected step 3, got None" in err for err in errors)
        assert any("empty string not allowed" in err for err in errors)
        assert any(
            "placeholder path not allowed: 'src/<placeholder>.py'" in err
            for err in errors
        )
        assert any(
            "placeholder path not allowed: 'src/${ENV_VAR}.py'" in err for err in errors
        )
        assert any(
            "placeholder path not allowed: 'src/{{template}}.py'" in err
            for err in errors
        )
        assert any("duplicate entry: 'src/a.py'" in err for err in errors)
        assert any("expected string, got dict" in err for err in errors)
        assert any("expected string, got list" in err for err in errors)
        assert any("expected string, got NoneType" in err for err in errors)

        # Also test validate() failing in post-schema after passing canonical schema.
        schema = load_task_packet_schema()
        schema_ok_bad_step = _make_packet(
            tasks=[
                _make_task(
                    execution_instructions=[{"step": 2, "action": "Starts at two"}],
                )
            ]
        )
        ok, errs = validate(schema_ok_bad_step, schema)
        assert not ok
        assert any("expected step 1, got 2" in err for err in errs)


class TestTaskGraph:
    def test_bug3_transitive_write_serialization_is_order_independent(self) -> None:
        task_a = _make_task("A", files_to_write=["shared.py"], dependencies=[])
        task_b = _make_task(
            "B",
            files_to_write=["other.py"],
            dependencies=[{"taskId": "A", "handoff": "A -> B"}],
        )
        task_c = _make_task(
            "C",
            files_to_write=["shared.py"],
            dependencies=[{"taskId": "B", "handoff": "B -> C"}],
        )

        # Forward, reverse, and scrambled task orders all serialize A -> B -> C.
        assert validate_task_graph([task_a, task_b, task_c]) == ()
        assert validate_task_graph([task_c, task_b, task_a]) == ()
        assert validate_task_graph([task_b, task_c, task_a]) == ()

    def test_bug3_parallel_write_conflict_flagged_regardless_of_order(self) -> None:
        task_a = _make_task("A", files_to_write=["shared.py"], dependencies=[])
        task_b = _make_task("B", files_to_write=["shared.py"], dependencies=[])

        forward = validate_task_graph([task_a, task_b])
        reverse = validate_task_graph([task_b, task_a])
        assert len(forward) == 1
        assert forward[0].criterion is TaskCriterion.WRITE_TARGET_CONFLICT
        assert len(reverse) == 1
        assert reverse[0].criterion is TaskCriterion.WRITE_TARGET_CONFLICT

    def test_bug3_cycles_reported_once_and_diamond_dag_passes(self) -> None:
        # Diamond DAG exercises BLACK DFS neighbor and revisited transitive node.
        d_task = _make_task("D", files_to_write=["d.py"], dependencies=[])
        b_task = _make_task(
            "B",
            files_to_write=["b.py"],
            dependencies=[{"taskId": "D", "handoff": "D"}],
        )
        c_task = _make_task(
            "C",
            files_to_write=["c.py"],
            dependencies=[{"taskId": "D", "handoff": "D"}],
        )
        a_task = _make_task(
            "A",
            files_to_write=["a.py"],
            dependencies=[
                {"taskId": "B", "handoff": "B"},
                {"taskId": "C", "handoff": "C"},
            ],
        )
        isolated = _make_task("Z", files_to_write=["z.py"], dependencies=[])
        assert validate_task_graph([a_task, b_task, c_task, d_task, isolated]) == ()

        # Cycle A <-> B with duplicate back-edge still reports the cycle exactly once.
        cyc_a = _make_task(
            "A",
            files_to_write=["a.py"],
            dependencies=[{"taskId": "B", "handoff": "B"}],
        )
        cyc_b = _make_task(
            "B",
            files_to_write=["b.py"],
            dependencies=[
                {"taskId": "A", "handoff": "A1"},
                {"taskId": "A", "handoff": "A2"},
            ],
        )
        cycle_diags = validate_task_graph([cyc_a, cyc_b])
        assert len(cycle_diags) == 1
        assert cycle_diags[0].criterion is TaskCriterion.DEPENDENCY_CYCLE
        assert "'A'" in cycle_diags[0].message

    def test_identities_references_self_cycles_and_bug6_unhashable_inputs(self) -> None:
        tasks: list[object] = [
            "not-a-task",
            {"taskId": ""},
            {"taskId": {"unhashable": True}},
            {
                "taskId": "T1",
                "dependencies": "not-a-list",
                "filesToWrite": "not-a-list",
            },
            {
                "taskId": "T1",
                "dependencies": [
                    "not-a-mapping",
                    {"taskId": "MISSING", "handoff": "x"},
                    {"taskId": {"bad": 1}, "handoff": "x"},
                    {"taskId": "T1", "handoff": "self"},
                ],
                "filesToWrite": [
                    "",
                    {"bad": "write"},
                    ["bad"],
                    None,
                    "dup.py",
                    "dup.py",
                ],
            },
            {
                "taskId": "T1",
                "dependencies": [],
                "filesToWrite": ["dup.py"],
            },
        ]

        diags = validate_task_graph(tasks)
        criteria = [diag.criterion for diag in diags]
        assert TaskCriterion.IDENTITY in criteria
        assert criteria.count(TaskCriterion.DEPENDENCY_REFERENCE) == 2
        assert TaskCriterion.DEPENDENCY_CYCLE in criteria
        # Duplicate taskId sharing write target hits _are_serialized(id, id) == False.
        assert TaskCriterion.WRITE_TARGET_CONFLICT in criteria


class TestAutoFix:
    def test_bug6_repair_task_skills_and_auto_fix_handle_unhashables(self) -> None:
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

        clean, clean_changed = repair_task_skills(["alpha", "beta"])
        assert clean == ["alpha", "beta"]
        assert clean_changed is False

        tasks: list[dict[str, object]] = [
            {"taskId": "T1", "skills": "not-a-list"},
            {"taskId": "T2", "skills": ["a", "b"]},
        ]
        assert auto_fix(tasks) is False

        tasks.append({"taskId": "T3", "skills": ["a", "", "a", {"bad": 1}]})
        assert auto_fix(tasks) is True
        assert tasks[2]["skills"] == ["a"]

    def test_auto_fix_task_structure_repairs_skills_only_atomically(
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

        result = auto_fix_task_structure(state, schema)
        assert result == AutoFixResult(valid=True, fixed=True)
        persisted = cast(
            "dict[str, object]",
            json.loads(state.read_text(encoding="utf-8")),
        )
        persisted_tasks = cast("list[dict[str, object]]", persisted["tasks"])
        assert persisted_tasks[0]["skills"] == [
            "owner-skill",
            "doc-a",
            "doc-b",
            "doc-c",
        ]

        # Second run is a no-op with fixed=False.
        second = auto_fix_task_structure(state, schema)
        assert second == AutoFixResult(valid=True, fixed=False)

    def test_auto_fix_task_structure_rejects_non_repairable_and_post_fix_errors(
        self,
        tmp_path: Path,
    ) -> None:
        schema = load_task_packet_schema()

        # Non-repairable: missing summary (path len != 3/4).
        missing_summary = _make_packet()
        del missing_summary["summary"]
        p1 = _write_json(tmp_path / "missing_summary.json", missing_summary)
        r1 = auto_fix_task_structure(p1, schema)
        assert not r1.valid
        assert not r1.fixed
        assert r1.errors

        # Non-repairable skills issue (path len 3: minItems empty list).
        empty_skills = _make_packet(tasks=[_make_task(skills=[])])
        p2 = _write_json(tmp_path / "empty_skills.json", empty_skills)
        r2 = auto_fix_task_structure(p2, schema)
        assert not r2.valid

        # Non-repairable skills item issue (path len 4: non-string dict item, BUG-6).
        bad_item = _make_packet()
        cast("list[dict[str, object]]", bad_item["tasks"])[0]["skills"] = [{"k": 1}]
        p3 = _write_json(tmp_path / "bad_item.json", bad_item)
        r3 = auto_fix_task_structure(p3, schema)
        assert not r3.valid

        # Removing only "" leaves skills empty -> fails post-fix schema re-validation.
        only_empty = _make_packet(tasks=[_make_task(skills=[""])])
        p4 = _write_json(tmp_path / "only_empty.json", only_empty)
        before = p4.read_text(encoding="utf-8")
        r4 = auto_fix_task_structure(p4, schema)
        assert not r4.valid
        assert not r4.fixed
        assert p4.read_text(encoding="utf-8") == before

        # Skills valid, but post-schema structural check fails -> untouched.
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

    def test_auto_fix_task_structure_permissive_schema_shape_guards(
        self,
        tmp_path: Path,
    ) -> None:
        non_dict = _write_json(tmp_path / "list.json", ["not-dict"])
        res_non_dict = auto_fix_task_structure(non_dict, {})
        assert not res_non_dict.valid
        assert res_non_dict.errors == ("<root>: task packet must be a JSON object",)

        non_list_tasks = _write_json(tmp_path / "bad_tasks.json", {"tasks": "nope"})
        res_non_list = auto_fix_task_structure(non_list_tasks, {})
        assert not res_non_list.valid
        assert res_non_list.errors == ("tasks: expected a list of task objects",)

        non_dict_entry = _write_json(tmp_path / "bad_entry.json", {"tasks": ["x"]})
        res_non_entry = auto_fix_task_structure(non_dict_entry, {})
        assert not res_non_entry.valid
        assert res_non_entry.errors == (
            "tasks: every task entry must be a JSON object",
        )


class TestInitializeTaskPacket:
    def test_initialize_with_fake_clock_and_output_dir(self, tmp_path: Path) -> None:
        packet = _make_packet(slug="feature-alpha")
        clock = FakeClock(epoch_ms=1_767_123_456_789)
        out_dir = tmp_path / "out"

        dest = initialize_task_packet(packet, out_dir, clock=clock)
        assert dest == out_dir / "1767123456789-feature-alpha.json"
        assert json.loads(dest.read_text(encoding="utf-8")) == packet

        with pytest.raises(FileExistsError, match="destination already exists"):
            initialize_task_packet(packet, out_dir, clock=clock)

    def test_initialize_default_dir_and_exact_output_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.chdir(tmp_path)
        packet = _make_packet(slug="default-dir")

        default_dest = initialize_task_packet(packet)
        assert (
            default_dest.parent == tmp_path / ".tasks"
            or default_dest.parent.name == ".tasks"
        )
        assert default_dest.name.endswith("-default-dir.json")
        assert default_dest.is_file()

        exact = tmp_path / "custom" / "packet.json"
        exact_dest = initialize_task_packet(packet, output_file=exact)
        assert exact_dest == exact
        assert json.loads(exact.read_text(encoding="utf-8")) == packet

    def test_initialize_error_conditions(self, tmp_path: Path) -> None:
        packet = _make_packet()
        with pytest.raises(ValueError, match="not both"):
            initialize_task_packet(
                packet,
                output_dir=tmp_path / "d",
                output_file=tmp_path / "f.json",
            )

        with pytest.raises(TaskPacketSchemaError, match="failed to load"):
            initialize_task_packet(packet, tmp_path, repo_root=tmp_path)

        bad_packet = _make_packet(slug="BAD SLUG")
        with pytest.raises(
            InvalidTaskPacketError, match="canonical task-packet schema"
        ):
            initialize_task_packet(bad_packet, tmp_path)


class TestRenderTaskMarkdown:
    def test_inline_text_and_bug2_multiline_escaped_purpose(self) -> None:
        assert inline_text("a\\b\r\nc\nd") == "a\\\\b  c d"

        packet = _make_packet(
            tasks=[
                _make_task(
                    "T1",
                    purpose="First line\\escaped\r\nSecond line\nThird",
                    dependencies=[{"taskId": "T0", "handoff": "Pass\\path\nnow"}],
                )
            ]
        )
        rendered = render_markdown_text(packet)
        assert "Purpose: First line\\\\escaped  Second line Third\n" in rendered
        assert "- `T0` - Pass\\\\path now\n" in rendered
        assert "   Verification: Run unit tests\n" in rendered
        assert rendered.endswith("\n")

    def test_render_markdown_text_empty_sections_and_invalid_model(self) -> None:
        packet = _make_packet(
            planning_skills=[],
            assumptions=[],
            shared_contracts=[],
            tasks=[
                _make_task(
                    contracts=[],
                    files_to_read=[],
                    files_to_write=[],
                    skills=[],
                    dependencies=[],
                    execution_instructions=[{"step": 1, "action": "Only action"}],
                )
            ],
        )
        rendered = render_markdown_text(packet)
        assert rendered.count("- None.") == 8

        with pytest.raises(RenderValidationError, match="TaskPacketDocument model"):
            render_markdown_text({"summary": "incomplete"})

    def test_render_task_markdown_write_overwrite_and_validation(
        self,
        tmp_path: Path,
    ) -> None:
        packet = _make_packet()
        out_md = tmp_path / "tasks.md"

        written = render_task_markdown(packet, out_md)
        assert written == out_md
        first_content = out_md.read_text(encoding="utf-8")
        assert first_content.startswith("# Task Plan\n")

        with pytest.raises(FileExistsError, match="destination already exists"):
            render_task_markdown(packet, out_md, overwrite=False)

        updated = copy.deepcopy(packet)
        updated["summary"] = "Updated summary."
        render_task_markdown(updated, out_md, overwrite=True)
        assert "Updated summary." in out_md.read_text(encoding="utf-8")

        with pytest.raises(RenderValidationError, match=r"\.md suffix"):
            render_task_markdown(packet, tmp_path / "tasks.txt")

        bad = _make_packet(slug="INVALID")
        with pytest.raises(RenderValidationError, match="TaskPacketDocument schema"):
            render_task_markdown(bad, tmp_path / "bad.md")


def test_format_root_errors_preserves_order() -> None:
    issues = (
        SchemaIssue(path=("a",), message="first"),
        SchemaIssue(path=(), message="second"),
    )
    assert format_root_errors(issues) == ["a: first", "<root>: second"]
