"""Focused fixtures for the read-only plan-audit operation.

All proposal fixtures use the one-document monolithic PROPOSAL.md format
introduced during the single-file migration.  Historical multi-file strings
are not used here; coverage for multi-file input path handling is exercised
through the parser's structured section extraction, source-documents
resolution, and connection of declared names to indexed sources.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "skills" / "plan-audit" / "scripts" / "plan_audit.py"
SPEC = importlib.util.spec_from_file_location(
    "plan_audit_under_test", MODULE_PATH
)
assert SPEC and SPEC.loader
plan_audit = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = plan_audit
SPEC.loader.exec_module(plan_audit)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


PROPOSAL_BASE = """---
title: audit fixture
slug: audit-fixture
created: "1725148800000"
created-at: "2024-09-01T00:00:00Z"
status: draft
readiness: review-ready
decision-owner: test-engineer
source-documents:
  - analysis/source.md
---
# Audit fixture

## Table of Contents

- [Recommendation](#recommendation)
- [Technical Rationale](#technical-rationale)
- [Questions](#questions)
- [Options Considered](#options-considered)
- [Implementation Details](#implementation-details)
- [Verification Criteria](#verification-criteria)
- [Sources](#sources)

## Recommendation
Adopt a read-only plan audit.

## Technical Rationale
The current plan needs independent evidence. \
The decision selects the audit behavior. Use stable, reproducible evidence.

## Questions

None.

## Options Considered
A read-only report is preferred.

## Implementation Details
Implement the audit report and collector provenance. Include the plan audit; \
exclude repair and approval. Preserve immutable inputs and write only \
the external report.{drift}

## Verification Criteria
The report exposes all three checks and stable findings.

## Sources
- [Source](./analysis/source.md)
"""


def _proposal(root: Path, *, drift: bool = False) -> None:
    """Create a one-document monolithic PROPOSAL.md with one copied source."""
    _write(
        root / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift=" drift" if drift else ""),
    )
    _write(
        root / "analysis" / "source.md",
        "# Source\nThe source supports the selected direction.\n",
    )


def _untraceable_proposal(proposal: Path) -> None:
    """Replace traceability sections with terms absent from the plan."""
    path = proposal / "PROPOSAL.md"
    text = path.read_text(encoding="utf-8")
    start = text.index("## Implementation Details")
    end = text.index("## Sources")
    path.write_text(
        text[:start]
        + "## Implementation Details\n"
        + "Zephyrometry calibrates quartzite lattice fixtures.\n\n"
        + "## Verification Criteria\n"
        + "Xyloglyphic validation proves the quartzite invariant.\n\n"
        + text[end:],
        encoding="utf-8",
    )


def _task(
    *, skills: list[str] | None = None, compound: bool = False
) -> dict[str, Any]:
    return {
        "taskId": "audit-report",
        "purpose": "Produce the immutable audit report"
        if not compound
        else "Audit the plan and repair the report",
        "context": (
            "Trace the Recommendation, Scope and Exclusions, Design "
            "Constraints, "
            "Implementation Details, and Verification Criteria from "
            "PROPOSAL.md. "
            "Preserve the Open Question: label and copied source identity. "
            "The task is read-only and writes only the external audit report."
        ),
        "filesToRead": ["PROPOSAL.md", "analysis/source.md"],
        "filesToWrite": ["audit-report.md"],
        "skills": skills or ["plan-audit"],
        "executionInstructions": [
            {"step": 1, "action": "Read the immutable plan snapshot."},
            {"step": 2, "action": "Write the external report."},
        ],
        "verification": [
            "The report contains all three independently statused checks."
        ],
        "expectedOutput": "One UTF-8 Markdown audit report.",
        "verificationCoverage": {
            "observable": ["Report sections and disposition are present."],
            "coverage": "complete",
        },
        "dependencies": [],
        "antiPatternSignals": (
            ["implementation-plus-independent-verification"]
            if compound
            else ["none"]
        ),
        "purposeOutputAlignment": {
            "status": "aligned",
            "evidence": "The purpose names the one Markdown report.",
        },
    }


def _unrelated_task(skills: list[str]) -> dict[str, Any]:
    """Return a task whose text shares no term with the fallback profile."""
    task = _task(skills=skills)
    task.update(
        {
            "purpose": "Create a customer onboarding email",
            "context": (
                "Write a concise welcome note using the supplied profile."
            ),
            "filesToRead": ["customer-profile.json"],
            "filesToWrite": ["welcome-email.md"],
            "executionInstructions": [
                {"step": 1, "action": "Read the customer profile."},
                {"step": 2, "action": "Write the welcome email."},
            ],
            "expectedOutput": "One customer welcome email.",
        }
    )
    return task


def _fallback_profile_task() -> dict[str, Any]:
    """Return a task whose text matches the generic-executor profile."""
    task = _task(skills=["generic-executor"])
    task.update(
        {
            "purpose": "Execute the bounded task",
            "context": (
                "Use the canonical task packet and return the bounded "
                "task result."
            ),
            "filesToRead": ["packet.json"],
            "filesToWrite": ["result.md"],
            "executionInstructions": [
                {"step": 1, "action": "Execute the bounded task."},
                {"step": 2, "action": "Return the bounded task result."},
            ],
            "expectedOutput": "One bounded task result.",
        }
    )
    return task


def _plan(
    root: Path, tasks: list[dict[str, Any]], *, include_brief: bool = True
) -> None:
    if include_brief:
        _write(
            root / "PLAN.md",
            "# Plan brief\n"
            "The plan preserves recommendation, scope and exclusions, "
            "design constraints, implementation targets, and verification "
            "tests.\n",
        )
    _write(root / "tasks.md", "# Tasks\n\nProduce the immutable audit report\n")
    (root / "analysis").mkdir(parents=True, exist_ok=True)
    _write(
        root / "analysis/source.md",
        "# Copied source\nThe source supports the selected direction.\n",
    )
    packet = {
        "summary": "audit fixture",
        "slug": "audit-fixture",
        "tasks": tasks,
        "boundaryReview": {
            "requestResultInventory": {
                "auditReport": {
                    "result": "Produce one immutable plan audit report.",
                    "kind": "immediate",
                    "disposition": "represented-by-task",
                },
            },
            "taskReviews": {
                str(task.get("taskId") or f"task-{index + 1}"): {
                    "immediateResult": str(
                        task.get("expectedOutput", "Audit report")
                    ),
                    "predecessorOutputs": [],
                    "preAssignmentDisposition": "single-result",
                    "acceptanceDisposition": "accepted",
                }
                for index, task in enumerate(tasks)
            },
            "warningDispositions": {},
        },
    }
    _write(root / "tasks.json", json.dumps(packet, indent=2))


def _collector(
    root: Path,
    *,
    task_contract: bool = False,
    generic_executor_path: Path | None = None,
) -> list[dict[str, Any]]:
    del root, task_contract
    records = [
        {
            "name": "plan-audit",
            "description": (
                "Use when auditing one immutable proposal-derived plan "
                "snapshot without changing audited inputs."
            ),
            "selection": {"role": "owner"},
            "class": "operation",
            "path": str(ROOT / "skills" / "plan-audit" / "SKILL.md"),
            "source": "project",
        },
        {
            "name": "plan-writer",
            "description": (
                "Use when creating a source-document plan workspace that "
                "produces executable task JSON."
            ),
            "selection": {"role": "owner"},
            "class": "operation",
            "path": str(ROOT / "skills" / "plan-writer" / "SKILL.md"),
            "source": "project",
        },
        {
            "name": "generic-executor",
            "description": (
                "Use as the default operation for executing one bounded task "
                "when no specialized operation clearly owns the result."
            ),
            "selection": {"role": "owner"},
            "class": "operation",
            "path": str(
                generic_executor_path
                or ROOT / "skills" / "generic-executor" / "SKILL.md"
            ),
            "source": "project",
        },
    ]
    records.append(
        {
            "name": "task-contract",
            "description": "Use when referencing shared task semantics.",
            "selection": {"role": "reference"},
            "class": "documentation",
            "path": str(ROOT / "skills" / "task-contract" / "SKILL.md"),
            "source": "project",
        }
    )
    return records


def _input(
    tmp_path: Path, *, copied: bool = False, comparison: Path | None = None
) -> tuple[dict[str, Any], Path, Path]:
    plan = tmp_path / "plan"
    proposal = tmp_path / "proposal"
    _proposal(proposal)
    _plan(plan, [_task()])
    audit_directory = tmp_path / ".audit"
    audit_directory.mkdir()
    output = audit_directory / "audit.md"
    baseline: dict[str, Any] = {"mode": "authoritative", "root": str(proposal)}
    if copied:
        manifest = []
        for path in sorted(proposal.rglob("*")):
            if path.is_file():
                data = path.read_bytes()
                manifest.append(
                    {
                        "path": path.relative_to(proposal).as_posix(),
                        "bytes": len(data),
                        "sha256": plan_audit.hashlib.sha256(data).hexdigest(),
                    }
                )
        baseline = {
            "mode": "copied-snapshot",
            "root": str(proposal),
            "unavailableReason": "authoritative unavailable",
            "originIdentity": "fixture-origin",
            "captureTime": "2026-08-24T00:00:00Z",
            "manifest": manifest,
        }
    if comparison:
        baseline["comparisonSnapshot"] = {"root": str(comparison)}
    return (
        {
            "planWorkspace": str(plan),
            "proposalBaseline": baseline,
            "assignmentInventory": None,
            "auditOutput": str(output),
        },
        plan,
        proposal,
    )


def test_clean_report_is_composite_and_read_only(tmp_path: Path) -> None:
    """Verify a clean audit reports all checks without mutating inputs."""
    raw, plan, proposal = _input(tmp_path)
    before = {
        path: path.read_bytes()
        for path in [*plan.rglob("*"), *proposal.rglob("*")]
        if path.is_file()
    }
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "PASS"
    assert [check.name for check in result.checks] == [
        "Proposal compliance",
        "Task atomicity",
        "Skill assignment",
    ]
    assert "## Proposal compliance" in result.report
    assert "## Task atomicity" in result.report
    assert "## Skill assignment" in result.report
    assert result.report_path == Path(raw["auditOutput"])
    assert result.report_path.read_text(encoding="utf-8").startswith(
        "# Plan Audit Report"
    )
    after = {
        path: path.read_bytes()
        for path in [*plan.rglob("*"), *proposal.rglob("*")]
        if path.is_file()
    }
    assert before == after
    assert (
        json.loads((plan / "tasks.json").read_text(encoding="utf-8"))["slug"]
        == "audit-fixture"
    )


def test_no_lexical_overlap_is_a_visible_nonblocking_hint(
    tmp_path: Path,
) -> None:
    """Verify lexical hints are visible but do not change an otherwise valid PASS."""
    raw, _plan, proposal = _input(tmp_path)
    _untraceable_proposal(proposal)
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "PASS"
    assert result.checks[0].disposition == "PASS"
    hints = [
        item
        for item in result.checks[0].diagnostics
        if item.criterion
        in {"IMPLEMENTATION-TRACEABILITY", "VERIFICATION-TRACEABILITY"}
    ]
    assert {item.criterion for item in hints} == {
        "IMPLEMENTATION-TRACEABILITY",
        "VERIFICATION-TRACEABILITY",
    }
    assert all(item.status == "HINT" for item in hints)
    assert "IMPLEMENTATION-TRACEABILITY" in result.report
    assert "VERIFICATION-TRACEABILITY" in result.report
    assert "`HINT`" in result.report


def test_independent_failure_controls_despite_traceability_hints(
    tmp_path: Path,
) -> None:
    """Verify an independent FAIL still drives the check and overall result."""
    raw, plan, proposal = _input(tmp_path)
    _untraceable_proposal(proposal)
    _plan(plan, [_task(compound=True)])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "FAIL"
    assert result.checks[1].disposition == "FAIL"
    assert any(
        item.criterion == "COMPOUND-SIGNAL"
        for item in result.checks[1].diagnostics
    )
    assert any(item.status == "HINT" for item in result.checks[0].diagnostics)


def test_independent_blocker_controls_despite_traceability_hints(
    tmp_path: Path,
) -> None:
    """Verify an independent BLOCKED still drives overall disposition."""
    raw, _plan, proposal = _input(tmp_path)
    _untraceable_proposal(proposal)
    failed = plan_audit.CollectorResult(
        False, [], stderr="collector unavailable", returncode=1
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda _cwd: failed,
    )
    assert result.overall == "BLOCKED"
    assert result.checks[0].disposition == "PASS"
    assert result.checks[2].disposition == "BLOCKED"
    assert any(item.status == "HINT" for item in result.checks[0].diagnostics)


def test_missing_packet_slug_fails_closed_as_a_schema_error(
    tmp_path: Path,
) -> None:
    """Verify a packet without a slug fails the schema check."""
    raw, plan, _ = _input(tmp_path)
    packet = json.loads((plan / "tasks.json").read_text(encoding="utf-8"))
    packet.pop("slug")
    _write(plan / "tasks.json", json.dumps(packet))

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[1].disposition == "FAIL"
    assert any(
        item.criterion == "PACKET-SCHEMA"
        for item in result.checks[1].diagnostics
    )


def test_compound_task_fails_only_atomicity_and_keeps_sections(
    tmp_path: Path,
) -> None:
    """Verify a compound task fails atomicity without hiding other checks."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_task(compound=True)])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "FAIL"
    assert result.checks[0].disposition == "PASS"
    assert result.checks[1].disposition == "FAIL"
    assert result.checks[2].disposition == "PASS"


def test_missing_required_verification_fails_schema(tmp_path: Path) -> None:
    """Verify omitted required verification fails schema validation."""
    raw, plan, _ = _input(tmp_path)
    task = _task()
    task.pop("verification")
    _plan(plan, [task])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "FAIL"
    assert result.checks[1].disposition == "FAIL"
    assert any(
        item.criterion == "PACKET-SCHEMA" and "verification" in item.message
        for item in result.checks[1].diagnostics
    )


def test_blocked_collector_does_not_hide_other_checks(tmp_path: Path) -> None:
    """Verify a blocked collector leaves independent audit results visible."""
    raw, _, _ = _input(tmp_path)
    failed = plan_audit.CollectorResult(
        False, [], stderr="collector unavailable", returncode=1
    )
    result = plan_audit.audit(
        raw, workspace_root=tmp_path, collector_runner=lambda _cwd: failed
    )
    assert result.overall == "BLOCKED"
    assert result.checks[0].disposition == "PASS"
    assert result.checks[1].disposition == "PASS"
    assert result.checks[2].disposition == "BLOCKED"
    assert "## Task atomicity" in result.report


def test_input_drift_blocks_the_snapshot_after_checks_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify mid-audit input drift blocks the immutable snapshot."""
    raw, plan, _ = _input(tmp_path)
    original = plan_audit._skill_check

    def mutate(*args: Any, **kwargs: Any) -> Any:
        result = original(*args, **kwargs)
        tasks_md = plan / "tasks.md"
        tasks_md.write_text(
            tasks_md.read_text(encoding="utf-8") + " external drift\n",
            encoding="utf-8",
        )
        return result

    monkeypatch.setattr(plan_audit, "_skill_check", mutate)
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "BLOCKED"
    assert all(check.disposition == "BLOCKED" for check in result.checks)
    assert any(
        item.criterion == "INPUT-DRIFT" for item in result.checks[0].diagnostics
    )


def test_passive_documentation_is_allowed_with_an_operation_owner(
    tmp_path: Path,
) -> None:
    """Verify passive documentation is valid alongside an operation owner."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_task(skills=["plan-audit", "task-contract"])])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd, task_contract=True),
    )

    assert result.checks[2].disposition == "PASS"


def test_passive_documentation_without_an_operation_owner_fails(
    tmp_path: Path,
) -> None:
    """Verify passive documentation without an operation owner fails."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_task(skills=["task-contract"])])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd, task_contract=True),
    )

    assert result.checks[2].disposition == "FAIL"
    assert any(
        item.criterion == "EXECUTABLE-OWNER"
        for item in result.checks[2].diagnostics
    )


def test_mismatched_operation_contract_fails(tmp_path: Path) -> None:
    """Reject an operation whose profile has no request-facing match."""
    raw, plan, _ = _input(tmp_path)
    task = _task(skills=["plan-writer"])
    task.update(
        {
            "purpose": "Create a customer onboarding email",
            "context": (
                "Write a concise welcome note using the supplied profile."
            ),
            "filesToRead": ["customer-profile.json"],
            "filesToWrite": ["welcome-email.md"],
            "executionInstructions": [
                {"step": 1, "action": "Read the customer profile."},
                {"step": 2, "action": "Write the welcome email."},
            ],
            "expectedOutput": "One customer welcome email.",
        }
    )
    _plan(plan, [task])
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[2].disposition == "FAIL"
    assert any(
        item.criterion == "CONTRACT-FIT"
        for item in result.checks[2].diagnostics
    )


def test_generic_executor_fallback_accepts_unrelated_task_text(
    tmp_path: Path,
) -> None:
    """Accept the reconciled fallback owner when no profile term matches."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_unrelated_task(["generic-executor"])])

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[2].disposition == "PASS"
    assert not any(
        item.criterion == "CONTRACT-FIT"
        for item in result.checks[2].diagnostics
    )


def test_specialized_operation_still_fails_contract_fit_with_fallback_present(
    tmp_path: Path,
) -> None:
    """Keep the lexical fit failure for a specialized operation."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_unrelated_task(["plan-writer"])])
    records = _collector(tmp_path)
    assert any(record["name"] == "generic-executor" for record in records)

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda _cwd: records,
    )

    assert result.checks[2].disposition == "FAIL"
    assert any(
        item.criterion == "CONTRACT-FIT"
        for item in result.checks[2].diagnostics
    )


@pytest.mark.parametrize("mismatch", ["name", "class"])
def test_generic_executor_fallback_identity_mismatch_fails_winning_identity(
    tmp_path: Path, mismatch: str
) -> None:
    """Reject a fallback winner whose SKILL.md identity does not match."""
    raw, plan, _ = _input(tmp_path)
    _plan(plan, [_fallback_profile_task()])
    real_skill = (ROOT / "skills" / "generic-executor" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    if mismatch == "name":
        text = real_skill.replace(
            "name: generic-executor", "name: generic-executor-renamed", 1
        )
    else:
        text = real_skill.replace(
            "class: operation", "class: documentation", 1
        )
    skill_file = tmp_path / "impostor-skill" / "SKILL.md"
    _write(skill_file, text)

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(
            cwd, generic_executor_path=skill_file
        ),
    )

    assert result.checks[2].disposition == "FAIL"
    assert any(
        item.criterion == "WINNING-IDENTITY"
        for item in result.checks[2].diagnostics
    )


def test_persisted_stale_winner_is_comparison_failure_not_a_repair(
    tmp_path: Path,
) -> None:
    """Verify a stale persisted skill winner fails without being repaired."""
    raw, _, _ = _input(tmp_path)
    inventory = tmp_path / "inventory.json"
    inventory.write_text(
        json.dumps(
            [
                {
                    "name": "plan-writer",
                    "class": "operation",
                    "path": str(tmp_path / "old-plan-writer" / "SKILL.md"),
                }
            ]
        ),
        encoding="utf-8",
    )
    raw["assignmentInventory"] = str(inventory)
    raw["auditOutput"] = str(tmp_path / ".audit" / "stale.md")
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[2].disposition == "FAIL"
    assert any(
        item.criterion == "HISTORICAL-WINNER-DRIFT"
        for item in result.checks[2].diagnostics
    )
    assert "no correction" in result.report


def test_authoritative_copy_drift_is_stable_source_finding(
    tmp_path: Path,
) -> None:
    """Verify authoritative-copy drift produces stable source findings."""
    raw, _, proposal = _input(tmp_path)
    comparison = tmp_path / "copy"
    _proposal(comparison, drift=True)
    manifest = []
    for path in sorted(comparison.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            manifest.append(
                {
                    "path": path.relative_to(comparison).as_posix(),
                    "bytes": len(data),
                    "sha256": plan_audit.hashlib.sha256(data).hexdigest(),
                }
            )
    raw["proposalBaseline"]["comparisonSnapshot"] = {
        "root": str(comparison),
        "originIdentity": "comparison-origin",
        "captureTime": "2026-08-24T00:00:00Z",
        "manifest": manifest,
    }
    raw["auditOutput"] = str(tmp_path / ".audit" / "drift.md")
    first = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    raw["auditOutput"] = str(tmp_path / ".audit" / "drift-again.md")
    second = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    first_ids = [
        item.id
        for item in first.checks[0].diagnostics
        if item.criterion == "SOURCE-DRIFT"
    ]
    second_ids = [
        item.id
        for item in second.checks[0].diagnostics
        if item.criterion == "SOURCE-DRIFT"
    ]
    assert first.overall == "FAIL"
    assert first_ids == second_ids
    assert first_ids[0].startswith("PC-SOURCE-DRIFT-")


def test_copied_snapshot_requires_complete_provenance_and_manifest(
    tmp_path: Path,
) -> None:
    """Verify copied snapshots require complete provenance and manifests."""
    raw, _, _ = _input(tmp_path, copied=True)
    raw["proposalBaseline"]["originIdentity"] = ""
    with pytest.raises(plan_audit.AuditInputError):
        plan_audit.audit(
            raw,
            workspace_root=tmp_path,
            collector_runner=lambda cwd: _collector(cwd),
        )


def test_output_boundary_refuses_target_outside_audit_directory(
    tmp_path: Path,
) -> None:
    """Verify output must be beneath the repository-root .audit directory."""
    raw, _, _ = _input(tmp_path)
    raw["auditOutput"] = str(tmp_path / "outside.md")

    with pytest.raises(
        plan_audit.AuditInputError,
        match="under the repository-root .audit directory",
    ):
        plan_audit.audit(
            raw,
            workspace_root=tmp_path,
            collector_runner=lambda cwd: _collector(cwd),
        )


def test_default_git_root_accepts_root_audit_output_from_nested_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Accept the repository-root .audit report when invoked below the root."""
    subprocess.run(
        ["git", "init", "--quiet", str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    nested = tmp_path / "nested" / "working-directory"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)
    raw, _, _ = _input(tmp_path)

    result = plan_audit.audit(
        raw,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.report_path == tmp_path / ".audit" / "audit.md"
    assert result.report_path.is_file()


def test_default_git_root_rejects_nested_audit_directory_from_nested_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reject a nested .audit when the repository root is an ancestor CWD."""
    subprocess.run(
        ["git", "init", "--quiet", str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    nested = tmp_path / "nested" / "working-directory"
    nested_audit = nested / ".audit"
    nested_audit.mkdir(parents=True)
    monkeypatch.chdir(nested)
    raw, _, _ = _input(tmp_path)
    raw["auditOutput"] = str(nested_audit / "audit.md")

    with pytest.raises(
        plan_audit.AuditInputError,
        match="under the repository-root .audit directory",
    ):
        plan_audit.audit(raw, collector_runner=lambda cwd: _collector(cwd))


def test_explicit_workspace_root_accepts_root_audit_output_from_nested_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep explicit root selection independent of the nested invocation CWD."""
    nested = tmp_path / "nested" / "working-directory"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)
    raw, _, _ = _input(tmp_path)

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.report_path == tmp_path / ".audit" / "audit.md"
    assert result.report_path.is_file()


def test_output_boundary_refuses_existing_target(tmp_path: Path) -> None:
    """Verify audit output cannot overwrite an existing report."""
    raw, _, _ = _input(tmp_path)
    output = tmp_path / ".audit" / "existing.md"
    output.write_text("existing report\n", encoding="utf-8")
    raw["auditOutput"] = str(output)

    with pytest.raises(plan_audit.AuditInputError, match="refusing overwrite"):
        plan_audit.audit(
            raw,
            workspace_root=tmp_path,
            collector_runner=lambda cwd: _collector(cwd),
        )


def test_output_boundary_requires_existing_parent(tmp_path: Path) -> None:
    """Verify audit output does not create its parent directory."""
    raw, _, _ = _input(tmp_path)
    missing_parent = tmp_path / ".audit" / "missing"
    raw["auditOutput"] = str(missing_parent / "audit.md")

    with pytest.raises(
        plan_audit.AuditInputError, match="parent must already exist"
    ):
        plan_audit.audit(
            raw,
            workspace_root=tmp_path,
            collector_runner=lambda cwd: _collector(cwd),
        )


def test_output_boundary_refuses_audited_target(tmp_path: Path) -> None:
    """Verify audit output cannot be placed inside an audited plan tree."""
    raw, _, _ = _input(tmp_path)
    plan = tmp_path / ".audit" / "plan"
    _plan(plan, [_task()])
    raw["planWorkspace"] = str(plan)
    raw["auditOutput"] = str(plan / "inside.md")

    with pytest.raises(
        plan_audit.AuditInputError,
        match="outside every declared audited tree",
    ):
        plan_audit.audit(
            raw,
            workspace_root=tmp_path,
            collector_runner=lambda cwd: _collector(cwd),
        )


def test_normal_plan_writer_workspace_does_not_require_a_separate_brief(
    tmp_path: Path,
) -> None:
    """Verify a plan-writer workspace does not require a separate brief."""
    raw, plan, _ = _input(tmp_path)
    (plan / "PLAN.md").unlink()

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "PASS"
    assert not any(
        item.criterion == "PLAN-BRIEF" for item in result.checks[0].diagnostics
    )


def test_label_guidance_is_not_mistaken_for_an_unresolved_statement(
    tmp_path: Path,
) -> None:
    """Verify label-preservation guidance is not treated as an open question."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "## Technical Rationale\n"
            "The current plan needs independent evidence.",
            "## Technical Rationale\n"
            "The current plan needs independent evidence. "
            "Preserve `Assumption:`, `Evidence Gap:`, and "
            "`Open Question:` labels when present.",
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert not any(
        item.criterion == "LABEL-PRESERVATION"
        for item in result.checks[0].diagnostics
    )


def test_actual_unresolved_statement_must_be_preserved(tmp_path: Path) -> None:
    """Verify an actual unresolved statement must appear in task context."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "None.",
            "Open Question: Choose the release owner.",
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "FAIL"
    assert any(
        item.criterion == "LABEL-PRESERVATION"
        for item in result.checks[0].diagnostics
    )


def test_coupled_multi_action_task_passes_with_complete_coupling_evidence(
    tmp_path: Path,
) -> None:
    """Verify coupled actions pass with complete coupling evidence."""
    raw, plan, _ = _input(tmp_path)
    task = _task()
    task["purpose"] = "Create and validate one immutable audit report."
    task["expectedOutput"] = "One created and validated audit report."
    task["couplingRationale"] = {
        "rationale": "Validation is completion evidence for the one report.",
        "sharedResult": "One immutable audit report.",
        "verification": "The report passes its contract checks.",
    }
    _plan(plan, [task])

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[1].disposition == "PASS"


def test_separable_actions_fail_without_declared_anti_pattern_signal(
    tmp_path: Path,
) -> None:
    """Verify separable actions fail without a matching anti-pattern signal."""
    raw, plan, _ = _input(tmp_path)
    task = _task()
    task["purpose"] = "Analyze migration risk and implement the parser."
    task["expectedOutput"] = "A risk report and an updated parser module."
    task["filesToWrite"] = ["reports/risk.md", "src/parser.py"]
    task["antiPatternSignals"] = ["none"]
    _plan(plan, [task])

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[1].disposition == "FAIL"
    assert any(
        item.criterion == "SPLIT-TEST" for item in result.checks[1].diagnostics
    )


def test_dependency_glob_matches_concrete_predecessor_read(
    tmp_path: Path,
) -> None:
    """Verify a dependency glob covers a concrete predecessor read."""
    raw, plan, _ = _input(tmp_path)
    first = _task()
    first["taskId"] = "create-contract"
    first["filesToWrite"] = ["skills/task-contract/**"]
    second = _task()
    second["taskId"] = "consume-contract"
    second["filesToRead"].append("skills/task-contract/SKILL.md")
    second["dependencies"] = [
        {"taskId": "create-contract", "reason": "Consume the contract."}
    ]
    _plan(plan, [first, second])

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert not any(
        item.criterion == "PREDECESSOR-READ"
        for item in result.checks[1].diagnostics
    )


def test_standalone_cli_supplies_structural_validator_dependencies(
    tmp_path: Path,
) -> None:
    """Verify the standalone audit CLI resolves validator dependencies."""
    raw, _, _ = _input(tmp_path)
    process = subprocess.run(
        [
            sys.executable,
            str(MODULE_PATH),
            "--plan-workspace",
            raw["planWorkspace"],
            "--proposal-baseline",
            raw["proposalBaseline"]["root"],
            "--audit-output",
            raw["auditOutput"],
        ],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert process.returncode == 0, process.stderr
    payload = json.loads(process.stdout)
    assert payload["report"] == raw["auditOutput"]
    assert payload["overall"] in {"PASS", "CONDITIONAL PASS", "FAIL", "BLOCKED"}
    assert "No module named 'jsonschema'" not in Path(
        payload["report"]
    ).read_text(encoding="utf-8")


def test_blocking_evidence_gap_with_decision_ready_fails(
    tmp_path: Path,
) -> None:
    """Verify a blocking evidence gap fails a decision-ready proposal."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="")
        .replace("readiness: review-ready", "readiness: decision-ready")
        .replace(
            "None.",
            "Evidence Gap: Missing performance data blocks "
            "the architecture selection.",
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert any(
        item.criterion == "BLOCKING-RESEARCH"
        for item in result.checks[0].diagnostics
    )
    assert result.checks[0].disposition == "FAIL"


@pytest.mark.parametrize(
    "gap",
    [
        (
            "No direct reader study establishes that the revised prose "
            "improves comprehension or task success. This does not block "
            "the decision to align the bounded support artifacts, but it "
            "forbids such outcome claims."
        ),
        (
            "No representative sample is available. This gap is "
            "non-blocking for the policy decision; it blocks claims of "
            "improved operational outcomes."
        ),
        (
            "No external study is available. This does not block the "
            "decision; it blocks a measured improvement claim."
        ),
    ],
)
def test_non_blocking_evidence_gap_does_not_fail_decision_ready(
    tmp_path: Path, gap: str
) -> None:
    """Verify a non-blocking evidence gap does not fail the decision."""
    raw, plan, proposal = _input(tmp_path)
    label = f"Evidence Gap: {gap}"
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="")
        .replace("readiness: review-ready", "readiness: decision-ready")
        .replace("None.", label),
    )
    packet = json.loads((plan / "tasks.json").read_text(encoding="utf-8"))
    packet["tasks"][0]["context"] += f" Preserve {label}"
    _write(plan / "tasks.json", json.dumps(packet))

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "PASS"
    assert not any(
        item.criterion == "BLOCKING-RESEARCH"
        for item in result.checks[0].diagnostics
    )


def test_explicit_decision_blocker_overrides_non_blocking_claim(
    tmp_path: Path,
) -> None:
    """Verify an explicit decision blocker overrides a non-blocking label."""
    raw, plan, proposal = _input(tmp_path)
    label = (
        "Evidence Gap: This does not block outcome claims, but it blocks "
        "the architecture selection."
    )
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="")
        .replace("readiness: review-ready", "readiness: decision-ready")
        .replace("None.", label),
    )
    packet = json.loads((plan / "tasks.json").read_text(encoding="utf-8"))
    packet["tasks"][0]["context"] += f" Preserve {label}"
    _write(plan / "tasks.json", json.dumps(packet))

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "FAIL"
    assert any(
        item.criterion == "BLOCKING-RESEARCH"
        for item in result.checks[0].diagnostics
    )


def test_source_drift_declared_not_indexed_blocks_incomplete_baseline(
    tmp_path: Path,
) -> None:
    """Verify an unindexed declared source blocks an incomplete baseline."""
    raw, _, proposal = _input(tmp_path)
    _write(proposal / "analysis" / "missing-source.md", "# Missing source\n")
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "source-documents:\n  - analysis/source.md",
            "source-documents:\n  - analysis/source.md\n  "
            "- analysis/missing-source.md",
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        item.criterion == "BASELINE-COMPLETE"
        for item in result.checks[0].diagnostics
    )


# ---------------------------------------------------------------------------
# One-document monolithic proposal tests (migration completion coverage)
# ---------------------------------------------------------------------------


def test_valid_copied_snapshot_passes(tmp_path: Path) -> None:
    """A copied-snapshot with complete provenance and intact manifest passes."""
    raw, _, _ = _input(tmp_path, copied=True)
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.overall == "PASS"
    assert result.checks[0].disposition == "PASS"


def test_copied_manifest_missing_file_blocks_without_crashing(
    tmp_path: Path,
) -> None:
    """Verify a missing copied-manifest file blocks the audit safely."""
    raw, _, _ = _input(tmp_path, copied=True)
    raw["proposalBaseline"]["manifest"].append(
        {"path": "analysis/missing.md", "bytes": 1, "sha256": "0" * 64}
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.overall == "BLOCKED"
    assert result.checks[0].disposition == "BLOCKED"


def test_missing_recommendation_section_fails(tmp_path: Path) -> None:
    """A proposal without Recommendation fails compliance."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "## Recommendation\nAdopt a read-only plan audit.", ""
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        item.criterion == "BASELINE-COMPLETE"
        for item in result.checks[0].diagnostics
    )


def test_missing_implementation_details_section_blocked(tmp_path: Path) -> None:
    """A proposal without Implementation Details fails compliance."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "## Implementation Details\n"
            "Implement the audit report and collector provenance.",
            "",
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"


def test_missing_verification_criteria_section_blocked(tmp_path: Path) -> None:
    """A proposal without Verification Criteria fails compliance."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "## Verification Criteria\n"
            "The report exposes all three checks and stable findings.",
            "",
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"


def test_invalid_readiness_blocked(tmp_path: Path) -> None:
    """An unknown proposal readiness value fails compliance."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "readiness: review-ready", "readiness: invalid-state"
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        item.criterion == "BASELINE-COMPLETE"
        for item in result.checks[0].diagnostics
    )


def test_malformed_frontmatter_blocks_and_writes_a_report(
    tmp_path: Path,
) -> None:
    """Verify malformed proposal frontmatter blocks and writes a report."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "title: audit fixture", "title: [broken"
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.overall == "BLOCKED"
    assert result.report_path.is_file()
    assert result.checks[0].disposition == "BLOCKED"


def test_complex_example_accepts_ordered_optional_h3_toc_entries() -> None:
    """Verify the complex proposal example accepts ordered optional H3 links."""
    parsed = plan_audit._parse_proposal_md(
        ROOT
        / "skills"
        / "proposal"
        / "examples"
        / "complex-proposal"
        / "PROPOSAL.md"
    )

    assert parsed["valid"]


def test_missing_declared_source_file_blocked(tmp_path: Path) -> None:
    """A missing declared source file blocks proposal audit."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "source-documents:\n  - analysis/source.md",
            "source-documents:\n  - analysis/source.md\n  - analysis/absent.md",
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        "declared source is missing or not a regular file"
        in str(item.observed).lower()
        for item in result.checks[0].diagnostics
    )


def test_unsafe_path_in_source_documents_blocked(tmp_path: Path) -> None:
    """An unsafe source path blocks the proposal audit."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "source-documents:\n  - analysis/source.md",
            "source-documents:\n  - analysis/source.md\n  - ../../../unsafe.md",
        ),
    )
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        "declared source is unsafe" in str(item.observed).lower()
        for item in result.checks[0].diagnostics
    )


def test_task_atomicity_passes_with_one_document_baseline(
    tmp_path: Path,
) -> None:
    """Verify task atomicity against a one-document proposal."""
    raw, plan, proposal = _input(tmp_path)
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[1].disposition == "PASS"


def test_exact_skill_assignment_passes_with_one_document_baseline(
    tmp_path: Path,
) -> None:
    """Verify skill assignment against a one-document proposal."""
    raw, _, _ = _input(tmp_path)
    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )
    assert result.checks[2].disposition == "PASS"


def test_missing_decision_owner_blocks_incomplete_baseline(
    tmp_path: Path,
) -> None:
    """Verify a proposal without a decision owner blocks baseline review."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "decision-owner: test-engineer\n", ""
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        "decision-owner" in str(item.observed)
        for item in result.checks[0].diagnostics
    )


def test_duplicate_sources_identity_blocks_incomplete_baseline(
    tmp_path: Path,
) -> None:
    """Verify duplicate source identities block baseline validation."""
    raw, _, proposal = _input(tmp_path)
    _write(
        proposal / "PROPOSAL.md",
        PROPOSAL_BASE.format(drift="").replace(
            "- [Source](./analysis/source.md)",
            "- [Source](./analysis/source.md)\n"
            "- [Duplicate](./analysis/source.md)",
        ),
    )

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        "duplicate internal identities" in str(item.observed)
        for item in result.checks[0].diagnostics
    )


def test_missing_table_of_contents_blocks_incomplete_baseline(
    tmp_path: Path,
) -> None:
    """Verify a missing proposal table of contents blocks baseline review."""
    raw, _, proposal = _input(tmp_path)
    text = PROPOSAL_BASE.format(drift="")
    start = text.index("## Table of Contents")
    end = text.index("## Recommendation")
    _write(proposal / "PROPOSAL.md", text[:start] + text[end:])

    result = plan_audit.audit(
        raw,
        workspace_root=tmp_path,
        collector_runner=lambda cwd: _collector(cwd),
    )

    assert result.checks[0].disposition == "BLOCKED"
    assert any(
        "table of contents" in str(item.observed).lower()
        for item in result.checks[0].diagnostics
    )
