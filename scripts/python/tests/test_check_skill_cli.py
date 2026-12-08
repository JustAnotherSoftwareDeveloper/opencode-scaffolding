"""Integration tests for the ``check-skill`` module command."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from click.testing import CliRunner

import cli.check_skill as check_skill
from cli.check_skill import main

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def profile_data(name: str) -> dict[str, Any]:
    """Build one valid operation profile for CLI fixtures."""
    return {
        "name": name,
        "description": "Use when validating a CLI transport skill",
        "class": "operation",
        "selection": {"role": "owner", "tags": {"actions": ["validate"]}},
    }


def write_skill(
    repo: Path,
    name: str = "demo",
    *,
    body: str | None = None,
    files: dict[str, str] | None = None,
) -> Path:
    """Write one skill workspace under *repo* and return its root."""
    root = repo / "skills" / name
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(profile_data(name), sort_keys=False)
        + "---"
        + (body if body is not None else "\n1. Apply the rule.\n"),
        encoding="utf-8",
    )
    for relative, content in (files or {}).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def make_repo(tmp_path: Path) -> Path:
    """Create an empty effective repository root."""
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo


def invoke(
    runner: CliRunner,
    repo: Path,
    skill: str,
    destination: Path,
    *,
    require_list: str | None = None,
) -> Any:
    """Invoke the command with the adapter contract flags."""
    arguments = [
        "--root",
        str(repo),
        "--skill",
        skill,
        "--selected-paths",
        str(destination),
    ]
    if require_list is not None:
        arguments.extend(["--require-list", require_list])
    return runner.invoke(main, arguments)


def test_cli_writes_a_complete_selected_path_stream(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A valid relative selection exits zero and writes NUL-terminated paths."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, "skills/demo", destination)
    assert result.exit_code == 0, result.output
    payload = destination.read_bytes()
    assert payload.endswith(b"\x00")
    entries = payload[:-1].split(b"\x00")
    assert entries
    assert str((skill / "SKILL.md").resolve()).encode() in entries
    assert result.output == ""


def test_cli_accepts_an_absolute_skill_path(
    tmp_path: Path, runner: CliRunner
) -> None:
    """An absolute path contained in the root selects the same workspace."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, str(skill), destination)
    assert result.exit_code == 0, result.output
    assert destination.read_bytes().endswith(b"\x00")


def test_cli_rejects_a_generic_directory(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A directory without SKILL.md fails as invalid input before output."""
    repo = make_repo(tmp_path)
    (repo / "skills" / "generic").mkdir(parents=True)
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, "skills/generic", destination)
    assert result.exit_code == 2
    assert "does not select a skill workspace" in result.output
    assert not destination.exists()


def test_cli_rejects_an_outside_root_skill(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A skill path that escapes the effective root fails as invalid input."""
    repo = make_repo(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, "../outside", destination)
    assert result.exit_code == 2
    assert "escapes the effective root" in result.output
    assert not destination.exists()


def test_cli_rejects_a_missing_or_non_directory_root(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A missing root is invalid input rather than a traceback."""
    directory = tmp_path / "missing"
    destination = tmp_path / "selected.bin"
    result = invoke(runner, directory, "skills/demo", destination)
    assert result.exit_code == 2
    assert "not a directory" in result.output


def test_cli_fails_on_canonical_errors(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A canonical error exits nonzero and writes no stream."""
    repo = make_repo(tmp_path)
    write_skill(repo, body="\n1. Apply.\n\n[missing](missing.md)\n")
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, "skills/demo", destination)
    assert result.exit_code == 1
    assert "LINK-001 error" in result.output
    assert not destination.exists()


def test_cli_returns_zero_for_advisory_warnings(
    tmp_path: Path, runner: CliRunner
) -> None:
    """A warning-only result exits zero and still emits the stream."""
    repo = make_repo(tmp_path)
    write_skill(repo, files={"reference/extra.md": "# Extra\n"})
    destination = tmp_path / "selected.bin"
    result = invoke(runner, repo, "skills/demo", destination)
    assert result.exit_code == 0, result.output
    assert "ROUTE-001 warning" in result.output
    assert destination.read_bytes().endswith(b"\x00")


def test_cli_require_list_blocks_without_a_witness_and_passes_with_one(
    tmp_path: Path, runner: CliRunner
) -> None:
    """The optional require list is resolved and enforced by ROUTE-001."""
    repo = make_repo(tmp_path)
    write_skill(repo, files={"reference/detail.md": "# Detail\n"})
    destination = tmp_path / "selected.bin"
    blocked = invoke(
        runner,
        repo,
        "skills/demo",
        destination,
        require_list="reference/detail.md",
    )
    assert blocked.exit_code == 1
    assert "ROUTE-001 error" in blocked.output
    assert not destination.exists()

    write_skill(
        repo,
        name="linked",
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.md)\n",
    )
    passed = invoke(
        runner,
        repo,
        "skills/linked",
        destination,
        require_list="reference/detail.md",
    )
    assert passed.exit_code == 0, passed.output
    assert destination.read_bytes().endswith(b"\x00")


def test_cli_does_not_prevalidate_a_malformed_stream(
    tmp_path: Path, runner: CliRunner
) -> None:
    """The adapter overwrites a malformed file instead of validating it."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    destination = tmp_path / "selected.bin"
    destination.write_bytes(b"malformed-nonempty")
    result = invoke(runner, repo, "skills/demo", destination)
    assert result.exit_code == 0, result.output
    payload = destination.read_bytes()
    assert payload.endswith(b"\x00")
    assert b"malformed-nonempty" not in payload


def test_cli_reports_a_producer_error(
    tmp_path: Path, runner: CliRunner
) -> None:
    """An unwritable output path exits nonzero."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    destination = tmp_path / "missing" / "selected.bin"
    result = invoke(runner, repo, "skills/demo", destination)
    assert result.exit_code == 1
    assert "cannot create the selected-path stream" in result.output


def test_cli_reports_an_unexpected_adapter_failure(
    tmp_path: Path, runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unexpected producer failure fails closed without a traceback."""

    def explode(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(check_skill, "run_adapter", explode)
    repo = make_repo(tmp_path)
    result = invoke(runner, repo, "skills/demo", tmp_path / "out.bin")
    assert result.exit_code == 1
    assert "unexpected adapter failure: boom" in result.output


def test_module_invocation_needs_no_registered_entrypoint(
    tmp_path: Path,
) -> None:
    """``python -m cli.check_skill`` runs with the project module path."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    destination = tmp_path / "selected.bin"
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "src")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "cli.check_skill",
            "--root",
            str(repo),
            "--skill",
            "skills/demo",
            "--selected-paths",
            str(destination),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        check=False,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    payload = destination.read_bytes()
    assert payload.endswith(b"\x00")
    assert str((skill / "SKILL.md").resolve()).encode() in payload


def test_pyproject_does_not_register_a_check_skill_entrypoint() -> None:
    """The module invocation contract leaves ``[project.scripts]`` unchanged."""
    text = (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    scripts = text.split("[project.scripts]", 1)[1].split("\n[", 1)[0]
    assert "check-skill" not in scripts
    assert "check_skill" not in scripts
