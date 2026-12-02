"""Regression tests for the worker planning and assignment contract."""

from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).parents[3]


def read(relative: str) -> str:
    """Read a repository file as text."""
    return (ROOT / relative).read_text()


def normalized(relative: str) -> str:
    """Read repository prose with case and whitespace normalized."""
    return " ".join(read(relative).split()).casefold()


def test_worker_reports_planning_context_separately() -> None:
    """Verify worker separates planning context from executable skills."""
    worker = normalized("agents/worker.md")
    contract = normalized("output-contract-template.md")
    assert "load every materially relevant planning" in worker
    assert "separately" in worker
    assert "planning context loaded" in contract
    assert "successfully loaded executable skill" in contract


def test_worker_requires_bounded_assignments_and_two_pass_reconciliation() -> (
    None
):
    """Verify workers enforce bounded assignments and reconciliation passes."""
    content = normalized("agents/worker.md")
    assert "one operation owner and zero to two documentation skills" in content
    assert "collector-winning existing `skill.md` path" in content
    assert (
        "reconcile each generated task to exactly one `class: operation` owner"
        in content
    )
    assert "any stale path" in content


def test_delegation_uses_flexible_resource_semantics_and_list_envelope() -> (
    None
):
    """Verify delegation uses flexible resources and the list-based envelope."""
    content = normalized("skills/task-delegation/SKILL.md")
    assert "block on stale or substituted paths" in content
    assert "reads as minimum starting context" in content
    assert "writes as strong suggestions" in content
    assert "output-contract-template.md" in content
    assert "sole authority for the envelope grammar" in content
    assert "do not maintain a second grammar" in content
    assert "malformed report is not a deliverable" in content


def test_live_delegation_contracts_preserve_supplied_identity() -> None:
    """Verify the live delegator and worker contracts preserve task identity."""
    delegator = normalized("agents/delegator.md")
    assert "preserve the slug unchanged" in delegator
    assert "accepted canonical packets unchanged" in delegator

    worker = normalized("agents/worker.md")
    assert "one stateless delegation packet" in worker
    assert "eight sections" in worker
