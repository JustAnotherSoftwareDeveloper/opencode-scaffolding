"""Black-box Click integration tests for the validate-skill-meta CLI."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli.validate_skill_meta import main

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.integration


def _create_skill_md(path: Path, *, valid: bool) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if valid:
        body = (
            "---\n"
            "name: alpha-skill\n"
            "description: Valid alpha skill for CLI integration tests.\n"
            "class: operation\n"
            "selection:\n"
            "  role: owner\n"
            "  tags:\n"
            "    actions: [validate]\n"
            "---\n\n# Alpha Skill\n"
        )
    else:
        body = "---\nname: NotCanonical\n---\n# Invalid\n"
    path.write_text(body, encoding="utf-8")
    return path


def test_help_flag_and_usage_errors(runner: CliRunner, tmp_path: Path) -> None:
    help_res = runner.invoke(main, ["-h"])
    assert help_res.exit_code == 0
    assert "--format" in help_res.stdout
    assert "--verbose" in help_res.stdout

    no_args = runner.invoke(main, [])
    assert no_args.exit_code == 2

    missing = runner.invoke(main, [str(tmp_path / "does-not-exist.md")])
    assert missing.exit_code == 2

    bad_format = runner.invoke(main, ["--format", "xml", str(tmp_path)])
    assert bad_format.exit_code == 2


def test_single_valid_and_invalid_json_output(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    valid_path = _create_skill_md(tmp_path / "valid" / "SKILL.md", valid=True)
    valid_res = runner.invoke(main, [str(valid_path)])
    assert valid_res.exit_code == 0
    assert valid_res.stderr == ""
    assert json.loads(valid_res.stdout) == {"valid": True, "errors": []}

    invalid_path = _create_skill_md(tmp_path / "invalid" / "SKILL.md", valid=False)
    invalid_res = runner.invoke(main, [str(invalid_path)])
    assert invalid_res.exit_code == 1
    payload = json.loads(invalid_res.stdout)
    assert payload["valid"] is False
    assert isinstance(payload["errors"], list)
    assert len(payload["errors"]) >= 1


def test_multi_file_json_and_verbose_stderr_isolation(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    first = _create_skill_md(tmp_path / "one" / "SKILL.md", valid=True)
    second = _create_skill_md(tmp_path / "two" / "SKILL.md", valid=True)
    invalid = _create_skill_md(tmp_path / "three" / "SKILL.md", valid=False)

    all_valid = runner.invoke(main, ["--verbose", str(first), str(second)])
    assert all_valid.exit_code == 0
    assert f"Validating: {first.resolve()}" in all_valid.stderr
    assert f"Validating: {second.resolve()}" in all_valid.stderr
    assert json.loads(all_valid.stdout) == [
        {"valid": True, "errors": []},
        {"valid": True, "errors": []},
    ]

    mixed = runner.invoke(main, [str(first), str(invalid)])
    assert mixed.exit_code == 1
    results = json.loads(mixed.stdout)
    assert len(results) == 2
    assert results[0]["valid"] is True
    assert results[1]["valid"] is False


def test_text_output_format_valid_and_invalid(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    valid_path = _create_skill_md(tmp_path / "ok" / "SKILL.md", valid=True)
    invalid_path = _create_skill_md(tmp_path / "bad" / "SKILL.md", valid=False)

    ok_res = runner.invoke(main, ["--format", "text", str(valid_path)])
    assert ok_res.exit_code == 0
    assert ok_res.stdout == f"VALID {valid_path}\n"

    bad_res = runner.invoke(
        main,
        ["--format", "text", str(valid_path), str(invalid_path)],
    )
    assert bad_res.exit_code == 1
    assert f"VALID {valid_path}\n" in bad_res.stdout
    assert f"INVALID {invalid_path}\n" in bad_res.stdout
    assert "  - " in bad_res.stdout
