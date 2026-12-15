"""Contract checks for the planning-pipeline-architecture planning skill."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
SKILL_ROOT = ROOT / "skills" / "planning-pipeline-architecture"
SKILL = SKILL_ROOT / "SKILL.md"
REFERENCE_ROOT = SKILL_ROOT / "reference"
FIXTURE = (
    ROOT
    / "scripts"
    / "python"
    / "test-data"
    / "planning-audit-lifecycle-selection-cases.json"
)


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _fixture() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_selection_fixture_uses_exact_current_owners_and_paths() -> None:
    """Verify the selection fixture names current owners and skill paths."""
    data = _fixture()
    inventory = {item["name"]: item for item in data["inventory"]}
    assert data["schema_version"] == 1
    assert set(inventory) == {
        "planning-pipeline-architecture",
        "proposal",
        "plan-writer",
        "plan-audit",
    }

    for item in data["inventory"]:
        path = ROOT / item["path"]
        assert path == ROOT / "skills" / item["name"] / "SKILL.md"
        assert path.is_file()
        frontmatter = yaml.safe_load(
            path.read_text(encoding="utf-8").split("---", 2)[1]
        )
        assert frontmatter["name"] == item["name"]
        assert frontmatter["class"] == item["class"]

    for case in data["cases"]:
        names = case["expected"]["names"]
        paths = case["expected"]["paths"]
        assert len(names) == len(paths)
        for name, path in zip(names, paths, strict=True):
            assert name in inventory, case["id"]
            assert inventory[name]["path"] == path, case["id"]


def test_pipeline_reference_layout_and_stage_coverage() -> None:
    """Verify the pipeline reference uses focused, high-signal files."""
    expected = {
        "stage-boundaries.md",
        "evidence-and-traceability.md",
        "audit-and-correction-lifecycle.md",
    }
    actual = {p.name for p in REFERENCE_ROOT.glob("*.md")}
    assert actual == expected

    skill_text = SKILL.read_text(encoding="utf-8")
    for stage in (
        "generic-research",
        "generic-analysis",
        "generic-audit",
        "proposal",
        "plan-writer",
        "plan-audit",
        "orchestrator",
    ):
        assert stage in skill_text
    for directory in (
        ".research/",
        ".analysis/",
        ".proposals/",
        ".plans/",
        ".audit/",
        ".tasks/",
    ):
        assert directory in skill_text


def test_audit_and_correction_lifecycle_keeps_audit_optional() -> None:
    """Verify audit stays optional, read-only, and external under .audit/."""
    lifecycle = _text(
        "skills/planning-pipeline-architecture/reference/"
        "audit-and-correction-lifecycle.md"
    )
    lowered = lifecycle.lower()

    assert "strictly optional and read-only" in lowered
    assert "never require an audit" in lowered
    assert ".audit/" in lifecycle
    assert "plan-writer" in lifecycle
    assert "plan-audit" in lifecycle
    assert "tasks.json" in lifecycle
    assert "tasks.md" in lifecycle
    assert "decision-owner" not in lowered


def test_evidence_and_traceability_covers_all_labels_and_readiness() -> None:
    """Verify traceability rules preserve labels without decision-owner."""
    text = _text(
        "skills/planning-pipeline-architecture/reference/"
        "evidence-and-traceability.md"
    )
    for label in (
        "Source-derived:",
        "Proposal-derived:",
        "Assumption:",
        "Evidence Gap:",
        "Open Question:",
    ):
        assert label in text
    assert "decision-ready" in text
    assert "decision-owner" not in text


def test_planning_reference_stays_passive_and_links_resolve() -> None:
    """Verify no operational CLI commands appear and all local links exist."""
    files = [SKILL, *sorted(REFERENCE_ROOT.glob("*.md"))]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in files)
    lowered = combined.lower()
    for forbidden in (
        "collect-skills",
        "init-task-packet",
        "validate-task-structure",
        "render-task-markdown",
        "uv run",
        "```",
    ):
        assert forbidden not in lowered

    for path in files:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            assert (path.parent / target).is_file(), (path, target)
