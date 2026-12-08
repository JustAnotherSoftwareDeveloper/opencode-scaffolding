"""Golden nonregression for the switched projections and live engines.

This suite is test-only. It compares the switched metadata and shape commands
with the captured goldens and confirms the retired engines' captured goldens
remain as preserved evidence. The Python aggregate engine and the JavaScript
validator are retired, so their goldens are asserted present and are not
invoked here. Nothing here changes policy or edits production source.

Proof limit: the shape projection owns its canonical diagnostics. Only the
retained golden cases are asserted byte-for-byte. New diagnostics are not
claimed to be identical to the retired engine's wording; the dedicated
non-parity test records that limit instead of hiding it.

The frozen-entrypoint no-diff check is a task-level repository check, not a
pytest assertion: a source archive with Git installed but no ``.git`` must
still run the behavioral goldens rather than fail on repository metadata.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from cli import validate_skill_md, validate_skill_meta
from lib.skill_metadata import projection as metadata_projection
from lib.skill_validator.canonical.projection import project_skill_document
from lib.validate_skill_meta import core as metadata_core

pytestmark = pytest.mark.integration

PROJECT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT.parents[1]
GOLDENS = PROJECT / "tests/goldens/legacy-validator"
GOLDEN_BASE = "tests/goldens/legacy-validator"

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
    """Resolve the commands' relative golden paths from the project root."""
    monkeypatch.chdir(PROJECT)


def _golden(suite: str, name: str) -> str:
    """Read one golden file as UTF-8 text."""
    return (GOLDENS / suite / name).read_text(encoding="utf-8")


def _assert_cli_golden(suite: str, case: str, result: Result) -> None:
    """Compare a Click result's output and exit code to its goldens."""
    assert result.exit_code == int(_golden(suite, f"{case}.exit").strip())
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
def test_switched_metadata_matches_every_golden(
    case: str, args: list[str]
) -> None:
    """Preserve single/multi JSON and text output plus 0/1/2 exits."""
    result = CliRunner().invoke(validate_skill_meta.main, args)
    _assert_cli_golden("meta", case, result)


def test_metadata_command_uses_the_switched_projection() -> None:
    """Route the retained command through the projection, not a copy."""
    assert (
        validate_skill_meta.validate_skill_file
        is metadata_projection.validate_skill_file
    )
    assert (
        metadata_projection.validate_skill_file
        is metadata_core.validate_skill_file
    )


SHAPE_CASES = [
    ("single-valid-json", [SHAPE_VALID]),
    ("single-invalid-json", [SHAPE_INVALID]),
    ("multi-json", [SHAPE_VALID, SHAPE_INVALID, SHAPE_MISMATCH]),
    ("no-args", []),
]


@pytest.mark.parametrize(("case", "args"), SHAPE_CASES)
def test_switched_shape_matches_every_golden(
    case: str, args: list[str]
) -> None:
    """Preserve single/multi JSON output and 0/1/2 exits."""
    result = CliRunner().invoke(validate_skill_md.main, args)
    _assert_cli_golden("shape", case, result)


def test_shape_command_uses_the_switched_projection() -> None:
    """Route the retained shape command through the canonical projection."""
    assert validate_skill_md.project_skill_document is project_skill_document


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


def test_retired_javascript_goldens_are_preserved() -> None:
    """The retired JavaScript validator's golden evidence remains on disk.

    The validator is gone, so this suite preserves its captured evidence and
    asserts the removed path rather than running the retired script.
    """
    for name in JAVASCRIPT_GOLDEN_FILES:
        assert (GOLDENS / "javascript" / name).is_file()
    assert not (REPO_ROOT / "scripts/validate-skills.js").exists()


def test_new_diagnostics_do_not_claim_exact_parity() -> None:
    """Record the proof limit: canonical wording may differ from legacy.

    The retained golden cases above must match byte-for-byte. This fixture is
    deliberately outside them: a schema-owned diagnostic is allowed to replace
    the legacy wording, so the suite records the canonical result rather than
    claiming an equivalence it does not prove.
    """
    fixture = GOLDENS / "meta/invalid-meta/SKILL.md"
    projected = project_skill_document(fixture)
    assert projected["valid"] is False
    assert projected["errors"]
    # The retired engine's exact wording is not asserted. Only the retained
    # golden cases above remain byte-for-byte compatibility promises.
