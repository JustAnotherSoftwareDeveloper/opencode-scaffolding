"""Regression checks for the intended top-level agent role boundaries."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration


ROOT = Path(__file__).resolve().parents[3]
AGENTS = ROOT / "agents"


def _text(name: str) -> str:
    return (AGENTS / name).read_text(encoding="utf-8")


def test_delegator_is_smart_read_only_supervisor() -> None:
    """Verify the delegator preserves its read-only supervisor role."""
    text = _text("delegator.md")

    assert "detect obviously wrong tasks" in text
    assert (
        "Structural validity is not evidence that a task is semantically sane"
        in text
    )
    assert "Do not patch a published packet in place" in text
    assert "The accepted canonical packet remains immutable" in " ".join(
        text.split()
    )
    assert "Do not silently substitute or add a second operation owner" in text
    assert "ADAPT` is a supervisory behavior, not a worker status" in text
    assert "Never use shell, edit, implementation, or research tools" in text


def test_planner_is_direct_multi_skill_agent() -> None:
    """Verify the planner is a direct multi-skill agent."""
    text = _text("planner.md")

    assert "normal direct primary agent for planning work" in text
    assert "may load and use multiple applicable skills" in text
    assert "exactly one operation owner" in text
    assert (
        "Do not apply the canonical task rule of exactly one operation "
        "owner to the planner's whole turn." in " ".join(text.split())
    )
    assert "Do not use the `task` tool" in text


def test_skill_manager_is_direct_multi_skill_agent() -> None:
    """Verify the skill manager is a direct multi-skill agent."""
    text = _text("skill-manager.md")

    assert "normal direct primary agent for OpenCode skill work" in text
    assert "Load and use as many materially relevant skills" in text
    assert "task-packet rule of one operation owner" in text
    assert "does not limit this agent's whole turn" in text
    assert "Do not use the `task` tool" in text


def test_godmode_is_intentionally_unrestricted() -> None:
    """Verify GodMode remains intentionally unrestricted."""
    text = _text("godmode.md")

    assert "unrestricted general-purpose primary agent" in text
    assert "Any number of planning, operation, documentation" in text
    assert "does not limit GodMode's own" in text
    assert "Use all available tools as needed" in text
    assert "Delegate when specialization" in text


def test_live_agent_config_matches_delegator_and_worker_surface() -> None:
    """Verify the live delegator and worker configuration is intact."""
    config = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
    delegator = config["agent"]["delegator"]
    worker = config["agent"]["worker"]

    assert "executor" not in config["agent"]
    assert (
        delegator["permission"]["read"][
            "skills/breakdown-tasks/schema/task-packet.schema.json"
        ]
        == "allow"
    )
    assert delegator["permission"]["glob"] == "allow"
    assert delegator["permission"]["task"] == {"*": "deny", "worker": "allow"}
    assert worker["mode"] == "subagent"
    assert worker["permission"]["task"] == "deny"
    assert worker["permission"]["question"] == "deny"
