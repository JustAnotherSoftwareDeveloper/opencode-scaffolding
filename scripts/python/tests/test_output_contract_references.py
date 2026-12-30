"""Coherence and JSON Schema checks for the canonical worker result envelope."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import cast

import pytest
import yaml

from lib.json_schema import validate_draft7
from tests.helpers import load_worker_result_schema

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[3]
CONTRACT = "schemas/worker-result.schema.json"

CONSUMERS = (
    "agents/worker.md",
    "agents/decomposer.md",
    "agents/orchestrator.md",
    "skills/task-delegation/SKILL.md",
    "skills/dispatch-decompose/SKILL.md",
    "skills/breakdown-tasks/SKILL.md",
    "skills/generic-executor/SKILL.md",
    "skills/skill-template-library/templates/delegated.SKILL.template.md",
)

VALID_SCHEMA_FIXTURES = (
    "blocked.txt",
    "complete-file-change.txt",
    "complete-markdown-payload.txt",
    "complete-no-files.txt",
    "decomposition-complete.txt",
    "empty-success-payload.txt",
    "false-completion.txt",
    "list-multiline-payload.txt",
    "partial.txt",
)

JSON_FENCE_RE = re.compile(r"\A```json\n(.*?)\n```\n\n## Deliverable\n", re.DOTALL)


def read(relative: str) -> str:
    """Read a repository file as text."""
    return (ROOT / relative).read_text(encoding="utf-8")


def test_worker_result_schema_is_valid_draft7() -> None:
    """Verify worker-result.schema.json is valid Draft-07 JSON Schema."""
    schema = load_worker_result_schema()
    assert validate_draft7({}, schema)
    required = schema["required"]
    assert isinstance(required, list)
    assert set(cast("list[str]", required)) == {
        "status",
        "summary",
        "skillsLoaded",
        "readsReliedOn",
        "fileChanges",
        "verification",
        "deviations",
        "blocker",
        "unblockCondition",
    }
    assert not (ROOT / "output-contract-template.md").exists()


def test_active_producers_and_consumers_reference_canonical_schema() -> None:
    """Verify active agents and skills reference worker-result.schema.json."""
    for relative in CONSUMERS:
        assert CONTRACT in read(relative), relative


def test_agents_keep_distinct_schema_read_policies() -> None:
    """Verify each agent reads schemas/** within its safety boundaries."""
    orch_meta = yaml.safe_load(read("agents/orchestrator.md").split("---", 2)[1])
    orchestrator = orch_meta["permissions"]
    assert {"action": "read", "resource": "*", "effect": "allow"} in (orchestrator)
    assert {
        "action": "read",
        "resource": "~/.config/opencode/schemas/**",
        "effect": "allow",
    } in orchestrator
    assert {
        "action": "external_directory",
        "resource": "~/.config/opencode/schemas/**",
        "effect": "allow",
    } in orchestrator
    for pattern in (
        "skills/**",
        ".opencode/skills/**",
        ".claude/skills/**",
        ".agents/skills/**",
        "~/.config/opencode/skills/**",
        ".env",
        ".env.*",
        "**/.env",
        "**/.env.*",
    ):
        assert {
            "action": "read",
            "resource": pattern,
            "effect": "deny",
        } in orchestrator

    worker_meta = yaml.safe_load(read("agents/worker.md").split("---", 2)[1])
    assert worker_meta["permissions"][0] == {
        "action": "*",
        "resource": "*",
        "effect": "allow",
    }


@pytest.mark.parametrize("name", VALID_SCHEMA_FIXTURES)
def test_structured_fixtures_conform_to_worker_result_schema(
    name: str,
) -> None:
    """Verify fixtures match the hybrid JSON + Deliverable schema."""
    schema = load_worker_result_schema()
    content = read(f"scripts/python/tests/fixtures/worker_results/{name}")
    match = JSON_FENCE_RE.match(content)
    assert match is not None, f"{name}: missing fenced JSON + ## Deliverable envelope"
    payload: object = json.loads(match.group(1))
    errors = validate_draft7(payload, schema)
    assert not errors, f"{name}: {errors}"


def test_malformed_status_fixture_fails_schema_validation() -> None:
    """Verify malformed-status.txt is rejected by worker-result.schema.json."""
    schema = load_worker_result_schema()
    content = read("scripts/python/tests/fixtures/worker_results/malformed-status.txt")
    match = JSON_FENCE_RE.match(content)
    assert match is not None
    payload: object = json.loads(match.group(1))
    errors = validate_draft7(payload, schema)
    assert errors


def test_obsolete_wrapper_and_fixture_directories_removed() -> None:
    """Verify removed legacy skills and runtime fixture dirs stay gone."""
    for relative in (
        "skills/customize-opencode",
        "skills/skill-orchestration-reference",
        "skills/dispatch-decompose/reference",
        "skills/task-delegation/reference",
    ):
        assert not (ROOT / relative).exists(), relative
