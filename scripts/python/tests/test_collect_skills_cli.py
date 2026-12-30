"""CLI integration tests for collect-skills."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.collect_skills import main
from lib.skill_catalog import (
    CatalogDiscoveryError,
    Skill,
    SkillClass,
    SkillIndex,
    SourceScope,
)
from lib.skill_catalog import discovery as catalog_discovery

pytestmark = pytest.mark.integration


def _populate(index: SkillIndex, **_: object) -> None:
    index.add(
        Skill(
            id="alpha",
            name="alpha",
            description="Alpha",
            class_=SkillClass.OPERATION,
            path="/tmp/alpha/SKILL.md",
            source="project",
            scope=SourceScope.OPENCODE_PROJECT,
        )
    )
    index.add(
        Skill(
            id="beta",
            name="beta",
            description="Beta",
            class_=SkillClass.DOCUMENTATION,
            path="/tmp/beta/SKILL.md",
            source="project",
            scope=SourceScope.OPENCODE_PROJECT,
        )
    )


def test_stdout_is_json_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep verbose CLI stdout strictly valid JSON."""
    monkeypatch.setattr(catalog_discovery, "discover_all_skills", _populate)
    result = CliRunner().invoke(main, ["--verbose"])
    assert result.exit_code == 0
    assert result.stderr == ""
    assert [item["id"] for item in json.loads(result.stdout)] == [
        "alpha",
        "beta",
    ]


def test_class_filter_returns_matching_skills(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Filter collected skills by --class after finalization."""
    monkeypatch.setattr(catalog_discovery, "discover_all_skills", _populate)
    result = CliRunner().invoke(main, ["--class", "operation"])
    assert result.exit_code == 0
    assert [item["id"] for item in json.loads(result.stdout)] == ["alpha"]


def test_failure_leaves_no_partial_destination(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Emit Error on stderr and leave no partial file on discovery error."""
    destination = tmp_path / "inventory.json"

    def fail(*_: object, **__: object) -> None:
        raise CatalogDiscoveryError("bad metadata")

    monkeypatch.setattr(catalog_discovery, "discover_all_skills", fail)
    result = CliRunner().invoke(main, ["--output", str(destination)])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "Error: bad metadata" in result.stderr
    assert not destination.exists()


def test_output_replaces_atomically(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Atomically replace an existing --output destination."""
    monkeypatch.setattr(catalog_discovery, "discover_all_skills", _populate)
    destination = tmp_path / "inventory.json"
    destination.write_text("old", encoding="utf-8")

    result = CliRunner().invoke(main, ["--output", str(destination)])
    assert result.exit_code == 0
    assert result.stdout == ""
    assert [item["id"] for item in json.loads(destination.read_text())] == [
        "alpha",
        "beta",
    ]
    assert list(tmp_path.glob(".*.tmp")) == []


def test_malformed_yaml_fails_closed_without_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reject malformed YAML without emitting anything on stdout."""
    monkeypatch.setattr(
        Path, "home", classmethod(lambda _cls: tmp_path / "empty-home")
    )
    skills = tmp_path / "skills"
    (skills / "broken").mkdir(parents=True)
    (skills / "broken" / "SKILL.md").write_text(
        "---\nname: [unterminated\n---\n", encoding="utf-8"
    )
    result = CliRunner().invoke(
        main,
        [
            "--project-root",
            str(tmp_path),
            "--config-dir",
            str(tmp_path / "empty-config"),
            "--extra-paths",
            str(skills),
        ],
    )
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "Error:" in result.stderr


def test_cli_discovers_v2_config_sources_and_no_config_sources_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify --no-config-sources toggles opencode.jsonc skills loading."""
    home = tmp_path / "home"
    proj = home / "app"
    cfg_dir = home / ".config" / "opencode"
    extra_from_cfg = tmp_path / "cfg-declared"
    (extra_from_cfg / "from-cfg").mkdir(parents=True)
    (extra_from_cfg / "from-cfg" / "SKILL.md").write_text(
        "---\nname: From Config\ndescription: Declared in JSONC.\n---\n",
        encoding="utf-8",
    )
    proj.mkdir(parents=True)
    (proj / "opencode.jsonc").write_text(
        f'{{\n  // JSONC skills array\n  "skills": [\n'
        f'    "{extra_from_cfg}",\n  ],\n}}\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))

    with_cfg = CliRunner().invoke(
        main,
        ["--project-root", str(proj), "--config-dir", str(cfg_dir)],
    )
    assert with_cfg.exit_code == 0
    assert [item["id"] for item in json.loads(with_cfg.stdout)] == ["from-cfg"]

    without_cfg = CliRunner().invoke(
        main,
        [
            "--project-root",
            str(proj),
            "--config-dir",
            str(cfg_dir),
            "--no-config-sources",
        ],
    )
    assert without_cfg.exit_code == 0
    assert json.loads(without_cfg.stdout) == []
