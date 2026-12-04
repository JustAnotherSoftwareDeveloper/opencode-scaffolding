"""Regression coverage for standalone and proposal-linked plan corrections.

Both modes edit the authoritative ``tasks.json`` and regenerate ``tasks.md``
without an audit report, a proposal baseline, or a ``.audit`` directory.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from cli.render_task_markdown import main as render_main
from cli.validate_task_structure import main as validate_main

pytestmark = pytest.mark.integration

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "skills"
    / "breakdown-tasks"
    / "schema"
    / "task-packet.schema.json"
)

PROPOSAL_TEXT = """\
# Proposal: Keep plan corrections source-preserving

Status: accepted
Decision-owner: architecture-owner
Planning authorization: explicit; the decision owner authorized planning.

## Recommendation

Correct the plan workspace in place without an audit prerequisite.
"""

SOURCE_TEXT = """\
# Source

The adopted direction preserves copied sources and the authoritative JSON.
"""


def _packet(*, proposal_linked: bool) -> dict[str, Any]:
    """Build one schema-valid packet with a producer and a consumer task."""
    producer_context = (
        "Source-derived: analysis/source.md records the adopted direction."
    )
    consumer_context = (
        "Source-derived: analysis/source.md supplies the source evidence."
    )
    if proposal_linked:
        authority = (
            " Proposal-derived: PROPOSAL.md records status accepted,"
            " decision-owner architecture-owner, and explicit planning"
            " authorization."
        )
        producer_context += authority
        consumer_context += authority

    producer_read = ["analysis/source.md"]
    consumer_read = ["analysis/source.md", "tasks.json"]
    if proposal_linked:
        producer_read.append("PROPOSAL.md")
        consumer_read.append("PROPOSAL.md")

    return {
        "summary": "Correct a plan workspace and regenerate its projection.",
        "slug": "plan-correction-modes",
        "boundaryReview": {
            "requestResultInventory": {
                "collected-facts": {
                    "result": "A note of the collected source facts.",
                    "kind": "immediate",
                    "disposition": "represented-by-task",
                },
                "plan-projection": {
                    "result": "A regenerated tasks.md projection.",
                    "kind": "immediate",
                    "disposition": "represented-by-task",
                },
            },
            "taskReviews": {
                "collect-source-facts": {
                    "immediateResult": "A note of the collected source facts.",
                    "predecessorOutputs": [],
                    "preAssignmentDisposition": "single-result",
                    "acceptanceDisposition": "accepted",
                },
                "render-plan-projection": {
                    "immediateResult": "A regenerated tasks.md projection.",
                    "predecessorOutputs": [
                        "A note of the collected source facts."
                    ],
                    "preAssignmentDisposition": "single-result",
                    "acceptanceDisposition": "accepted",
                },
            },
            "warningDispositions": {},
        },
        "tasks": [
            {
                "taskId": "collect-source-facts",
                "purpose": "Collect the source facts.",
                "context": producer_context,
                "filesToRead": producer_read,
                "filesToWrite": ["notes/collected-facts.md"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {
                        "step": 1,
                        "action": (
                            "Read the copied source and record its facts."
                        ),
                    }
                ],
                "verification": [
                    "The facts note records the adopted direction."
                ],
                "expectedOutput": "A facts note in the plan workspace.",
                "verificationCoverage": {
                    "observable": ["The facts note exists."],
                    "coverage": "complete",
                },
                "dependencies": [],
                "antiPatternSignals": ["none"],
                "purposeOutputAlignment": {
                    "status": "aligned",
                    "evidence": "The purpose names the one facts note.",
                },
            },
            {
                "taskId": "render-plan-projection",
                "purpose": "Render the corrected plan projection.",
                "context": consumer_context,
                "filesToRead": consumer_read,
                "filesToWrite": ["tasks.md"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {
                        "step": 1,
                        "action": "Render the projection from the task JSON.",
                    }
                ],
                "verification": [
                    "The projection exposes task IDs and dependencies."
                ],
                "expectedOutput": "A regenerated tasks.md projection.",
                "verificationCoverage": {
                    "observable": ["tasks.md reflects the corrected purpose."],
                    "coverage": "complete",
                },
                "dependencies": [
                    {
                        "taskId": "collect-source-facts",
                        "reason": "Uses the collected source facts.",
                    }
                ],
                "antiPatternSignals": ["none"],
                "purposeOutputAlignment": {
                    "status": "aligned",
                    "evidence": (
                        "The purpose names the one Markdown projection."
                    ),
                },
            },
        ],
    }


def _write_json(path: Path, data: dict[str, Any]) -> None:
    """Write *data* as deterministic UTF-8 JSON."""
    path.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )


def _validate(runner: CliRunner) -> dict[str, Any]:
    """Validate the workspace tasks.json without auto-fix."""
    result = runner.invoke(
        validate_main,
        [
            "--state-file",
            "tasks.json",
            "--schema",
            str(SCHEMA_PATH),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Traceback" not in result.output
    payload = json.loads(result.output)
    assert payload["valid"] is True
    return payload


def _render(runner: CliRunner, *, overwrite: bool) -> None:
    """Render the workspace tasks.md from its authoritative tasks.json."""
    arguments = ["--input", "tasks.json", "--output", "tasks.md"]
    if overwrite:
        arguments.append("--overwrite")
    result = runner.invoke(render_main, arguments)
    assert result.exit_code == 0, result.output
    assert "Traceback" not in result.output


def _assert_ids_and_dependencies(
    content: str, packet: dict[str, Any]
) -> None:
    """Assert every task ID heading and dependency edge survives rendering."""
    for index, task in enumerate(packet["tasks"], start=1):
        assert f"## Task {index} — {task['taskId']}" in content
        for dependency in task["dependencies"]:
            if "reason" in dependency:
                assert (
                    f"- `{dependency['taskId']}` - {dependency['reason']}"
                    in content
                )
            else:
                assert f"- `{dependency['taskId']}`" in content


def _assert_no_audit_inputs(plan_dir: Path) -> None:
    """Assert the workspace holds no audit report, baseline, or .audit dir."""
    assert not (plan_dir / ".audit").exists()
    for path in plan_dir.rglob("*"):
        lowered = path.name.lower()
        assert "audit" not in lowered
        assert "baseline" not in lowered


def test_standalone_correction_rerenders_without_audit_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify a standalone JSON edit regenerates Markdown without audit."""
    plan_dir = tmp_path / ".plans" / "1796340847528-standalone-correction"
    plan_dir.mkdir(parents=True)
    monkeypatch.chdir(plan_dir)
    packet = _packet(proposal_linked=False)
    _write_json(plan_dir / "tasks.json", packet)

    runner = CliRunner()
    _validate(runner)
    _render(runner, overwrite=False)

    assert not (plan_dir / "PROPOSAL.md").exists()
    _assert_no_audit_inputs(plan_dir)

    initial = (plan_dir / "tasks.md").read_text(encoding="utf-8")
    assert "Purpose: Collect the source facts." in initial
    _assert_ids_and_dependencies(initial, packet)

    packet["tasks"][0]["purpose"] = "Collect the corrected source facts."
    _write_json(plan_dir / "tasks.json", packet)
    _validate(runner)
    _render(runner, overwrite=True)

    corrected = (plan_dir / "tasks.md").read_text(encoding="utf-8")
    assert "Purpose: Collect the corrected source facts." in corrected
    assert "Purpose: Collect the source facts." not in corrected
    _assert_ids_and_dependencies(corrected, packet)

    saved = json.loads((plan_dir / "tasks.json").read_text(encoding="utf-8"))
    assert saved["slug"] == "plan-correction-modes"
    assert saved["tasks"][0]["purpose"] == "Collect the corrected source facts."
    assert not (plan_dir / "PROPOSAL.md").exists()
    _assert_no_audit_inputs(plan_dir)


def test_proposal_linked_correction_preserves_sources_and_authority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify a proposal-linked correction preserves sources and authority."""
    plan_dir = tmp_path / ".plans" / "1796340847528-proposal-linked-correction"
    (plan_dir / "analysis").mkdir(parents=True)
    monkeypatch.chdir(plan_dir)
    packet = _packet(proposal_linked=True)
    before = deepcopy(packet)
    _write_json(plan_dir / "tasks.json", packet)

    proposal = plan_dir / "PROPOSAL.md"
    source = plan_dir / "analysis" / "source.md"
    proposal.write_text(PROPOSAL_TEXT, encoding="utf-8")
    source.write_text(SOURCE_TEXT, encoding="utf-8")
    proposal_bytes = proposal.read_bytes()
    source_bytes = source.read_bytes()

    runner = CliRunner()
    _validate(runner)
    _render(runner, overwrite=False)
    _assert_no_audit_inputs(plan_dir)

    initial = (plan_dir / "tasks.md").read_text(encoding="utf-8")
    assert "Proposal-derived:" in initial
    assert "Source-derived:" in initial
    assert "decision-owner architecture-owner" in initial
    _assert_ids_and_dependencies(initial, packet)

    packet["tasks"][0]["purpose"] = "Collect the reviewed source facts."
    _write_json(plan_dir / "tasks.json", packet)
    _validate(runner)
    _render(runner, overwrite=True)

    corrected = (plan_dir / "tasks.md").read_text(encoding="utf-8")
    assert "Purpose: Collect the reviewed source facts." in corrected
    assert "Purpose: Collect the source facts." not in corrected
    assert "Proposal-derived:" in corrected
    assert "Source-derived:" in corrected
    assert "status accepted" in corrected
    assert "decision-owner architecture-owner" in corrected
    _assert_ids_and_dependencies(corrected, packet)

    assert proposal.read_bytes() == proposal_bytes
    assert source.read_bytes() == source_bytes
    assert "Status: accepted" in proposal_bytes.decode("utf-8")
    assert "Decision-owner: architecture-owner" in proposal_bytes.decode(
        "utf-8"
    )
    assert "Planning authorization: explicit" in proposal_bytes.decode(
        "utf-8"
    )

    saved = json.loads((plan_dir / "tasks.json").read_text(encoding="utf-8"))
    assert saved["slug"] == "plan-correction-modes"
    assert saved["tasks"][1] == before["tasks"][1]
    assert (
        saved["tasks"][1]["dependencies"]
        == before["tasks"][1]["dependencies"]
    )
    assert saved["boundaryReview"] == before["boundaryReview"]
    _assert_no_audit_inputs(plan_dir)
