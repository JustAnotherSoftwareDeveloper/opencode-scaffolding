"""Structural regressions for the canonical task-packet validator boundary."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.validate_task_structure import main
from lib.shared import load_schema
from lib.task_packets import (
    auto_fix,
    auto_fix_task_structure,
    validate,
    validate_root,
)
from lib.task_packets.validate import (
    _validate_execution_steps,
    _validate_file_array,
)

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3] / "schemas" / "task-packet.schema.json"
)


@pytest.fixture(scope="module")
def schema() -> dict:
    """Load the canonical task-packet schema for validator tests."""
    return load_schema(SCHEMA_PATH)


@pytest.fixture
def canonical_packet() -> dict:
    """One schema-valid canonical task packet root."""
    return {
        "summary": "Validate the task-packet structural interface.",
        "slug": "validator-boundary-regression",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": ["Pytest runs from scripts/python."],
            "sharedContracts": [
                "validate-task-structure exits 0 on valid JSON."
            ],
        },
        "tasks": [
            {
                "taskId": "validator-tests",
                "purpose": "Add validator regression coverage.",
                "context": "Exercise only the canonical structural interface.",
                "contracts": ["validate() returns (bool, list[str])."],
                "filesToRead": [
                    "scripts/python/src/lib/validate_task_structure/core.py"
                ],
                "filesToWrite": [
                    "scripts/python/tests/test_validate_task_structure.py"
                ],
                "skills": ["skill-script-python-writer"],
                "executionInstructions": [
                    {"step": 1, "action": "Run focused tests."}
                ],
                "verification": ["Focused validator tests pass."],
                "expectedOutput": "Focused validator regression tests.",
                "dependencies": [],
            }
        ],
    }


def _result(runner_result) -> dict:
    assert runner_result.output, runner_result.exception
    return json.loads(runner_result.output)


def _invalid_roots(packet: dict) -> dict[str, object]:
    absent_planning = deepcopy(packet)
    absent_planning.pop("planningContext")

    malformed_planning = deepcopy(packet)
    malformed_planning["planningContext"] = {}

    missing_handoff = deepcopy(packet)
    missing_handoff["tasks"][0]["dependencies"] = [{"taskId": "prior"}]

    missing_task_id = deepcopy(packet)
    missing_task_id["tasks"][0].pop("taskId")

    return {
        "rootless": deepcopy(packet["tasks"]),
        "absent-planning": absent_planning,
        "malformed-planning": malformed_planning,
        "missing-handoff": missing_handoff,
        "missing-task-id": missing_task_id,
    }


@pytest.mark.unit
class TestCanonicalValidatorApi:
    """Every exported validator consumer requires a canonical root."""

    def test_validate_accepts_a_canonical_root(
        self, canonical_packet, schema
    ) -> None:
        """Verify validate accepts a structurally valid canonical root."""
        valid, diagnostics = validate(canonical_packet, schema)
        assert valid is True
        assert diagnostics == []

    @pytest.mark.parametrize(
        "case",
        [
            "rootless",
            "absent-planning",
            "malformed-planning",
            "missing-handoff",
            "missing-task-id",
        ],
    )
    def test_exported_validate_rejects_invalid_roots(
        self, canonical_packet, schema, case
    ) -> None:
        """Verify validate rejects invalid canonical roots."""
        valid, diagnostics = validate(
            _invalid_roots(canonical_packet)[case], schema
        )
        assert valid is False
        assert diagnostics

    @pytest.mark.parametrize(
        "case",
        [
            "rootless",
            "absent-planning",
            "malformed-planning",
            "missing-handoff",
            "missing-task-id",
        ],
    )
    def test_validate_root_rejects_invalid_roots(
        self, canonical_packet, schema, case
    ) -> None:
        """Verify validate_root rejects invalid canonical roots."""
        valid, diagnostics = validate_root(
            _invalid_roots(canonical_packet)[case], schema
        )
        assert valid is False
        assert diagnostics


@pytest.mark.integration
class TestCanonicalValidatorCli:
    """File, stdin, and state-file entry modes all enforce the root gate."""

    @pytest.mark.parametrize("mode", ["file", "stdin", "state-file"])
    def test_cli_accepts_canonical_roots(
        self, canonical_packet, tmp_path: Path, mode
    ) -> None:
        """Verify every CLI input mode accepts a canonical root."""
        runner = CliRunner()
        input_file = tmp_path / "packet.json"
        input_file.write_text(json.dumps(canonical_packet), encoding="utf-8")
        arguments = ["--schema", str(SCHEMA_PATH)]
        if mode == "file":
            result = runner.invoke(main, [str(input_file), *arguments])
        elif mode == "stdin":
            result = runner.invoke(
                main, ["--stdin", *arguments], input=input_file.read_text()
            )
        else:
            result = runner.invoke(
                main, ["--state-file", str(input_file), *arguments]
            )
        assert result.exit_code == 0, result.output
        assert _result(result) == {"valid": True}

    @pytest.mark.parametrize("mode", ["file", "stdin", "state-file"])
    @pytest.mark.parametrize(
        "case",
        [
            "rootless",
            "absent-planning",
            "malformed-planning",
            "missing-handoff",
            "missing-task-id",
        ],
    )
    def test_cli_modes_reject_invalid_inputs(
        self, canonical_packet, tmp_path: Path, mode, case
    ) -> None:
        """Verify every CLI mode rejects invalid canonical inputs."""
        runner = CliRunner()
        input_file = tmp_path / "invalid.json"
        input_file.write_text(
            json.dumps(_invalid_roots(canonical_packet)[case]), encoding="utf-8"
        )
        arguments = ["--schema", str(SCHEMA_PATH)]
        if mode == "file":
            result = runner.invoke(main, [str(input_file), *arguments])
        elif mode == "stdin":
            result = runner.invoke(
                main, ["--stdin", *arguments], input=input_file.read_text()
            )
        else:
            result = runner.invoke(
                main, ["--state-file", str(input_file), *arguments]
            )
        assert result.exit_code == 1, result.output
        payload = _result(result)
        assert payload["valid"] is False
        assert payload["errors"]

    def test_state_file_auto_fix_does_not_write_an_invalid_root(
        self, canonical_packet, tmp_path: Path
    ) -> None:
        """Verify auto-fix leaves an invalid state file untouched."""
        packet = deepcopy(canonical_packet)
        packet.pop("planningContext")
        state_file = tmp_path / "missing-planning.json"
        original = json.dumps(packet)
        state_file.write_text(original, encoding="utf-8")

        result = CliRunner().invoke(
            main,
            [
                "--state-file",
                str(state_file),
                "--auto-fix",
                "--schema",
                str(SCHEMA_PATH),
            ],
        )

        assert result.exit_code == 1, result.output
        assert _result(result)["valid"] is False
        assert state_file.read_text(encoding="utf-8") == original


@pytest.mark.unit
def test_auto_fix_api_rejects_rootless_input_before_writing(
    schema, tmp_path: Path
) -> None:
    """Verify auto_fix_task_structure rejects rootless input without writes."""
    state_file = tmp_path / "rootless.json"
    original = json.dumps([])
    state_file.write_text(original, encoding="utf-8")

    result = auto_fix_task_structure(state_file, schema)

    assert result["valid"] is False
    assert state_file.read_text(encoding="utf-8") == original


@pytest.mark.unit
def test_structural_helpers_and_auto_fix_cover_normalization(
    canonical_packet,
) -> None:
    """Verify structural helpers report errors and normalize skills."""
    assert _validate_execution_steps(
        [{"step": 2, "action": "wrong"}], "tasks[0]"
    )
    errors = _validate_file_array(
        [42, "", "same.py", "same.py", "${placeholder}"],
        "tasks[0]",
        "filesToRead",
    )
    assert len(errors) == 4
    skills = canonical_packet["tasks"][0]["skills"]
    skills[:] = ["python", "", "python", "testing", "linting", "docs", "extra"]
    assert auto_fix(canonical_packet["tasks"]) is True
    assert canonical_packet["tasks"][0]["skills"] == [
        "python",
        "testing",
        "linting",
        "docs",
    ]


@pytest.mark.unit
def test_auto_fix_api_persists_only_a_repaired_canonical_root(
    canonical_packet, schema, tmp_path: Path
) -> None:
    """Verify auto_fix_task_structure persists repaired skills arrays."""
    canonical_packet["tasks"][0]["skills"] = [
        "python",
        "",
        "python",
        "testing",
        "linting",
        "docs",
        "extra",
    ]
    state_file = tmp_path / "repairable.json"
    state_file.write_text(json.dumps(canonical_packet), encoding="utf-8")

    result = auto_fix_task_structure(state_file, schema)

    assert result == {"valid": True, "fixed": True}
    assert json.loads(state_file.read_text())["tasks"][0]["skills"] == [
        "python",
        "testing",
        "linting",
        "docs",
    ]


@pytest.mark.unit
def test_metadata_reference_and_write_errors_are_structural(
    canonical_packet, schema
) -> None:
    """Verify unknown dependency references fail validation."""
    packet = deepcopy(canonical_packet)
    task = packet["tasks"][0]
    task["dependencies"] = [{"taskId": "unknown", "handoff": "missing"}]
    valid, diagnostics = validate(packet, schema)
    assert valid is False
    assert any("dependency-reference" in item for item in diagnostics)


@pytest.mark.unit
def test_metadata_cycle_and_shared_write_rules_are_structural(
    canonical_packet, schema
) -> None:
    """Verify unserialized overlapping writes and cycles fail validation."""
    packet = deepcopy(canonical_packet)
    second = deepcopy(packet["tasks"][0])
    second["taskId"] = "second-task"
    second["dependencies"] = []
    packet["tasks"][0]["dependencies"] = []
    packet["tasks"].append(second)
    valid, diagnostics = validate(packet, schema)
    assert valid is False
    assert any("write-target-conflict" in item for item in diagnostics)

    packet["tasks"][0]["dependencies"] = [
        {"taskId": "second-task", "handoff": "cycle"}
    ]
    second["dependencies"] = [{"taskId": "validator-tests", "handoff": "cycle"}]
    valid, diagnostics = validate(packet, schema)
    assert valid is False
    assert any("dependency-cycle" in item for item in diagnostics)


@pytest.mark.parametrize(
    "arguments, expected",
    [
        (["--schema", str(SCHEMA_PATH)], "provide a file path"),
        (
            ["--stdin", "--auto-fix", "--schema", str(SCHEMA_PATH)],
            "requires --state-file",
        ),
    ],
)
@pytest.mark.integration
def test_cli_usage_errors_are_reported(arguments, expected) -> None:
    """Verify invalid CLI argument combinations return exit code 2."""
    result = CliRunner().invoke(main, arguments)
    assert result.exit_code == 2
    assert expected in result.output


@pytest.mark.integration
def test_cli_parse_and_schema_load_errors_are_reported(tmp_path: Path) -> None:
    """Verify malformed JSON and bad schema files return clear CLI errors."""
    invalid_json = tmp_path / "invalid.json"
    invalid_json.write_text("not json", encoding="utf-8")
    result = CliRunner().invoke(
        main, [str(invalid_json), "--schema", str(SCHEMA_PATH)]
    )
    assert result.exit_code == 2
    assert "invalid JSON" in result.output

    invalid_schema = tmp_path / "schema.json"
    invalid_schema.write_text("not json", encoding="utf-8")
    result = CliRunner().invoke(
        main, [str(invalid_json), "--schema", str(invalid_schema)]
    )
    assert result.exit_code == 3
    assert "failed to load schema" in result.stderr
    assert "Error:" in result.stderr
    assert "Traceback" not in result.output
