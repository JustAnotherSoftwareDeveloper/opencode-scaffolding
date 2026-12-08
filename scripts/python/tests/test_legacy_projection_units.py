"""Focused coverage for the switched legacy metadata and shape projections.

The compatibility entrypoints keep their historical result shapes, golden
JSON/text output, and ``0``/``1``/``2`` exits. The projection modules are
unit-tested here directly, and the switched Click commands are compared with
the captured goldens so a future change cannot silently drift.

Retirement state recorded by the aggregate retirement:

- Aggregate: the ``skill-validator`` console entry, ``cli.skill_validator``,
  ``run_all``, and the ``checks``/``registry``/``skill_md``/``helpers`` modules
  are retired. In-repo tests now use the canonical engine.
- JavaScript: the validator and the skill-architect schema mirror are
  retired. The captured goldens preserve the former behavior, and no active
  guidance or test invokes the removed path.
- Collector helper: the duplicate ``validate_skill_frontmatter`` helper, its
  ``SKILL_NAME_RE`` pattern, and its package re-export are retired. Discovery
  uses ``extract_frontmatter`` plus ``normalize_skill_metadata`` directly.
- Shape CLI re-exports: ``cli/validate_skill_md.py`` now imports only the
  canonical projection; the frozen ``lib.skill_validator.skill_md`` re-exports
  were reconciled during aggregate retirement.
- The schema pointer test in ``test_canonical_schema_pointer.py`` now asserts
  the canonical package schema is the sole selection schema after the mirror
  retirement.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner, Result

from cli import validate_skill_md, validate_skill_meta
from lib.skill_metadata import projection as metadata_projection
from lib.skill_validator.canonical.projection import project_skill_document
from lib.validate_skill_meta import core as metadata_core

pytestmark = pytest.mark.unit

PROJECT = Path(__file__).resolve().parents[1]
GOLDENS = PROJECT / "tests/goldens/legacy-validator"
GOLDEN_BASE = "tests/goldens/legacy-validator"


@pytest.fixture(autouse=True)
def _project_working_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve the CLI's relative golden paths from the project root."""
    monkeypatch.chdir(PROJECT)


def _golden(suite: str, name: str) -> str:
    """Read one golden file as UTF-8 text."""
    return (GOLDENS / suite / name).read_text(encoding="utf-8")


def _assert_cli_golden(suite: str, case: str, result: Result) -> None:
    """Compare a Click result's output and exit code to its goldens."""
    assert result.exit_code == int(_golden(suite, f"{case}.exit").strip())
    assert result.output == _golden(suite, f"{case}.out")


METADATA_CASES = [
    (
        "single-valid-json",
        ["--format", "json", f"{GOLDEN_BASE}/meta/valid-skill/SKILL.md"],
    ),
    (
        "single-valid-text",
        ["--format", "text", f"{GOLDEN_BASE}/meta/valid-skill/SKILL.md"],
    ),
    (
        "single-invalid-json",
        ["--format", "json", f"{GOLDEN_BASE}/meta/invalid-meta/SKILL.md"],
    ),
    (
        "single-invalid-text",
        ["--format", "text", f"{GOLDEN_BASE}/meta/invalid-meta/SKILL.md"],
    ),
    (
        "multi-valid-json",
        [
            "--format",
            "json",
            f"{GOLDEN_BASE}/meta/valid-skill/SKILL.md",
            f"{GOLDEN_BASE}/meta/valid-second/SKILL.md",
        ],
    ),
    (
        "multi-invalid-text",
        [
            "--format",
            "text",
            f"{GOLDEN_BASE}/meta/valid-skill/SKILL.md",
            f"{GOLDEN_BASE}/meta/invalid-meta/SKILL.md",
        ],
    ),
    ("no-args", []),
]


@pytest.mark.parametrize(("case", "args"), METADATA_CASES)
def test_switched_metadata_cli_matches_goldens(
    case: str, args: list[str]
) -> None:
    """The switched metadata command preserves golden output and exits."""
    result = CliRunner().invoke(validate_skill_meta.main, args)
    _assert_cli_golden("meta", case, result)


SHAPE_CASES = [
    ("single-valid-json", [f"{GOLDEN_BASE}/shape/valid-shape/SKILL.md"]),
    ("single-invalid-json", [f"{GOLDEN_BASE}/shape/invalid-body/SKILL.md"]),
    (
        "multi-json",
        [
            f"{GOLDEN_BASE}/shape/valid-shape/SKILL.md",
            f"{GOLDEN_BASE}/shape/invalid-body/SKILL.md",
            f"{GOLDEN_BASE}/shape/name-mismatch/SKILL.md",
        ],
    ),
    ("no-args", []),
]


@pytest.mark.parametrize(("case", "args"), SHAPE_CASES)
def test_switched_shape_cli_matches_goldens(case: str, args: list[str]) -> None:
    """The switched shape command preserves golden output and exits."""
    result = CliRunner().invoke(validate_skill_md.main, args)
    _assert_cli_golden("shape", case, result)


def _profile(
    name: str = "demo", skill_class: str = "operation"
) -> dict[str, object]:
    """Build one valid profile for a projection fixture."""
    role = "reference" if skill_class == "documentation" else "owner"
    return {
        "name": name,
        "description": "Use when validating a projection fixture",
        "class": skill_class,
        "selection": {"role": role, "tags": {"actions": ["validate"]}},
    }


def _write_skill(
    root: Path,
    name: str = "demo",
    *,
    data: dict[str, object] | None = None,
    body: str = "\n1. Apply the rule.\n",
    filename: str = "SKILL.md",
) -> Path:
    """Write a projection fixture and return its path."""
    directory = root / name
    directory.mkdir(parents=True)
    path = directory / filename
    path.write_text(
        "---\n"
        + yaml.safe_dump(data or _profile(name), sort_keys=False)
        + "---"
        + body,
        encoding="utf-8",
    )
    return path


def test_metadata_projection_matches_golden_fixtures() -> None:
    """The metadata projection keeps the retained shape and diagnostics."""
    valid = metadata_projection.validate_skill_file(
        GOLDENS / "meta/valid-skill/SKILL.md"
    )
    assert valid == {"valid": True, "errors": []}

    invalid = metadata_projection.validate_skill_file(
        GOLDENS / "meta/invalid-meta/SKILL.md"
    )
    assert invalid == {
        "valid": False,
        "errors": ["selection.tags must contain at least one tag group"],
    }


def test_metadata_adapter_extracts_and_validates_frontmatter() -> None:
    """The retained adapter preserves the legacy frontmatter behavior."""
    assert metadata_core._extract_frontmatter("body") is None
    assert metadata_core._extract_frontmatter("---\nname: demo\n") is None
    assert (
        metadata_core._extract_frontmatter("---\nname: demo\n---\n")
        == "\nname: demo"
    )

    assert (
        metadata_core.validate_frontmatter(_profile(), registry=object()) == []
    )
    assert metadata_core.validate_frontmatter({"name": "bad name"}) == [
        "name must be a canonical skill name"
    ]


def test_metadata_projection_handles_missing_and_malformed_files(
    tmp_path: Path,
) -> None:
    """Return the historical diagnostics for absent and bad inputs."""
    missing = metadata_projection.validate_skill_file(tmp_path / "missing")
    assert missing == {
        "valid": False,
        "errors": [f"File not found: {tmp_path / 'missing'}"],
    }

    no_front = tmp_path / "no-front.md"
    no_front.write_text("body", encoding="utf-8")
    assert metadata_projection.validate_skill_file(no_front) == {
        "valid": False,
        "errors": [
            "File must start with '---' frontmatter delimiters "
            "followed by '---' on a later line"
        ],
    }

    malformed = tmp_path / "malformed.md"
    malformed.write_text("---\nname: [broken\n---\n", encoding="utf-8")
    malformed_result = metadata_projection.validate_skill_file(malformed)
    assert malformed_result["valid"] is False
    assert malformed_result["errors"][0].startswith(
        "Frontmatter YAML parse error:"
    )

    undecodable = tmp_path / "undecodable.md"
    undecodable.write_bytes(b"\xff")
    undecodable_result = metadata_projection.validate_skill_file(undecodable)
    assert undecodable_result["valid"] is False
    assert undecodable_result["errors"][0].startswith("Cannot read file:")


def test_metadata_projection_wraps_read_and_validator_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Fail closed on a read error or an unexpected validator ValueError."""
    valid = _write_skill(tmp_path)
    original_read_text = Path.read_text

    def fail_selected(
        path: Path,
        encoding: str | None = None,
        *,
        errors: str | None = None,
    ) -> str:
        if path == valid:
            raise OSError("read denied")
        return original_read_text(path, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_text", fail_selected)
    read_error = metadata_projection.validate_skill_file(valid)
    assert read_error == {
        "valid": False,
        "errors": ["Cannot read file: read denied"],
    }

    monkeypatch.setattr(Path, "read_text", original_read_text)
    monkeypatch.setattr(
        metadata_core,
        "validate_frontmatter",
        lambda _: (_ for _ in ()).throw(ValueError("invalid selection")),
    )
    validator_error = metadata_projection.validate_skill_file(valid)
    assert validator_error == {
        "valid": False,
        "errors": ["Selection metadata is invalid: invalid selection"],
    }


def test_shape_projection_matches_golden_fixtures() -> None:
    """The shape projection keeps the retained whole-file results."""
    assert project_skill_document(GOLDENS / "shape/valid-shape/SKILL.md") == {
        "valid": True,
        "errors": [],
    }
    assert project_skill_document(GOLDENS / "shape/invalid-body/SKILL.md") == {
        "valid": False,
        "errors": ["active classes must define numbered execution steps"],
    }
    assert project_skill_document(GOLDENS / "shape/name-mismatch/SKILL.md") == {
        "valid": False,
        "errors": [
            "name 'different-name' does not match directory 'name-mismatch'"
        ],
    }


def test_shape_projection_handles_missing_non_skill_and_structural_files(
    tmp_path: Path,
) -> None:
    """Keep the legacy file-level diagnostics around the canonical checks."""
    missing = project_skill_document(tmp_path / "missing")
    assert missing == {
        "valid": False,
        "errors": [f"File not found: {tmp_path / 'missing'}"],
    }

    wrong_name = _write_skill(tmp_path, filename="README.md")
    assert project_skill_document(wrong_name) == {
        "valid": False,
        "errors": ["path must end in SKILL.md"],
    }

    no_front = tmp_path / "missing-front" / "SKILL.md"
    no_front.parent.mkdir()
    no_front.write_text("body", encoding="utf-8")
    assert project_skill_document(no_front) == {
        "valid": False,
        "errors": ["frontmatter must start with '---'"],
    }

    unclosed = tmp_path / "unclosed" / "SKILL.md"
    unclosed.parent.mkdir()
    unclosed.write_text("---\nname: unclosed\n", encoding="utf-8")
    assert project_skill_document(unclosed) == {
        "valid": False,
        "errors": ["frontmatter closing delimiter is missing"],
    }


def test_shape_projection_reports_frontmatter_and_read_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Frontmatter diagnostics short-circuit and read failures fail closed."""
    invalid = _write_skill(
        tmp_path,
        data={
            "name": "invalid",
            "description": "Use when validating an invalid profile",
            "class": "operation",
            "selection": {"role": "owner", "tags": {}},
        },
    )
    assert project_skill_document(invalid)["valid"] is False

    valid = _write_skill(tmp_path, name="read-error")
    original_read_text = Path.read_text

    def fail_selected(
        path: Path,
        encoding: str | None = None,
        *,
        errors: str | None = None,
    ) -> str:
        if path == valid:
            raise OSError("read denied")
        return original_read_text(path, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_text", fail_selected)
    assert project_skill_document(valid) == {
        "valid": False,
        "errors": ["Unable to read file: read denied"],
    }


def test_shape_projection_uses_canonical_step_and_role_checks(
    tmp_path: Path,
) -> None:
    """Fenced samples pass while live steps and passive owners fail."""
    fenced = _write_skill(
        tmp_path,
        name="fenced",
        data=_profile("fenced", "documentation"),
        body="Reference notes.\n\n```text\n1. A fenced sample.\n```\n",
    )
    assert project_skill_document(fenced) == {"valid": True, "errors": []}

    live = _write_skill(
        tmp_path,
        name="live",
        data=_profile("live", "documentation"),
        body="1. This is not allowed.\n",
    )
    assert project_skill_document(live) == {
        "valid": False,
        "errors": [
            "planning and documentation classes must not define execution steps"
        ],
    }

    passive_owner = _write_skill(
        tmp_path,
        name="passive-owner",
        data={
            "name": "passive-owner",
            "description": "Use as planning reference for a fixture",
            "class": "planning",
            "selection": {"role": "owner", "tags": {"topics": ["plans"]}},
        },
        body="Reference notes.\n",
    )
    assert project_skill_document(passive_owner) == {
        "valid": False,
        "errors": [
            "planning and documentation classes must use "
            "selection.role reference"
        ],
    }
