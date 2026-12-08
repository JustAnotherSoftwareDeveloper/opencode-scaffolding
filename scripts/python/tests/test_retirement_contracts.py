"""Retirement contracts for the superseded skill validators.

The Python aggregate modules, their support helpers, and the
``skill-validator`` entrypoint are absent. The JavaScript validator and the
skill-architect schema mirror are absent too. The duplicate collector
``validate_skill_frontmatter`` helper, its ``SKILL_NAME_RE`` pattern, and its
package export are retired. The canonical rule engine, the retained metadata
and shape projections, the collector's ``extract_frontmatter`` discovery path,
and the shell ``validate-skill-meta`` sweep remain.
"""

from __future__ import annotations

import importlib
import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from cli import validate_skill_md, validate_skill_meta

pytestmark = pytest.mark.unit

PROJECT = Path(__file__).resolve().parents[1]
SRC = PROJECT / "src"
REPO_ROOT = PROJECT.parents[1]
GOLDENS = PROJECT / "tests/goldens/legacy-validator"

RETIRED_MODULES = (
    "cli.skill_validator",
    "lib.skill_validator.checks",
    "lib.skill_validator.registry",
    "lib.skill_validator.skill_md",
    "lib.skill_validator.helpers",
)

RETIRED_PATHS = (
    SRC / "cli/skill_validator.py",
    SRC / "lib/skill_validator/checks.py",
    SRC / "lib/skill_validator/registry.py",
    SRC / "lib/skill_validator/skill_md.py",
    SRC / "lib/skill_validator/helpers.py",
)

RETIRED_JAVASCRIPT_PATHS = (
    REPO_ROOT / "scripts/validate-skills.js",
    REPO_ROOT
    / "skills/skill-architect/references/skill-selection-profile.schema.json",
)


@pytest.mark.parametrize("module_name", RETIRED_MODULES)
def test_retired_modules_are_not_importable(module_name: str) -> None:
    """No caller can import a retired aggregate module."""
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module_name)


@pytest.mark.parametrize("path", RETIRED_PATHS)
def test_retired_source_paths_are_absent(path: Path) -> None:
    """The retired source files no longer exist."""
    assert not path.exists()


def test_skill_validator_entrypoint_is_unregistered() -> None:
    """Only the retained projection commands remain registered."""
    data = tomllib.loads(
        (PROJECT / "pyproject.toml").read_text(encoding="utf-8")
    )
    scripts = data["project"]["scripts"]

    assert "skill-validator" not in scripts
    assert "validate-skill-md" in scripts
    assert "validate-skill-meta" in scripts


def test_package_init_exposes_no_aggregate_surface() -> None:
    """The package exposes the canonical subpackage, not legacy names."""
    package = importlib.import_module("lib.skill_validator")

    for name in (
        "ALL_CHECKS",
        "CheckResult",
        "checks",
        "helpers",
        "registry",
        "run_all",
        "skill_md",
        "validate_skill_file",
    ):
        assert not hasattr(package, name), name

    assert importlib.import_module("lib.skill_validator.canonical")


def test_retained_projections_still_run() -> None:
    """The retained metadata and shape commands still validate goldens."""
    shape = CliRunner().invoke(
        validate_skill_md.main,
        [str(GOLDENS / "shape/valid-shape/SKILL.md")],
    )
    assert shape.exit_code == 0, shape.output

    metadata = CliRunner().invoke(
        validate_skill_meta.main,
        [str(GOLDENS / "meta/valid-skill/SKILL.md"), "--format", "json"],
    )
    assert metadata.exit_code == 0, metadata.output


def test_shell_validate_skill_meta_sweep_remains() -> None:
    """The shell Makefile still owns its metadata sweep."""
    makefile = (REPO_ROOT / "scripts/shell/Makefile").read_text(
        encoding="utf-8"
    )

    assert "\nvalidate-skill-meta:\n" in makefile
    assert 'validate-skill-meta "$(SKILLS_DIR)"' in makefile


@pytest.mark.parametrize("path", RETIRED_JAVASCRIPT_PATHS)
def test_retired_javascript_paths_are_absent(path: Path) -> None:
    """The JavaScript validator and its schema mirror no longer exist."""
    assert not path.exists()


RETIRED_COLLECTOR_PARSER_SYMBOLS = (
    "validate_skill_frontmatter",
    "SKILL_NAME_RE",
)

RETIRED_COLLECTOR_EXPORTS = ("validate_skill_frontmatter",)

# External-use decision: a repository-wide search of docs, scripts, and skills
# finds only these tests, the package re-export, and the retired aggregate
# importer. The shared-library guidance references the ``parser`` module, not
# this symbol, and ``lib.*`` is an internal project surface rather than a
# published API. No alias is retained.


@pytest.mark.parametrize("name", RETIRED_COLLECTOR_PARSER_SYMBOLS)
def test_retired_collector_parser_symbols_are_absent(name: str) -> None:
    """The duplicate collector validation helper and its pattern are gone."""
    parser = importlib.import_module("lib.collect_skills.parser")
    assert not hasattr(parser, name), name


@pytest.mark.parametrize("name", RETIRED_COLLECTOR_EXPORTS)
def test_retired_collector_exports_are_absent(name: str) -> None:
    """The package no longer re-exports the retired validation helper."""
    package = importlib.import_module("lib.collect_skills")
    assert not hasattr(package, name), name
    assert name not in package.__all__


def test_retained_collector_extraction_surface_remains() -> None:
    """Discovery keeps its extraction path and the parsing helper file."""
    parser = importlib.import_module("lib.collect_skills.parser")
    package = importlib.import_module("lib.collect_skills")

    assert callable(parser.extract_frontmatter)
    assert package.extract_frontmatter is parser.extract_frontmatter
    assert (SRC / "lib/collect_skills/parser.py").is_file()
    assert (SRC / "lib/collect_skills/skill_md.py").is_file()


def test_retained_collector_extraction_reads_frontmatter(
    tmp_path: Path,
) -> None:
    """The retained extraction keeps its discovery-facing behavior."""
    from lib.collect_skills.parser import extract_frontmatter

    skill_file = tmp_path / "SKILL.md"
    skill_file.write_text(
        "---\nname: retained-skill\n---\n1. Apply the rule.\n",
        encoding="utf-8",
    )
    assert extract_frontmatter(skill_file) == {"name": "retained-skill"}
    no_frontmatter = tmp_path / "body.md"
    no_frontmatter.write_text("body only\n", encoding="utf-8")
    assert extract_frontmatter(no_frontmatter) is None


def test_collector_discovery_remains_available() -> None:
    """The discovery surface used by the collector CLI still imports."""
    discovery = importlib.import_module("lib.collect_skills.discovery")
    assert callable(discovery.discover_skills_from_root)
    assert callable(discovery.discover_all_skills)


def test_aggregate_golden_evidence_is_preserved() -> None:
    """Retiring the engine does not delete its captured golden data."""
    for name in (
        "valid-json.out",
        "valid-json.exit",
        "invalid-json.out",
        "invalid-json.exit",
    ):
        assert (GOLDENS / "aggregate" / name).is_file()
    assert (GOLDENS / "aggregate/valid-skill/SKILL.md").is_file()
    assert (GOLDENS / "aggregate/invalid-skill/SKILL.md").is_file()
