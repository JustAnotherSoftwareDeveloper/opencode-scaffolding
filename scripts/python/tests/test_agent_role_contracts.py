"""Regression checks for top-level agent roles and OpenCode V2 contracts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
AGENTS = ROOT / "agents"
FORBIDDEN_FRONTMATTER_KEYS = frozenset(
    {
        "name",
        "version",
        "permission",
        "tools",
        "prompt",
        "variant",
        "disable",
        "temperature",
        "top_p",
        "maxSteps",
    }
)


def _text(name: str) -> str:
    return (AGENTS / name).read_text(encoding="utf-8")


def _frontmatter(name: str) -> dict[str, Any]:
    raw = _text(name).split("---", 2)[1]
    data: object = yaml.safe_load(raw)
    assert isinstance(data, dict)
    raw_dict = cast("dict[object, Any]", data)
    return {str(k): v for k, v in raw_dict.items()}


def _rule(action: str, resource: str, effect: str) -> dict[str, str]:
    return {"action": action, "resource": resource, "effect": effect}


def test_all_agents_use_clean_native_v2_frontmatter() -> None:
    """Verify every agents/*.md file uses clean native V2 frontmatter."""
    for path in sorted(AGENTS.glob("*.md")):
        meta = _frontmatter(path.name)
        assert not (FORBIDDEN_FRONTMATTER_KEYS & set(meta)), path.name
        assert meta["mode"] in {"primary", "subagent", "all"}, path.name
        assert isinstance(meta["description"], str)
        assert meta["description"]
        assert isinstance(meta["permissions"], list)
        assert meta["permissions"]


def test_orchestrator_is_read_only_supervisor() -> None:
    """Verify the orchestrator preserves its read-only supervisory role."""
    meta = _frontmatter("orchestrator.md")
    perms = meta["permissions"]
    text = _text("orchestrator.md").lower()

    assert meta["mode"] == "primary"
    assert perms[0] == _rule("*", "*", "deny")
    assert _rule("read", "schemas/**", "allow") in perms
    assert _rule("read", "~/.config/opencode/schemas/**", "allow") in perms
    assert _rule("glob", "*", "allow") in perms
    assert _rule("grep", "*", "allow") in perms
    assert perms.index(_rule("subagent", "*", "deny")) < perms.index(
        _rule("subagent", "decomposer", "allow")
    )
    assert perms.index(_rule("subagent", "*", "deny")) < perms.index(
        _rule("subagent", "worker", "allow")
    )
    assert perms.index(_rule("skill", "*", "deny")) < perms.index(
        _rule("skill", "dispatch-decompose", "allow")
    )
    for allowed_skill in (
        "ask-question",
        "dispatch-decompose",
        "display-tasks",
        "task-delegation",
    ):
        assert _rule("skill", allowed_skill, "allow") in perms

    assert "read`, `glob`, and `grep`" in text
    assert "never modify repository files" in text
    assert "dispatch-decompose" in text
    assert "decomposer" in text
    assert "task-delegation" in text
    assert "worker" in text
    assert "schemas/task-packet.schema.json" in text
    assert "schemas/worker-result.schema.json" in text
    assert "never load `breakdown-tasks` directly" in text
    assert "sessionid" in text
    assert "<subagent>" in text
    assert "task_id" not in text


def test_decomposer_is_dedicated_breakdown_subagent() -> None:
    """Verify the decomposer subagent owns breakdown-tasks execution."""
    meta = _frontmatter("decomposer.md")
    perms = meta["permissions"]
    text = _text("decomposer.md").lower()

    assert meta["mode"] == "subagent"
    assert meta["hidden"] is True
    assert meta["steps"] == 40
    assert perms[0] == _rule("*", "*", "deny")
    assert _rule("shell", "*", "allow") in perms
    assert _rule("skill", "*", "allow") in perms
    assert _rule("edit", "*", "deny") in perms
    assert _rule("subagent", "*", "deny") in perms
    assert _rule("question", "*", "deny") in perms
    assert all(rule["action"] != "list" for rule in perms)
    assert sum(1 for rule in perms if rule["action"] == "edit") == 1

    assert "breakdown-tasks" in text
    assert "schemas/task-packet.schema.json" in text
    assert "schemas/worker-result.schema.json" in text
    assert "never modify repository source files" in text
    assert "do not call `subagent` or `question`" in text


def test_planner_is_direct_multi_skill_agent() -> None:
    """Verify the planner is a direct multi-skill agent."""
    meta = _frontmatter("planner.md")
    text = _text("planner.md").lower()

    assert meta["mode"] == "primary"
    assert meta["permissions"] == [
        _rule("*", "*", "allow"),
        _rule("subagent", "*", "deny"),
    ]
    assert "direct primary agent" in text
    assert "multiple skills may be composed" in text
    assert "generic-research" in text
    assert "generic-analysis" in text
    assert "generic-audit" in text
    assert "proposal" in text
    assert "plan-writer" in text
    assert "plan-audit" in text
    assert "task-contract" in text


def test_skill_manager_is_direct_multi_skill_agent() -> None:
    """Verify the skill manager is a direct multi-skill agent."""
    meta = _frontmatter("skill-manager.md")
    text = _text("skill-manager.md")

    assert meta["mode"] == "primary"
    assert meta["permissions"] == [
        _rule("*", "*", "allow"),
        _rule("subagent", "*", "deny"),
    ]
    assert "normal direct primary agent for OpenCode skill work" in text
    assert "Load and use as many materially relevant skills" in text
    assert "task-packet rule of one operation owner" in text
    assert "does not limit this agent's whole turn" in text
    assert "Do not use the `subagent` tool" in text


def test_godmode_is_intentionally_unrestricted() -> None:
    """Verify GodMode remains intentionally unrestricted."""
    meta = _frontmatter("godmode.md")
    text = _text("godmode.md")

    assert meta["mode"] == "primary"
    assert meta["permissions"] == [_rule("*", "*", "allow")]
    assert "unrestricted general-purpose primary agent" in text
    assert "Any number of planning, operation, documentation" in text
    assert "does not limit GodMode's own" in text
    assert "Use all available tools as needed" in text
    assert "Delegate when specialization" in text


def test_simple_is_direct_skill_loading_agent() -> None:
    """Verify simple is a direct primary agent with no sub-delegation."""
    meta = _frontmatter("simple.md")
    text = _text("simple.md")

    assert meta["mode"] == "primary"
    assert meta["permissions"] == [
        _rule("*", "*", "allow"),
        _rule("subagent", "*", "deny"),
    ]
    assert "direct, general-purpose primary agent" in text
    assert "through the `skill` tool" in text
    assert "without invoking subagents (`subagent` is denied)" in text


def test_delegator_is_hybrid_inline_and_worker_agent() -> None:
    """Verify delegator mixes direct skill work and informal delegation."""
    meta = _frontmatter("delegator.md")
    perms = meta["permissions"]
    text = _text("delegator.md")

    assert meta["mode"] == "primary"
    assert perms[0] == _rule("*", "*", "allow")
    assert perms.index(_rule("subagent", "*", "deny")) < perms.index(
        _rule("subagent", "worker", "allow")
    )
    assert perms.index(_rule("skill", "*", "allow")) < perms.index(
        _rule("skill", "dispatch-decompose", "deny")
    )
    for denied_skill in (
        "dispatch-decompose",
        "breakdown-tasks",
        "display-tasks",
    ):
        assert _rule("skill", denied_skill, "deny") in perms
    assert "adaptive-delegation" in text
    assert "task-delegation" in text
    assert "schemas/worker-result.schema.json" in text
    assert "## Deliverable" in text
    assert "strictly one `worker` at a time" in text
    assert "sessionID" in text
    assert "<subagent>" in text
    assert "todowrite" not in text
    assert "task_id" not in text


def test_worker_frontmatter_and_boundaries() -> None:
    """Verify worker is a subagent with subagent and question denied."""
    meta = _frontmatter("worker.md")
    text = _text("worker.md")

    assert meta["mode"] == "subagent"
    assert meta["steps"] == 40
    assert meta["permissions"] == [
        _rule("*", "*", "allow"),
        _rule("subagent", "*", "deny"),
        _rule("question", "*", "deny"),
    ]
    assert "Never call `subagent` or `question`" in text


def test_live_opencode_json_uses_native_v2_schema() -> None:
    """Verify opencode.json uses native V2 keys and model-only agent blocks."""
    config = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
    assert config["default_agent"] == "orchestrator"
    for deprecated_key in ("provider", "agent", "plugin", "permission"):
        assert deprecated_key not in config

    assert config["plugins"] == ["@upstash/context7-opencode"]

    ollama = config["providers"]["ollama"]
    assert ollama["package"] == "aisdk:@ai-sdk/openai-compatible"
    assert ollama["settings"]["baseURL"] == "http://localhost:11434/v1"
    assert "npm" not in ollama
    assert "options" not in ollama
    for model_cfg in ollama["models"].values():
        assert "body" in model_cfg
        assert "options" not in model_cfg

    agents = config["agents"]
    expected_agents = {path.stem for path in AGENTS.glob("*.md")}
    assert "executor" not in agents
    assert set(agents) == expected_agents
    for agent_id, entry in agents.items():
        assert set(entry) == {"model"}, agent_id
        assert entry["model"].startswith("{env:OPENCODE_"), agent_id
        assert entry["model"].endswith("_MODEL}"), agent_id


def test_orchestrator_inline_skills_do_not_require_denied_skills() -> None:
    """Verify inline skills run by orchestrator never demand denied skills."""
    for skill in ("dispatch-decompose", "task-delegation"):
        text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert "markdown-writing-guide" not in text
        assert "functions.subagent" not in text
