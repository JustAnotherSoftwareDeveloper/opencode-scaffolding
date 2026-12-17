"""Regression checks for top-level agent roles and opencode.json permissions."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
AGENTS = ROOT / "agents"


def _text(name: str) -> str:
    return (AGENTS / name).read_text(encoding="utf-8")


def test_orchestrator_is_read_only_supervisor() -> None:
    """Verify the orchestrator preserves its read-only supervisory role."""
    text = _text("orchestrator.md").lower()

    assert "read`, `glob`, and `grep`" in text
    assert "never modify repository files" in text
    assert "dispatch-decompose" in text
    assert "decomposer" in text
    assert "task-delegation" in text
    assert "worker" in text
    assert "schemas/task-packet.schema.json" in text
    assert "schemas/worker-result.schema.json" in text
    assert "never load `breakdown-tasks` directly" in text


def test_decomposer_is_dedicated_breakdown_subagent() -> None:
    """Verify the decomposer subagent owns breakdown-tasks execution."""
    text = _text("decomposer.md").lower()

    assert "breakdown-tasks" in text
    assert "schemas/task-packet.schema.json" in text
    assert "schemas/worker-result.schema.json" in text
    assert "never modify repository source files" in text
    assert "do not call `task` or `question`" in text


def test_planner_is_direct_multi_skill_agent() -> None:
    """Verify the planner is a direct multi-skill agent."""
    text = _text("planner.md").lower()

    assert "direct primary agent" in text
    assert "multiple skills may be composed" in text
    assert "generic-research" in text
    assert "generic-analysis" in text
    assert "generic-audit" in text
    assert "proposal" in text
    assert "plan-writer" in text
    assert "plan-audit" in text
    assert "task-contract" in text
    assert 'task: "deny"' in text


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


def test_simple_is_direct_skill_loading_agent() -> None:
    """Verify simple is a direct primary agent with no sub-delegation."""
    text = _text("simple.md")
    frontmatter = text.split("---", 2)[1]

    assert "mode: primary" in frontmatter
    assert '"*": "allow"' in frontmatter
    assert 'task: "deny"' in frontmatter
    assert frontmatter.index('"*": "allow"') < frontmatter.index('task: "deny"')
    assert "\nname:" not in frontmatter
    assert "\nversion:" not in frontmatter
    assert "direct, general-purpose primary agent" in text
    assert "through the `skill` tool" in text
    assert "without invoking subagents" in text


def test_delegator_is_hybrid_inline_and_worker_agent() -> None:
    """Verify delegator mixes direct skill work and informal delegation."""
    text = _text("delegator.md")
    frontmatter = text.split("---", 2)[1]

    assert "mode: primary" in frontmatter
    assert '"*": "allow"' in frontmatter
    assert 'worker: "allow"' in frontmatter
    assert 'dispatch-decompose: "deny"' in frontmatter
    assert 'breakdown-tasks: "deny"' in frontmatter
    assert 'display-tasks: "deny"' in frontmatter
    assert frontmatter.index('"*": "allow"') < frontmatter.index("task:")
    assert frontmatter.index('"*": "deny"') < frontmatter.index(
        'worker: "allow"'
    )
    assert "\nname:" not in frontmatter
    assert "\nversion:" not in frontmatter
    assert "adaptive-delegation" in text
    assert "task-delegation" in text
    assert "schemas/worker-result.schema.json" in text
    assert "## Deliverable" in text
    assert "strictly one `worker` at a time" in text


def test_live_agent_config_matches_orchestrator_decomposer_worker_surface() -> (
    None
):
    """Verify live opencode.json permissions and agent boundaries."""
    config = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
    assert config["default_agent"] == "orchestrator"
    assert "executor" not in config["agent"]

    orchestrator = config["agent"]["orchestrator"]
    assert orchestrator["mode"] == "primary"
    assert orchestrator["prompt"] == "{file:./agents/orchestrator.md}"
    assert orchestrator["permission"]["read"]["schemas/**"] == "allow"
    assert (
        orchestrator["permission"]["read"]["~/.config/opencode/schemas/**"]
        == "allow"
    )
    assert orchestrator["permission"]["glob"] == "allow"
    assert orchestrator["permission"]["grep"] == "allow"
    assert orchestrator["permission"]["task"] == {
        "*": "deny",
        "decomposer": "allow",
        "worker": "allow",
    }
    assert orchestrator["permission"]["skill"] == {
        "*": "deny",
        "ask-question": "allow",
        "dispatch-decompose": "allow",
        "display-tasks": "allow",
        "task-delegation": "allow",
    }

    decomposer = config["agent"]["decomposer"]
    assert decomposer["mode"] == "subagent"
    assert decomposer["hidden"] is True
    assert decomposer["prompt"] == "{file:./agents/decomposer.md}"
    assert decomposer["permission"]["edit"] == "deny"
    assert decomposer["permission"]["write"] == "deny"
    assert decomposer["permission"]["task"] == "deny"
    assert decomposer["permission"]["question"] == "deny"
    assert decomposer["permission"]["skill"] == "allow"

    planner = config["agent"]["planner"]
    assert planner["mode"] == "primary"
    assert planner["prompt"] == "{file:./agents/planner.md}"
    assert planner["permission"]["task"] == "deny"

    simple = config["agent"]["simple"]
    assert simple["mode"] == "primary"
    assert simple["prompt"] == "{file:./agents/simple.md}"
    assert simple["permission"] == {"*": "allow", "task": "deny"}

    delegator = config["agent"]["delegator"]
    assert delegator["mode"] == "primary"
    assert delegator["prompt"] == "{file:./agents/delegator.md}"
    assert delegator["permission"] == {
        "*": "allow",
        "task": {"*": "deny", "worker": "allow"},
        "skill": {
            "*": "allow",
            "dispatch-decompose": "deny",
            "breakdown-tasks": "deny",
            "display-tasks": "deny",
        },
    }

    skill_manager = config["agent"]["skill-manager"]
    assert skill_manager["mode"] == "primary"
    assert skill_manager["prompt"] == "{file:./agents/skill-manager.md}"
    assert skill_manager["permission"] == {"*": "allow", "task": "deny"}

    godmode = config["agent"]["godmode"]
    assert godmode["mode"] == "primary"
    assert godmode["prompt"] == "{file:./agents/godmode.md}"
    assert godmode["permission"] == {"*": "allow"}

    worker = config["agent"]["worker"]
    assert worker["mode"] == "subagent"
    assert worker["prompt"] == "{file:./agents/worker.md}"
    assert worker["permission"]["task"] == "deny"
    assert worker["permission"]["question"] == "deny"

    expected_agents = {path.stem for path in AGENTS.glob("*.md")}
    assert set(config["agent"]) == expected_agents


def test_orchestrator_inline_skills_do_not_require_denied_skills() -> None:
    """Verify inline skills run by orchestrator never demand denied skills."""
    for skill in ("dispatch-decompose", "task-delegation"):
        text = (ROOT / "skills" / skill / "SKILL.md").read_text(
            encoding="utf-8"
        )
        assert "markdown-writing-guide" not in text
        assert "functions.subagent" not in text
