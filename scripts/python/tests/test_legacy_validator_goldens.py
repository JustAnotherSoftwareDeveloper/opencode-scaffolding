"""Golden baseline for the retained legacy skill validators.

This suite pins the observable behavior of the retained metadata and shape
projections and the collector's retained extraction path. The collector's
duplicate validation helper is retired, and its captured golden data remains as
historical evidence. The Python aggregate engine and its
``skill-validator`` entrypoint are retired, and the JavaScript validator and
its skill-architect schema mirror are retired too; their captured golden
fixtures remain on disk as preserved historical evidence and are asserted
present, not executed. This suite is test-only: nothing here changes
production code, entrypoints, or policy.

Baseline metadata sources recorded here:

- ``scripts/python/src/lib/skill_metadata/__init__.py``
- ``scripts/python/src/lib/skill_metadata/skill-selection.schema.json``

The retained metadata CLI (``cli/validate_skill_meta.py``), the retained shape
projection (``cli/validate_skill_md.py`` plus
``lib/skill_validator/canonical/projection.py``), and the collector's
``extract_frontmatter`` discovery path remain live. The collector's duplicated
``validate_skill_frontmatter`` helper is retired; its captured golden data stays
on disk as historical evidence. The retained contracts are listed in
``tests/goldens/legacy-validator/README.md``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

import lib.skill_metadata as skill_metadata
from cli import validate_skill_md, validate_skill_meta
from lib.collect_skills.parser import extract_frontmatter
from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

pytestmark = pytest.mark.integration

PROJECT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT.parents[1]
GOLDENS = PROJECT / "tests/goldens/legacy-validator"
GOLDEN_BASE = "tests/goldens/legacy-validator"

METADATA_PACKAGE = Path("scripts/python/src/lib/skill_metadata/__init__.py")
METADATA_SCHEMA = Path(
    "scripts/python/src/lib/skill_metadata/skill-selection.schema.json"
)

META_VALID = f"{GOLDEN_BASE}/meta/valid-skill/SKILL.md"
META_VALID_SECOND = f"{GOLDEN_BASE}/meta/valid-second/SKILL.md"
META_INVALID = f"{GOLDEN_BASE}/meta/invalid-meta/SKILL.md"

SHAPE_VALID = f"{GOLDEN_BASE}/shape/valid-shape/SKILL.md"
SHAPE_INVALID = f"{GOLDEN_BASE}/shape/invalid-body/SKILL.md"
SHAPE_MISMATCH = f"{GOLDEN_BASE}/shape/name-mismatch/SKILL.md"


@pytest.fixture(autouse=True)
def _project_working_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve the CLI's relative fixture paths from the project root."""
    monkeypatch.chdir(PROJECT)


def _golden(suite: str, name: str) -> str:
    """Read one golden file as UTF-8 text."""
    return (GOLDENS / suite / name).read_text(encoding="utf-8")


def _assert_cli_golden(suite: str, case: str, result: Result) -> None:
    """Compare a Click result's output and exit code to its goldens.

    The exit code golden is a one-line integer; the output golden is the
    exact captured stream, including its trailing newline.
    """
    expected_exit = int(_golden(suite, f"{case}.exit").strip())
    assert result.exit_code == expected_exit
    assert result.output == _golden(suite, f"{case}.out")


METADATA_CASES = [
    ("single-valid-json", ["--format", "json", META_VALID]),
    ("single-valid-text", ["--format", "text", META_VALID]),
    ("single-invalid-json", ["--format", "json", META_INVALID]),
    ("single-invalid-text", ["--format", "text", META_INVALID]),
    (
        "multi-valid-json",
        ["--format", "json", META_VALID, META_VALID_SECOND],
    ),
    (
        "multi-valid-text",
        ["--format", "text", META_VALID, META_VALID_SECOND],
    ),
    (
        "multi-invalid-json",
        ["--format", "json", META_VALID, META_INVALID],
    ),
    (
        "multi-invalid-text",
        ["--format", "text", META_VALID, META_INVALID],
    ),
    ("no-args", []),
]


@pytest.mark.parametrize(("case", "args"), METADATA_CASES)
def test_metadata_cli_matches_frozen_goldens(
    case: str, args: list[str]
) -> None:
    """Capture text and JSON output and 0/1/2 exits for one or many files."""
    result = CliRunner().invoke(validate_skill_meta.main, args)
    _assert_cli_golden("meta", case, result)


SHAPE_CASES = [
    ("single-valid-json", [SHAPE_VALID]),
    ("single-invalid-json", [SHAPE_INVALID]),
    ("multi-json", [SHAPE_VALID, SHAPE_INVALID, SHAPE_MISMATCH]),
    ("no-args", []),
]


@pytest.mark.parametrize(("case", "args"), SHAPE_CASES)
def test_shape_cli_matches_frozen_goldens(case: str, args: list[str]) -> None:
    """Capture the whole-file shape validator JSON and exit behavior."""
    result = CliRunner().invoke(validate_skill_md.main, args)
    _assert_cli_golden("shape", case, result)


AGGREGATE_GOLDEN_FILES = (
    "valid-json.out",
    "valid-json.exit",
    "invalid-json.out",
    "invalid-json.exit",
)


def test_aggregate_golden_evidence_is_preserved() -> None:
    """The retired aggregate fixtures stay on disk as captured evidence."""
    for name in AGGREGATE_GOLDEN_FILES:
        assert (GOLDENS / "aggregate" / name).is_file()
    assert (GOLDENS / "aggregate/valid-skill/SKILL.md").is_file()
    assert (GOLDENS / "aggregate/invalid-skill/SKILL.md").is_file()


JAVASCRIPT_GOLDEN_FILES = (
    "valid-json.out",
    "valid-json.exit",
    "invalid-json.out",
    "invalid-json.exit",
    "multi-json.out",
    "multi-json.exit",
    "no-args.out",
    "no-args.exit",
)


def test_javascript_golden_evidence_is_preserved() -> None:
    """The retired JavaScript validator's captured evidence stays on disk.

    The validator itself is retired, so this case asserts the preserved golden
    files and the absent script instead of invoking the removed path.
    """
    for name in JAVASCRIPT_GOLDEN_FILES:
        assert (GOLDENS / "javascript" / name).is_file()
    assert not (REPO_ROOT / "scripts/validate-skills.js").exists()


COLLECTOR_CASES = ("valid-skill", "prefix-mismatch", "invalid-metadata")


@pytest.mark.parametrize("case", COLLECTOR_CASES)
def test_collector_golden_evidence_is_preserved(case: str) -> None:
    """The retired collector helper's captured evidence stays on disk."""
    assert (GOLDENS / "collector" / case / "SKILL.md").is_file()
    assert (GOLDENS / "collector" / f"{case}.json").is_file()


def test_collector_golden_contents_keep_their_baseline() -> None:
    """The captured helper output remains readable as historical evidence."""
    assert json.loads(_golden("collector", "valid-skill.json")) == []
    assert json.loads(_golden("collector", "prefix-mismatch.json")) == [
        "tests/goldens/legacy-validator/collector/prefix-mismatch/SKILL.md: "
        "'description' for class 'planning' must start with "
        "'Use as planning reference'"
    ]
    assert json.loads(_golden("collector", "invalid-metadata.json")) == [
        "tests/goldens/legacy-validator/collector/invalid-metadata/SKILL.md: "
        "selection metadata is invalid: unknown metadata fields: unexpected"
    ]


def test_collector_replacement_uses_canonical_metadata() -> None:
    """The canonical normalizer replaces the retired helper's checks."""
    valid = Path(f"{GOLDEN_BASE}/collector/valid-skill/SKILL.md")
    valid_frontmatter = extract_frontmatter(valid)
    assert valid_frontmatter is not None
    assert normalize_skill_metadata(valid_frontmatter).name == "valid-skill"

    invalid = Path(f"{GOLDEN_BASE}/collector/invalid-metadata/SKILL.md")
    invalid_frontmatter = extract_frontmatter(invalid)
    assert invalid_frontmatter is not None
    with pytest.raises(
        SkillMetadataError, match="unknown metadata fields: unexpected"
    ):
        normalize_skill_metadata(invalid_frontmatter)

    prefix = Path(f"{GOLDEN_BASE}/collector/prefix-mismatch/SKILL.md")
    prefix_frontmatter = extract_frontmatter(prefix)
    assert prefix_frontmatter is not None
    # The retired helper enforced a description prefix; the canonical contract
    # intentionally does not, so the fixture now normalizes without error.
    assert (
        normalize_skill_metadata(prefix_frontmatter).skill_class == "planning"
    )


def test_metadata_package_and_schema_paths_are_the_baseline() -> None:
    """Record the actual metadata package and schema used by the baseline."""
    package = REPO_ROOT / METADATA_PACKAGE
    schema = REPO_ROOT / METADATA_SCHEMA
    assert package.is_file()
    assert schema.is_file()
    assert Path(skill_metadata.__file__).resolve() == package.resolve()
    assert (
        Path(skill_metadata.__file__)
        .with_name("skill-selection.schema.json")
        .is_file()
    )
