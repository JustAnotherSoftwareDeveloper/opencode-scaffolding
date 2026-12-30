"""Unit tests for the cli.collect_skills Click callback and default helpers."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner

from cli.collect_skills import main

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _strict_skill_md(name: str, *, skill_class: str = "operation") -> str:
    return (
        "---\n"
        f"name: {name}\n"
        f"description: Run {name}.\n"
        f"class: {skill_class}\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions:\n"
        "      - run\n"
        "---\n"
        f"# {name}\n"
    )


def test_callback_stdout_class_filter_and_verbose_output(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert main.callback is not None
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    proj = tmp_path / "proj"
    extra_a = tmp_path / "extra-a"
    extra_b = tmp_path / "extra-b"
    missing_extra = tmp_path / "missing-extra"

    (proj / ".opencode" / "skills" / "alpha").mkdir(parents=True)
    (proj / ".opencode" / "skills" / "alpha" / "SKILL.md").write_text(
        _strict_skill_md("alpha", skill_class="operation"),
        encoding="utf-8",
    )
    (extra_a / "beta").mkdir(parents=True)
    (extra_a / "beta" / "SKILL.md").write_text(
        _strict_skill_md("beta", skill_class="documentation"),
        encoding="utf-8",
    )
    (extra_b / "beta").mkdir(parents=True)
    (extra_b / "beta" / "SKILL.md").write_text(
        _strict_skill_md("beta", skill_class="planning"),
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(home))

    # Non-verbose filtered stdout emission.
    main.callback(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(extra_a, extra_b),
        include_archive=False,
        no_config_sources=True,
        class_filters=("operation",),
        verbose=False,
        output=None,
    )
    captured = capsys.readouterr()
    assert [item["id"] for item in json.loads(captured.out)] == ["alpha"]
    assert captured.err == ""

    # Verbose emission includes both diagnostics and shadowing warnings on stderr.
    main.callback(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(extra_a, extra_b, missing_extra),
        include_archive=False,
        no_config_sources=True,
        class_filters=(),
        verbose=True,
        output=None,
    )
    verbose_captured = capsys.readouterr()
    assert [item["id"] for item in json.loads(verbose_captured.out)] == [
        "alpha",
        "beta",
    ]
    assert "[collect-skills]" in verbose_captured.err
    assert "Warning: Shadowing 'beta'" in verbose_captured.err


def test_callback_writes_output_into_missing_parent_dir(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert main.callback is not None
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    proj = tmp_path / "proj"
    (proj / ".opencode" / "skills" / "gamma").mkdir(parents=True)
    (proj / ".opencode" / "skills" / "gamma" / "SKILL.md").write_text(
        _strict_skill_md("gamma"),
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(home))

    out_file = tmp_path / "nested" / "deep" / "catalog.json"
    main.callback(
        project_root=proj,
        config_dir=cfg,
        extra_paths=(),
        include_archive=False,
        no_config_sources=True,
        class_filters=(),
        verbose=True,
        output=out_file,
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    assert out_file.is_file()
    raw = out_file.read_text(encoding="utf-8")
    assert raw.endswith("\n")
    assert [item["id"] for item in json.loads(raw)] == ["gamma"]


def test_callback_exits_one_on_discovery_and_os_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert main.callback is not None
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    proj = tmp_path / "proj"
    (proj / ".opencode" / "skills").mkdir(parents=True)
    (proj / ".opencode" / "skills" / "broken.md").write_text(
        "---\nname: 123\n---\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(home))

    # CatalogDiscoveryError -> exit code 1 with Error: line on stderr.
    with pytest.raises(SystemExit) as disc_exc:
        main.callback(
            project_root=proj,
            config_dir=cfg,
            extra_paths=(),
            include_archive=False,
            no_config_sources=True,
            class_filters=(),
            verbose=False,
            output=None,
        )
    assert disc_exc.value.code == 1
    assert "Error:" in capsys.readouterr().err

    # OSError during output write (parent is a regular file) -> exit code 1.
    clean_proj = tmp_path / "clean-proj"
    clean_proj.mkdir()
    blocker = tmp_path / "blocker-file"
    blocker.write_text("not a directory", encoding="utf-8")

    with pytest.raises(SystemExit) as os_exc:
        main.callback(
            project_root=clean_proj,
            config_dir=cfg,
            extra_paths=(),
            include_archive=False,
            no_config_sources=True,
            class_filters=(),
            verbose=False,
            output=blocker / "out.json",
        )
    assert os_exc.value.code == 1
    assert "Error:" in capsys.readouterr().err


def test_default_config_dir_option_uses_home_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    default_cfg_skills = home / ".config" / "opencode" / "skills" / "home-skill"
    default_cfg_skills.mkdir(parents=True)
    (default_cfg_skills / "SKILL.md").write_text(
        _strict_skill_md("home-skill"),
        encoding="utf-8",
    )
    proj = tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setenv("HOME", str(home))

    runner = CliRunner()
    result = runner.invoke(
        main,
        ["--project-root", str(proj), "--no-config-sources"],
    )
    assert result.exit_code == 0, result.stderr
    assert [item["id"] for item in json.loads(result.stdout)] == ["home-skill"]
