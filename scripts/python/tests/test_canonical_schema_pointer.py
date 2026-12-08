"""Verify the canonical skill-selection schema is the only metadata schema.

The canonical schema is the package schema at
``scripts/python/src/lib/skill_metadata/skill-selection.schema.json``. The
former skill-architect mirror and the JavaScript validator that read it are
retired: the canonical package schema is the sole selection schema in the
active repository, and this test holds that retirement state.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import lib.skill_metadata as skill_metadata
from lib.skill_metadata import load_skill_metadata_schema

pytestmark = pytest.mark.unit

PROJECT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT.parents[1]
CANONICAL_SCHEMA = (
    PROJECT / "src/lib/skill_metadata/skill-selection.schema.json"
)
RETIRED_MIRROR = (
    REPO_ROOT
    / "skills/skill-architect/references/skill-selection-profile.schema.json"
)
RETIRED_JAVASCRIPT_VALIDATOR = REPO_ROOT / "scripts/validate-skills.js"

# Active source roots. ``.plans`` and other historical archives are immutable
# and excluded from the search because they preserve past copies, not live
# schemas.
ACTIVE_SCHEMA_ROOTS = ("skills", "scripts")


def test_canonical_schema_is_the_package_schema() -> None:
    """The loader and its package path name one canonical schema."""
    assert (
        Path(skill_metadata.__file__).with_name("skill-selection.schema.json")
        == CANONICAL_SCHEMA
    )
    assert CANONICAL_SCHEMA.is_file()

    schema = load_skill_metadata_schema()
    assert schema == json.loads(CANONICAL_SCHEMA.read_text(encoding="utf-8"))
    assert schema["$id"] == (
        "https://opencode.ai/schemas/skill-selection-profile.json"
    )


def test_canonical_package_schema_is_the_only_active_schema() -> None:
    """No second selection schema survives under the active source roots."""
    found = sorted(
        path.resolve()
        for root in ACTIVE_SCHEMA_ROOTS
        for path in (REPO_ROOT / root).rglob("*skill-selection*.schema.json")
    )

    assert found == [CANONICAL_SCHEMA.resolve()]


def test_javascript_validator_and_mirror_are_retired() -> None:
    """The independence-ready JavaScript path and its mirror are absent."""
    assert not RETIRED_JAVASCRIPT_VALIDATOR.exists()
    assert not RETIRED_MIRROR.exists()
