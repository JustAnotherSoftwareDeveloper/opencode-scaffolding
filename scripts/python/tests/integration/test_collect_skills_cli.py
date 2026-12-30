"""Black-box Click integration tests for the collect-skills CLI."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from cli.collect_skills import main

if TYPE_CHECKING:
    from pathlib import Path

    from click.testing import CliRunner

pytestmark = pytest.mark.integration


def _strict_skill_md(
    name: str,
    *,
    description: str = "Run skill.",
    skill_class: str = "operation",
    role: str = "owner",
) -> str:
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {description}\n"
        f"class: {skill_class}\n"
        "selection:\n"
        f"  role: {role}\n"
        "  tags:\n"
        "    actions:\n"
        "      - run\n"
        "---\n"
        f"# {name}\n"
    )


def test_collect_skills_cli_help(runner: CliRunner) -> None:
    for flag in ("-h", "--help"):
        result = runner.invoke(main, [flag])
        assert result.exit_code == 0
        for option in (
            "--project-root",
            "--config-dir",
            "--extra-paths",
            "--include-archive",
            "--no-config-sources",
            "--class",
            "--verbose",
            "--output",
        ):
            assert option in result.stdout


def test_collect_skills_cli_full_workflow_flags_and_output_file(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    proj = tmp_path / "proj"
    cfg_declared = tmp_path / "cfg-declared"
    extra_one = tmp_path / "extra-one"
    extra_two = tmp_path / "extra-two"

    (cfg / "archive" / "skills" / "archived-skill").mkdir(parents=True)
    (cfg / "archive" / "skills" / "archived-skill" / "SKILL.md").write_text(
        _strict_skill_md(
            "archived-skill",
            skill_class="documentation",
            role="reference",
        ),
        encoding="utf-8",
    )

    (proj / ".opencode" / "skills" / "proj-op").mkdir(parents=True)
    (proj / ".opencode" / "skills" / "proj-op" / "SKILL.md").write_text(
        _strict_skill_md("proj-op", skill_class="operation"),
        encoding="utf-8",
    )

    (cfg_declared / "cfg-skill").mkdir(parents=True)
    (cfg_declared / "cfg-skill" / "SKILL.md").write_text(
        _strict_skill_md("cfg-skill", skill_class="planning", role="reference"),
        encoding="utf-8",
    )
    (proj / "opencode.jsonc").write_text(
        "{\n"
        "  // Project skill path\n"
        f'  "skills": ["{cfg_declared}", "https://example.com/skip"],\n'
        "}\n",
        encoding="utf-8",
    )

    (extra_one / "override-me").mkdir(parents=True)
    (extra_one / "override-me" / "SKILL.md").write_text(
        _strict_skill_md(
            "override-me",
            description="First extra wins? No.",
            skill_class="inline",
        ),
        encoding="utf-8",
    )
    (extra_two / "override-me").mkdir(parents=True)
    (extra_two / "override-me" / "SKILL.md").write_text(
        _strict_skill_md(
            "override-me",
            description="Second extra wins.",
            skill_class="inline",
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("HOME", str(home))

    # Default run includes config sources, skips archive, resolves extra order.
    res = runner.invoke(
        main,
        [
            "--project-root",
            str(proj),
            "--config-dir",
            str(cfg),
            "--extra-paths",
            str(extra_one),
            "--extra-paths",
            str(extra_two),
            "-v",
        ],
    )
    assert res.exit_code == 0, res.stderr
    records = {item["id"]: item for item in json.loads(res.stdout)}
    assert set(records) == {"proj-op", "cfg-skill", "override-me"}
    assert records["override-me"]["description"] == "Second extra wins."
    assert "[collect-skills] Skipped remote skill catalog URL" in res.stderr
    assert "Warning: Shadowing 'override-me'" in res.stderr

    # --no-config-sources excludes cfg-skill; --include-archive adds archived-skill.
    res_flags = runner.invoke(
        main,
        [
            "--project-root",
            str(proj),
            "--config-dir",
            str(cfg),
            "--no-config-sources",
            "--include-archive",
        ],
    )
    assert res_flags.exit_code == 0, res_flags.stderr
    assert [item["id"] for item in json.loads(res_flags.stdout)] == [
        "archived-skill",
        "proj-op",
    ]

    # Repeatable --class filter + -o into a not-yet-created parent directory.
    out_path = tmp_path / "artifacts" / "out" / "skills.json"
    res_out = runner.invoke(
        main,
        [
            "--project-root",
            str(proj),
            "--config-dir",
            str(cfg),
            "--include-archive",
            "--class",
            "operation",
            "--class",
            "planning",
            "-o",
            str(out_path),
        ],
    )
    assert res_out.exit_code == 0, res_out.stderr
    assert res_out.stdout == ""
    assert out_path.is_file()
    assert [
        item["id"] for item in json.loads(out_path.read_text(encoding="utf-8"))
    ] == [
        "cfg-skill",
        "proj-op",
    ]


def test_collect_skills_cli_failure_and_usage_exit_codes(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    cfg.mkdir(parents=True)
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "opencode.jsonc").write_text('{"skills": 42}', encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))

    # Exit 1: invalid config JSONC fails closed.
    bad_cfg_res = runner.invoke(
        main,
        ["--project-root", str(proj), "--config-dir", str(cfg)],
    )
    assert bad_cfg_res.exit_code == 1
    assert "Error:" in bad_cfg_res.stderr

    # Exit 2: invalid --class choice.
    bad_class_res = runner.invoke(
        main,
        [
            "--project-root",
            str(proj),
            "--config-dir",
            str(cfg),
            "--no-config-sources",
            "--class",
            "not-a-class",
        ],
    )
    assert bad_class_res.exit_code == 2

    # Exit 2: passing a regular file as --project-root.
    file_path = tmp_path / "not-a-dir"
    file_path.write_text("hi", encoding="utf-8")
    bad_root_res = runner.invoke(main, ["--project-root", str(file_path)])
    assert bad_root_res.exit_code == 2
