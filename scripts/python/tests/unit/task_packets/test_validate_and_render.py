"""Unit tests for lib.task_packets validation and Markdown rendering."""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING

import pytest

from lib.json_schema import SchemaIssue
from lib.task_packets import (
    RenderValidationError,
    format_root_errors,
    inline_text,
    load_task_packet_schema,
    parse_task_packet,
    render_markdown_text,
    render_task_markdown,
    root_schema_errors,
    validate,
    validate_post_schema,
    validate_root,
    validate_typed_packet,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _make_task(
    task_id: str = "T1",
    *,
    purpose: str = "Deliver one verified slice",
    contracts: list[str] | None = None,
    files_to_read: list[str] | None = None,
    files_to_write: list[str] | None = None,
    skills: list[str] | None = None,
    execution_instructions: list[dict[str, object]] | None = None,
    dependencies: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "taskId": task_id,
        "purpose": purpose,
        "context": "Observed repository facts.",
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
                {"step": 2, "action": "Verify formatting"},
            ]
            if execution_instructions is None
            else execution_instructions
        ),
        "verification": ["pytest -m unit"],
        "expectedOutput": "Concise verified summary.",
        "dependencies": [] if dependencies is None else dependencies,
    }


def _make_packet(
    *,
    slug: str = "demo-packet",
    planning_skills: list[str] | None = None,
    assumptions: list[str] | None = None,
    shared_contracts: list[str] | None = None,
    tasks: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "summary": "Implement the demo feature.",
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
        assert validate_root(bad_packet, schema)[0] is False
        assert validate(bad_packet, schema)[1] == [issues[0].formatted]

    def test_validate_typed_and_non_mapping_root_and_fallback(self) -> None:
        valid, errors = validate(["not-an-object"], {})
        assert not valid
        assert errors == ["<root>: task packet must be a JSON object"]

        # Permissive schema with non-DTO shape falls back to validate_post_schema.
        ok_bad_shape, errs_bad_shape = validate({"tasks": "not-a-list"}, {})
        assert not ok_bad_shape
        assert errs_bad_shape == ["tasks: expected a list of task objects"]

        typed = parse_task_packet(_make_packet())
        assert validate_typed_packet(typed) == ()

    def test_validate_post_schema_handles_malformed_shapes_and_unhashables(
        self,
    ) -> None:
        assert validate_post_schema({"tasks": "not-a-list"}) == [
            "tasks: expected a list of task objects"
        ]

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
                    "filesToWrite": ["src/out.py", {"bad": 1}, ["bad"], None],
                },
            ]
        }

        errors = validate_post_schema(packet)
        assert any("expected step 2, got 3" in err for err in errors)
        assert any("expected step 3, got None" in err for err in errors)
        assert any("empty string not allowed" in err for err in errors)
        assert any("src/<placeholder>.py" in err for err in errors)
        assert any("src/${ENV_VAR}.py" in err for err in errors)
        assert any("src/{{template}}.py" in err for err in errors)
        assert any("duplicate entry: 'src/a.py'" in err for err in errors)
        assert any("expected string, got dict" in err for err in errors)
        assert any("expected string, got list" in err for err in errors)
        assert any("expected string, got NoneType" in err for err in errors)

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


class TestRenderTaskMarkdown:
    def test_inline_text_and_multiline_escaped_purpose(self) -> None:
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
        assert render_markdown_text(parse_task_packet(packet)) == rendered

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
        assert render_markdown_text(packet).count("- None.") == 8

        with pytest.raises(RenderValidationError, match="TaskPacketDocument model"):
            render_markdown_text({"summary": "incomplete"})

    def test_render_task_markdown_write_overwrite_and_validation(
        self,
        tmp_path: Path,
    ) -> None:
        packet = _make_packet()
        out_md = tmp_path / "tasks.md"

        assert render_task_markdown(packet, out_md) == out_md
        assert out_md.read_text(encoding="utf-8").startswith("# Task Plan\n")

        with pytest.raises(FileExistsError, match="destination already exists"):
            render_task_markdown(packet, out_md, overwrite=False)

        updated = copy.deepcopy(packet)
        updated["summary"] = "Updated summary."
        render_task_markdown(parse_task_packet(updated), out_md, overwrite=True)
        assert "Updated summary." in out_md.read_text(encoding="utf-8")

        with pytest.raises(RenderValidationError, match=r"\.md suffix"):
            render_task_markdown(packet, tmp_path / "tasks.txt")

        with pytest.raises(RenderValidationError, match="TaskPacketDocument schema"):
            render_task_markdown(_make_packet(slug="INVALID"), tmp_path / "bad.md")


def test_format_root_errors_preserves_order() -> None:
    issues = (
        SchemaIssue(path=("a",), message="first"),
        SchemaIssue(path=(), message="second"),
    )
    assert format_root_errors(issues) == ["a: first", "<root>: second"]
