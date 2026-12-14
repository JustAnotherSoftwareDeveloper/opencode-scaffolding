"""Release gates for the passive proposal-derived audit lifecycle reference."""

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


def _normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", " ".join(value.lower().split()))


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


def test_proposal_derived_lifecycle_keeps_audit_optional() -> None:
    """Verify the lifecycle keeps audit optional and explicit only."""
    text = _text(
        "skills/planning-pipeline-architecture/reference/"
        "proposal-derived-audit-lifecycle.md"
    )
    states = [
        "**Proposal recorded** —",
        "**Proposal authorization confirmed** —",
        "**Plan authored** —",
        "**Audit requested** —",
        "**Audit passed** —",
        "**Audit findings** —",
        "**Bounded plan-owned correction** —",
        "**Revised plan** —",
        "**Optional follow-up review** —",
    ]
    positions = [text.index(state) for state in states]
    assert positions == sorted(positions)
    collapsed = " ".join(text.split())
    lowered = collapsed.lower()

    assert "proposal" in text
    assert "plan-writer" in text
    assert "plan-audit" in text
    assert "review-ready" in text
    assert "decision-ready" in text
    assert "recorded accepted lifecycle state" in collapsed
    assert (
        "`decision-ready` plus explicit planning authorization"
        " from the recorded `decision-owner`."
    ) in collapsed
    assert (
        "Publication, validation, `review-ready`, baseline stability, recency,"
        " and invocation do not cause this transition."
    ) in collapsed
    assert "A stable baseline does not authorize planning." in collapsed
    assert "An explicit audit request is the only audit trigger." in collapsed
    assert (
        "Publication does not, on its own, enter an audit state or create an"
        " audit obligation; the published plan may remain the terminal"
        " artifact of this path."
    ) in collapsed
    assert (
        "The state has two permitted report outcomes: **Audit passed** or"
        " **Audit findings**."
    ) in collapsed
    assert (
        "A pass creates no correction, approval, or follow-up obligation;"
        " any later review requires a new explicit request."
    ) in collapsed
    assert "mandatory" not in lowered
    assert "audit pending" not in lowered
    assert "no automatic audit obligation" in lowered


def test_authorization_gate_remains_in_owners_and_reference_points_to_them() -> (
    None
):
    """Verify the gate survives in planner/plan-writer and the reference points there."""
    planner = " ".join(_text("agents/planner.md").split())
    plan_writer = " ".join(_text("skills/plan-writer/SKILL.md").split())
    reference = " ".join(
        _text(
            "skills/planning-pipeline-architecture/reference/proposal-to-plan.md"
        ).split()
    )

    for owner in (planner, plan_writer):
        assert "accepted lifecycle state" in owner
        assert "`decision-ready`" in owner
        assert "recorded decision authority" in owner
    assert "Initial Creation Input Contract" in reference
    assert "plan-writer" in reference
    assert "recorded accepted lifecycle state" not in reference
    assert "`decision-ready`" not in reference
    assert "recorded decision authority" not in reference


def test_audit_reports_are_external_read_only_and_root_routed() -> None:
    """Verify reports stay outside audited plans and under .audit/."""
    text = _text(
        "skills/planning-pipeline-architecture/reference/"
        "proposal-derived-audit-lifecycle.md"
    )
    collapsed = " ".join(text.split())

    assert (
        "`plan-audit` remains an independent, read-only report owner."
        in collapsed
    )
    assert (
        "Every audit report is external to the audited inputs and located under"
        " the repository-root `.audit/`."
    ) in collapsed
    assert "external UTF-8 Markdown audit report" in collapsed
    assert "external report under repository-root `.audit/`" in collapsed
    assert (
        "new external report against the revised immutable snapshot,"
        " stored under repository-root `.audit/`."
    ) in collapsed
    assert "the report does not change the audited plan." in collapsed
    assert (
        "`plan-audit` remains read-only and does not apply or self-certify the"
        " correction."
    ) in collapsed
    assert "A finding does not authorize a repair" in collapsed
    assert (
        "An audit report is bound to the immutable snapshot and its manifest;"
        " manifest agreement establishes integrity, not correctness, approval,"
        " or execution authority."
    ) in collapsed


def test_correction_is_ordinary_in_place_without_audit_or_baseline() -> None:
    """Verify correction is ordinary and does not require audit or baseline."""
    text = _text(
        "skills/planning-pipeline-architecture/reference/"
        "proposal-derived-audit-lifecycle.md"
    )
    collapsed = " ".join(text.split())

    assert (
        "`plan-writer` owns correction of the existing plan workspace's"
        " `tasks.json` and `tasks.md`"
    ) in collapsed
    assert (
        "A finding-driven correction is bounded by the exact finding IDs,"
        " proposal decision, source evidence, and stated impact."
    ) in collapsed
    assert (
        "Correction does not require an audit report, a proposal baseline,"
        " or a re-audit."
    ) in collapsed
    assert (
        "The same path covers ordinary in-place correction when no audit"
        " exists: it remains limited to the plan-owned files and preserved"
        " source context."
    ) in collapsed
    assert "The audit report remains immutable." in collapsed
    assert (
        "does not expand the proposal scope or replace its decision."
        in collapsed
    )
    assert (
        "`plan-writer` owns the revised snapshot in that same existing"
        " plan workspace"
    ) in collapsed
    assert (
        "Publication of the revised snapshot does not enter an audit state"
        " and does not create a re-audit obligation."
    ) in collapsed
    assert (
        "an optional independent follow-up review occurs only on a new"
        " explicit request naming the revised immutable snapshot."
    ) in collapsed
    assert (
        "without a new request, the revised plan remains unchanged and no"
        " report is created."
    ) in collapsed


def test_proposal_derived_workflows_keep_optional_audits_and_in_place_fixes() -> (
    None
):
    """Verify workflow summaries retain optional audits and in-place fixes."""
    references = (
        "skills/planning-pipeline-architecture/reference/proposal-to-plan.md",
        "skills/planning-pipeline-architecture/reference/"
        "analysis-to-proposal-to-plan.md",
    )
    for relative in references:
        collapsed = " ".join(_text(relative).split())
        lowered = collapsed.lower()
        assert ".audit/" in collapsed
        assert "same existing plan workspace" in collapsed
        assert "explicit audit request" in collapsed
        assert "no audit report is created" in collapsed
        assert (
            "does not require an audit report or a proposal baseline"
            in collapsed
        )
        assert "creates no re-audit obligation" in collapsed
        assert "follow-up review is optional" in collapsed
        assert "read-only" in lowered
        assert "mandatory" not in lowered


def test_blocked_handoffs_preserve_exact_needed_input_and_impact() -> None:
    """Verify blocked handoffs specify exact inputs and resulting impacts."""
    data = _fixture()
    text = _text(
        "skills/planning-pipeline-architecture/reference/"
        "proposal-derived-audit-lifecycle.md"
    )
    lowered = _normalized(text)
    assert "exact needed input" in lowered
    assert "impact" in lowered
    for handoff in data["blocked_handoffs"]:
        assert handoff["owner"] in text
        assert _normalized(handoff["needed_input"]) in lowered
        assert _normalized(handoff["impact"]) in lowered


def test_direct_plan_only_keeps_publication_without_an_automatic_audit() -> (
    None
):
    """Verify plan-only publication does not trigger an automatic audit."""
    text = _text("skills/planning-pipeline-architecture/reference/plan-only.md")
    lowered = " ".join(text.lower().split())
    assert "plan-writer" in text
    assert "publishing a direct plan-only artifact" in lowered
    assert "does not, on its own, enter the `audit pending` state" in lowered
    assert "explicit audit request" in lowered
    assert "mandatory" not in lowered


def test_planning_reference_is_passive_and_non_transitive() -> None:
    """Verify planning references stay passive and non-transitive."""
    files = [SKILL, *sorted(REFERENCE_ROOT.glob("*.md"))]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in files)
    forbidden_operational_markers = (
        "collect-skills",
        "init-task-packet",
        "validate-task-structure",
        "render-task-markdown",
        "uv run",
        "```",
    )
    lowered = combined.lower()
    assert all(
        marker not in lowered for marker in forbidden_operational_markers
    )
    assert not re.search(
        r"(?im)^\s*(load|run|write|create|delegate)\s+the\s", combined
    )
    assert "passive" in lowered
    assert "non-transitive" in lowered
    assert "no execution" in lowered
    assert "no fallback assignment" in lowered


def test_planning_reference_links_resolve() -> None:
    """Verify all local links in planning lifecycle references resolve."""
    files = [SKILL, *sorted(REFERENCE_ROOT.glob("*.md"))]
    for path in files:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            assert (path.parent / target).is_file(), (path, target)
