"""Coherence and JSON Schema checks for the canonical worker result envelope."""

from __future__ import annotations

import json
import re
from pathlib import Path

import jsonschema
import pytest

from lib.schema import load_worker_result_schema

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
    "skills/customize-opencode/SKILL.md",
    "skills/skill-template-library/templates/delegated.SKILL.template.md",
    "skills/task-delegation/reference/README.md",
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

JSON_FENCE_RE = re.compile(
    r"\A```json\n(.*?)\n```\n\n## Deliverable\n", re.DOTALL
)


def read(relative: str) -> str:
    """Read a repository file as text."""
    return (ROOT / relative).read_text(encoding="utf-8")


def test_worker_result_schema_is_valid_draft7() -> None:
    """Verify worker-result.schema.json is valid Draft-07 JSON Schema."""
    schema = load_worker_result_schema()
    jsonschema.Draft7Validator.check_schema(schema)
    assert set(schema["required"]) == {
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
    config = json.loads(read("opencode.json"))

    orchestrator = config["agent"]["orchestrator"]["permission"]
    assert orchestrator["read"]["*"] == "allow"
    assert orchestrator["read"]["~/.config/opencode/schemas/**"] == "allow"
    assert (
        orchestrator["external_directory"]["~/.config/opencode/schemas/**"]
        == "allow"
    )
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
        assert orchestrator["read"][pattern] == "deny"

    worker = config["agent"]["worker"]["permission"]
    assert worker["*"] == "allow"


@pytest.mark.parametrize("name", VALID_SCHEMA_FIXTURES)
def test_structured_fixtures_conform_to_worker_result_schema(
    name: str,
) -> None:
    """Verify fixtures match the hybrid JSON + Deliverable schema."""
    schema = load_worker_result_schema()
    content = read(f"skills/task-delegation/reference/fixtures/{name}")
    match = JSON_FENCE_RE.match(content)
    assert match is not None, (
        f"{name}: missing fenced JSON + ## Deliverable envelope"
    )
    payload = json.loads(match.group(1))
    errors = list(jsonschema.Draft7Validator(schema).iter_errors(payload))
    assert not errors, f"{name}: {errors}"


def test_malformed_status_fixture_fails_schema_validation() -> None:
    """Verify malformed-status.txt is rejected by worker-result.schema.json."""
    schema = load_worker_result_schema()
    content = read(
        "skills/task-delegation/reference/fixtures/malformed-status.txt"
    )
    match = JSON_FENCE_RE.match(content)
    assert match is not None
    payload = json.loads(match.group(1))
    errors = list(jsonschema.Draft7Validator(schema).iter_errors(payload))
    assert errors


def test_legacy_table_is_only_an_invalid_fixture() -> None:
    """Verify only the invalid fixture uses the legacy table envelope."""
    fixture_root = ROOT / "skills/task-delegation/reference/fixtures"
    table_fixtures = {
        path.name
        for path in fixture_root.glob("*.txt")
        if "| Field | Value |" in path.read_text(encoding="utf-8")
    }
    assert table_fixtures == {"invalid-table-envelope.txt"}
