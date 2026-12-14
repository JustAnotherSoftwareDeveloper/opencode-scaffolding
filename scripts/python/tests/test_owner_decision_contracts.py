"""Source-level checks for clarification and malformed-report recovery."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]


def test_ask_question_skips_when_unneeded_and_never_sends_empty_batch() -> None:
    """Verify ask-question stays concise, skips unneeded calls, and batches."""
    content = (ROOT / "skills/ask-question/SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "```json" not in content
    assert "do not call the `question` tool" in content.lower()
    assert "never submit an empty `questions` array" in content.lower()
    assert "Never invent confirmation or preference questions" in content
    assert 'manual "Other" option' in content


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
