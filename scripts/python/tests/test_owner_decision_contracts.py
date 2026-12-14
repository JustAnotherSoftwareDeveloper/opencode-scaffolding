"""Source-level checks for clarification and malformed-report recovery."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]


def test_no_material_question_blocks_without_empty_tool_call() -> None:
    """Verify no material question blocks without an empty tool call."""
    content = (ROOT / "skills/ask-question/SKILL.md").read_text(
        encoding="utf-8"
    )
    schemas = [
        json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", content, re.DOTALL)
    ]
    assert schemas[0]["properties"]["questions"]["minItems"] == 1
    assert schemas[1]["properties"]["answers"].get("minItems") is None
    assert (
        "BLOCKED: No unanswered question would materially change the next step."
        in content
    )
    assert (
        "Do not invoke the question tool or return an empty-answer completion."
        in content
    )
    assert "Do not invent confirmation or preference questions" in content


def test_malformed_report_requires_supervisory_retry_not_fabrication() -> None:
    """Verify malformed reports are preserved with diagnostics."""
    delegation = (ROOT / "skills/task-delegation/SKILL.md").read_text(
        encoding="utf-8"
    )
    orchestrator = (ROOT / "agents/orchestrator.md").read_text(encoding="utf-8")
    for content in (delegation, orchestrator):
        assert "original response" in content
        assert "diagnostics" in content
    assert "Never translate malformed output into a valid report" in delegation
    assert "one worker at a time" in delegation.lower()
    assert "transient" in orchestrator
    assert "Do not edit a published `.tasks/*.json` file" in orchestrator
