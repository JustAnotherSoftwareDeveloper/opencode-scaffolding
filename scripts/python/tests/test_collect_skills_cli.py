"""CLI integration tests for collect-skills."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli.collect_skills import main
from lib.skill_catalog import CatalogDiscoveryError, Skill, SkillIndex
from lib.skill_catalog import discovery as catalog_discovery

pytestmark = pytest.mark.integration


def _populate(index: SkillIndex, **_: object) -> None:
    index.add(
        Skill(
            name="alpha",
            description="Alpha",
            class_="operation",
            path="/tmp/alpha/SKILL.md",
            source="project",
        )
    )
    index.add(
        Skill(
            name="beta",
            description="Beta",
            class_="documentation",
            path="/tmp/beta/SKILL.md",
            source="project",
        )
    )


def test_stdout_is_json_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep verbose CLI stdout strictly valid JSON."""
    monkeypatch.setattr(catalog_discovery, "discover_all_skills", _populate)
    result = CliRunner().invoke(main, ["--verbose"])
    assert result.exit_code == 0
    assert result.stderr == ""
    assert [item["name"] for item in json.loads(result.stdout)] == [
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
    assert [item["name"] for item in json.loads(result.stdout)] == ["alpha"]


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
    assert [item["name"] for item in json.loads(destination.read_text())] == [
        "alpha",
        "beta",
    ]
    assert list(tmp_path.glob(".*.tmp")) == []


def test_malformed_yaml_fails_closed_without_stdout(tmp_path: Path) -> None:
    """Reject malformed YAML without emitting anything on stdout."""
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
