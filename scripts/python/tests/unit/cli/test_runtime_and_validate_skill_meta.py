"""Unit tests for cli.runtime primitives and cli.validate_skill_meta runner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from cli import validate_skill_meta
from cli.runtime import (
    CONTEXT_SETTINGS,
    ExitCode,
    NonEmptyPath,
    OutputFormat,
    emit_error_and_exit,
    format_error,
    format_json,
    interrupt_boundary,
)

if TYPE_CHECKING:
    from click.testing import CliRunner

    from lib.skill_metadata import SkillValidationResult

pytestmark = pytest.mark.unit


def _write_skill(path: Path, *, valid: bool) -> Path:
    if valid:
        content = (
            "---\n"
            "name: demo-skill\n"
            "description: Demo skill for unit testing.\n"
            "class: operation\n"
            "selection:\n"
            "  role: owner\n"
            "  tags:\n"
            "    actions: [run]\n"
            "---\n\n# Demo\n"
        )
    else:
        content = "---\nname: INVALID_NAME\n---\n# Broken\n"
    path.write_text(content, encoding="utf-8")
    return path


def test_runtime_constants_format_error_and_format_json() -> None:
    assert CONTEXT_SETTINGS["help_option_names"] == ["-h", "--help"]
    assert int(ExitCode.SUCCESS) == 0
    assert int(ExitCode.FAILURE) == 1
    assert int(ExitCode.USAGE) == 2
    assert int(ExitCode.ENVIRONMENT) == 3
    assert int(ExitCode.INTERRUPTED) == 130
    assert OutputFormat.JSON == "json"
    assert OutputFormat.TEXT == "text"

    assert format_error("boom") == "Error: boom"
    assert format_error(ValueError("bad")) == "Error: bad"

    encoded = format_json({"b": "café", "a": 1}, indent=2, sort_keys=True)
    assert '"café"' in encoded
    assert encoded.index('"a"') < encoded.index('"b"')
    assert json.loads(encoded) == {"a": 1, "b": "café"}

    with pytest.raises(TypeError):
        format_json({"path": Path("non-json.txt")})


def test_emit_error_and_exit_with_and_without_cause(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as no_cause:
        emit_error_and_exit("missing config", ExitCode.ENVIRONMENT)
    assert no_cause.value.code == 3
    assert no_cause.value.__cause__ is None
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: missing config\n"

    root_cause = ValueError("corrupt value")
    with pytest.raises(SystemExit) as with_cause:
        emit_error_and_exit("invalid input", ExitCode.USAGE, cause=root_cause)
    assert with_cause.value.code == 2
    assert with_cause.value.__cause__ is root_cause
    captured_cause = capsys.readouterr()
    assert captured_cause.out == ""
    assert captured_cause.err == "Error: invalid input\n"


def test_interrupt_boundary_normal_and_keyboard_interrupt(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with interrupt_boundary():
        pass
    assert capsys.readouterr().err == ""

    sigint = KeyboardInterrupt("ctrl-c")
    with pytest.raises(SystemExit) as exc_info, interrupt_boundary():
        raise sigint
    assert exc_info.value.code == int(ExitCode.INTERRUPTED)
    assert exc_info.value.__cause__ is sigint
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: interrupted\n"


def test_validate_skill_meta_runner_single_and_multi_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    valid_a = _write_skill(tmp_path / "a.md", valid=True)
    valid_b = _write_skill(tmp_path / "b.md", valid=True)
    invalid = _write_skill(tmp_path / "bad.md", valid=False)

    validate_skill_meta.run_validate_skill_meta(
        skill_paths=(valid_a,), output_format="json", verbose=False
    )
    out = capsys.readouterr()
    assert out.err == ""
    assert json.loads(out.out) == {"valid": True, "errors": []}

    validate_skill_meta.run_validate_skill_meta(
        skill_paths=(valid_a, valid_b), output_format="json", verbose=False
    )
    out_multi = capsys.readouterr()
    assert json.loads(out_multi.out) == [
        {"valid": True, "errors": []},
        {"valid": True, "errors": []},
    ]

    with pytest.raises(SystemExit) as exc_info:
        validate_skill_meta.run_validate_skill_meta(
            skill_paths=(valid_a, invalid), output_format="json", verbose=True
        )
    assert exc_info.value.code == int(ExitCode.FAILURE)
    out_mixed = capsys.readouterr()
    assert f"Validating: {valid_a.resolve()}" in out_mixed.err
    assert f"Validating: {invalid.resolve()}" in out_mixed.err
    parsed = json.loads(out_mixed.out)
    assert len(parsed) == 2
    assert parsed[0]["valid"] is True
    assert parsed[1]["valid"] is False
    assert len(parsed[1]["errors"]) >= 1


def test_non_empty_path_rejects_blank_and_converts_valid_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    param_type = NonEmptyPath(
        file_okay=False,
        path_type=Path,
        empty_message="path must not be blank",
    )
    for blank in ("", "   "):
        with pytest.raises(SystemExit) as exc_info:
            param_type.convert(blank, None, None)
        assert exc_info.value.code == int(ExitCode.USAGE)
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err == "Error: path must not be blank\n"

    assert param_type.convert("skills/demo", None, None) == Path("skills/demo")
    assert param_type.convert(Path("skills/demo"), None, None) == Path("skills/demo")


def test_validate_skill_meta_verbose_symlink_loop_exits_environment(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    loop_a = tmp_path / "loop_a"
    loop_b = tmp_path / "loop_b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)

    with pytest.raises(SystemExit) as exc_info:
        validate_skill_meta.run_validate_skill_meta(
            skill_paths=(loop_a,), output_format="json", verbose=True
        )
    assert exc_info.value.code == int(ExitCode.ENVIRONMENT)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("Error: ")


def test_validate_skill_meta_runner_text_and_interrupt(
    runner: CliRunner,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    valid_file = _write_skill(tmp_path / "ok.md", valid=True)
    invalid_file = _write_skill(tmp_path / "broken.md", valid=False)

    cli_res = runner.invoke(validate_skill_meta.main, [str(valid_file)])
    assert cli_res.exit_code == int(ExitCode.SUCCESS)
    assert json.loads(cli_res.stdout) == {"valid": True, "errors": []}

    validate_skill_meta.run_validate_skill_meta(
        skill_paths=(valid_file,), output_format="text", verbose=True
    )
    ok_out = capsys.readouterr()
    assert f"Validating: {valid_file.resolve()}" in ok_out.err
    assert ok_out.out == f"VALID {valid_file}\n"

    with pytest.raises(SystemExit) as exc_info:
        validate_skill_meta.run_validate_skill_meta(
            skill_paths=(valid_file, invalid_file),
            output_format="text",
            verbose=False,
        )
    assert exc_info.value.code == int(ExitCode.FAILURE)
    mixed_out = capsys.readouterr()
    assert mixed_out.err == ""
    assert f"VALID {valid_file}\n" in mixed_out.out
    assert f"INVALID {invalid_file}\n" in mixed_out.out
    assert "  - " in mixed_out.out

    def _raise_interrupt(_path: Path) -> SkillValidationResult:
        raise KeyboardInterrupt

    with pytest.raises(SystemExit) as int_exc:
        validate_skill_meta.run_validate_skill_meta(
            skill_paths=(valid_file,),
            output_format="json",
            verbose=False,
            validator=_raise_interrupt,
        )
    assert int_exc.value.code == int(ExitCode.INTERRUPTED)
    assert "Error: interrupted" in capsys.readouterr().err
