"""Tests for the deterministic read-only plan-audit verifier."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = ROOT / "skills" / "plan-audit" / "scripts" / "plan_audit.py"


def _load_module() -> Any:
    spec = importlib.util.spec_from_file_location("plan_audit", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["plan_audit"] = module
    spec.loader.exec_module(module)
    return module


PLAN_AUDIT = _load_module()


def _valid_proposal(
    *,
    readiness: str = "decision-ready",
    questions: str = (
        "- Assumption: None.\n- Evidence Gap: None.\n- Open Question: None."
    ),
    extra_h2: str = "",
) -> str:
    return (
        "---\n"
        'title: "Add Cache Store"\n'
        'slug: "add-cache-store"\n'
        'created: "1700000000000"\n'
        'created-at: "2026-12-14T18:00:00Z"\n'
        "status: accepted\n"
        f"readiness: {readiness}\n"
        "source-documents:\n"
        '  - "analysis/context.md"\n'
        "---\n\n"
        "# Add Cache Store\n\n"
        "## Table of Contents\n\n"
        "- [Recommendation](#recommendation)\n"
        "- [Technical Rationale](#technical-rationale)\n"
        "- [Questions](#questions)\n"
        "- [Options Considered](#options-considered)\n"
        "- [Implementation Details](#implementation-details)\n"
        "- [Verification Criteria](#verification-criteria)\n"
        "- [Sources](#sources)\n\n"
        "## Recommendation\n\nUse SQLite for local caching.\n\n"
        "## Technical Rationale\n\nZero external dependencies.\n\n"
        f"## Questions\n\n{questions}\n\n"
        f"{extra_h2}"
        "## Options Considered\n\n### SQLite\n\n"
        "- **Disposition:** Selected.\n\n"
        "## Implementation Details\n\n### `src/cache.py` — Cache Store\n\n"
        "- **Change:** Add CacheStore.\n\n"
        "## Verification Criteria\n\n- **Cache tests** — pytest passes.\n\n"
        "## Sources\n\n- [Context](./analysis/context.md)\n"
    )


def _valid_packet(
    *,
    skills: list[str] | None = None,
    second_task: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tasks: list[dict[str, Any]] = [
        {
            "taskId": "implement-cache",
            "purpose": "Implement SQLite CacheStore with unit tests.",
            "context": "Proposal-derived: use SQLite with zero external deps.",
            "contracts": ["CacheStore.get(key) -> str | None"],
            "filesToRead": ["analysis/context.md"],
            "filesToWrite": ["src/cache.py"],
            "skills": skills or ["generic-executor"],
            "executionInstructions": [
                {"step": 1, "action": "Create src/cache.py with CacheStore."}
            ],
            "verification": ["pytest tests/test_cache.py -q passes"],
            "expectedOutput": "Summary of CacheStore implementation.",
            "dependencies": [],
        }
    ]
    if second_task is not None:
        tasks.append(second_task)
    return {
        "summary": "Implement SQLite cache store per accepted proposal.",
        "slug": "add-cache-store",
        "planningContext": {
            "planningSkills": ["planning-pipeline-architecture"],
            "assumptions": [],
            "sharedContracts": ["CacheStore API in src/cache.py"],
        },
        "tasks": tasks,
    }


def _fake_collector(
    tmp_path: Path,
    *,
    ok: bool = True,
    extra: list[dict[str, Any]] | None = None,
) -> Any:
    skill_dir = tmp_path / "fake-skills"
    items: list[dict[str, Any]] = []
    defaults = [
        ("generic-executor", "operation"),
        ("task-contract", "documentation"),
        ("markdown-writing-guide", "documentation"),
    ]
    for name, sclass in defaults:
        path = skill_dir / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\nname: {name}\nclass: {sclass}\n---\n# {name}\n",
            encoding="utf-8",
        )
        items.append({"name": name, "class": sclass, "path": str(path)})
    if extra:
        items.extend(extra)

    def _runner(_cwd: Path) -> Any:
        if not ok:
            return PLAN_AUDIT.CollectorResult(
                ok=False,
                command=PLAN_AUDIT.COLLECTOR_COMMAND,
                items=[],
                digest="",
                stderr="collector boom",
            )
        return PLAN_AUDIT.CollectorResult(
            ok=True,
            command=PLAN_AUDIT.COLLECTOR_COMMAND,
            items=items,
            digest=PLAN_AUDIT._sha256_json(items),
        )

    return _runner


def _setup_workspace(
    tmp_path: Path,
    *,
    proposal_text: str | None = None,
    packet: dict[str, Any] | None = None,
    tasks_md: str | None = None,
    plan_source_override: str | None = None,
) -> tuple[Path, Path]:
    prop_dir = tmp_path / ".proposals" / "1700000000000-add-cache-store"
    (prop_dir / "analysis").mkdir(parents=True)
    (prop_dir / "analysis" / "context.md").write_text(
        "# Context\nOriginal source.\n", encoding="utf-8"
    )
    (prop_dir / "PROPOSAL.md").write_text(
        proposal_text if proposal_text is not None else _valid_proposal(),
        encoding="utf-8",
    )

    plan_dir = tmp_path / ".plans" / "1700000000001-add-cache-store"
    (plan_dir / "analysis").mkdir(parents=True)
    (plan_dir / "analysis" / "context.md").write_text(
        plan_source_override
        if plan_source_override is not None
        else "# Context\nOriginal source.\n",
        encoding="utf-8",
    )
    pkt = packet if packet is not None else _valid_packet()
    (plan_dir / "tasks.json").write_text(
        json.dumps(pkt, indent=2), encoding="utf-8"
    )
    default_md = "\n".join(
        f"## Task {i + 1} — {t['taskId']}\n\nPurpose: {t['purpose']}\n"
        for i, t in enumerate(pkt.get("tasks", []))
    )
    (plan_dir / "tasks.md").write_text(
        tasks_md if tasks_md is not None else default_md, encoding="utf-8"
    )
    return plan_dir, prop_dir


def test_clean_proposal_and_plan_pass_and_auto_create_audit_dir(
    tmp_path: Path,
) -> None:
    """Pass without decision-owner, auto-create .audit/, and stay read-only."""
    plan_dir, prop_dir = _setup_workspace(tmp_path)
    out_path = tmp_path / ".audit" / "cache-audit.md"

    result = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        output_path=out_path,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path),
        write_report=True,
    )

    assert result.overall == "PASS"
    assert out_path.is_file()
    report = out_path.read_text(encoding="utf-8")
    assert "## Overall Disposition" in report
    assert "**PASS**" in report
    assert result.proposal_metadata["readiness"] == "decision-ready"

    with pytest.raises(PLAN_AUDIT.AuditInputError, match="already exists"):
        PLAN_AUDIT.audit(
            plan_dir=plan_dir,
            proposal_dir=prop_dir,
            output_path=out_path,
            workspace_root=tmp_path,
            collector_runner=_fake_collector(tmp_path),
            write_report=True,
        )


def test_output_boundary_rejects_paths_outside_audit_dir(
    tmp_path: Path,
) -> None:
    """Reject output paths outside repository-root .audit/."""
    plan_dir, prop_dir = _setup_workspace(tmp_path)
    outside = tmp_path / "report.md"

    with pytest.raises(PLAN_AUDIT.AuditInputError, match="must resolve under"):
        PLAN_AUDIT.audit(
            plan_dir=plan_dir,
            proposal_dir=prop_dir,
            output_path=outside,
            workspace_root=tmp_path,
            collector_runner=_fake_collector(tmp_path),
            write_report=True,
        )


@pytest.mark.parametrize(
    ("gap_text", "expected_overall"),
    [
        (
            "- Evidence Gap: Missing benchmark blocks decision readiness.",
            "FAIL",
        ),
        (
            "- Evidence Gap: No external study exists; this gap is "
            "non-blocking for the decision.",
            "PASS",
        ),
        (
            "- Evidence Gap: No external study exists; this does not block "
            "the decision.",
            "PASS",
        ),
    ],
)
def test_readiness_conflict_with_evidence_gaps(
    tmp_path: Path,
    gap_text: str,
    expected_overall: str,
) -> None:
    """Fail decision-ready proposals only on blocking evidence gaps."""
    plan_dir, prop_dir = _setup_workspace(
        tmp_path,
        proposal_text=_valid_proposal(
            readiness="decision-ready", questions=gap_text
        ),
    )

    result = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path),
    )
    assert result.overall == expected_overall


def test_source_drift_between_proposal_and_plan_fails(tmp_path: Path) -> None:
    """Detect byte-for-byte source drift between proposal and plan."""
    plan_dir, prop_dir = _setup_workspace(
        tmp_path, plan_source_override="# Context\nTampered copy.\n"
    )

    result = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path),
    )
    assert result.overall == "FAIL"
    criteria = {d.criterion for d in result.checks[0].diagnostics}
    assert "SOURCE-DRIFT" in criteria


def test_dependency_cycle_and_tasks_md_drift_fail(tmp_path: Path) -> None:
    """Detect dependency cycles and tasks.md order/content drift."""
    packet = _valid_packet(
        second_task={
            "taskId": "wire-cli",
            "purpose": "Wire CacheStore into CLI.",
            "context": "Proposal-derived: expose --no-cache flag.",
            "contracts": ["--no-cache flag"],
            "filesToRead": ["src/cache.py"],
            "filesToWrite": ["src/cli.py"],
            "skills": ["generic-executor"],
            "executionInstructions": [{"step": 1, "action": "Edit src/cli.py"}],
            "verification": ["pytest tests/test_cli.py -q passes"],
            "expectedOutput": "CLI diff summary.",
            "dependencies": [
                {"taskId": "implement-cache", "handoff": "CacheStore"}
            ],
        }
    )
    packet["tasks"][0]["dependencies"] = [
        {"taskId": "wire-cli", "handoff": "cycle"}
    ]
    plan_dir, prop_dir = _setup_workspace(
        tmp_path,
        packet=packet,
        tasks_md="## Task 1 — wire-cli\n\n## Task 2 — implement-cache\n",
    )

    result = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path),
    )
    assert result.overall == "FAIL"
    criteria = {d.criterion for d in result.checks[1].diagnostics}
    assert "DEPENDENCY-CYCLE" in criteria
    assert "TASKS-MD-ORDER" in criteria


def test_skill_composition_and_collector_failure_checks(
    tmp_path: Path,
) -> None:
    """Fail on wrong operation count and block when fresh collector fails."""
    plan_dir, prop_dir = _setup_workspace(
        tmp_path,
        packet=_valid_packet(skills=["task-contract"]),
    )

    bad_comp = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path),
    )
    assert bad_comp.overall == "FAIL"
    assert any(
        d.criterion == "SKILL-COMPOSITION"
        for d in bad_comp.checks[2].diagnostics
    )

    blocked = PLAN_AUDIT.audit(
        plan_dir=plan_dir,
        proposal_dir=prop_dir,
        workspace_root=tmp_path,
        collector_runner=_fake_collector(tmp_path, ok=False),
    )
    assert blocked.overall == "BLOCKED"
    assert any(
        d.criterion == "COLLECTOR-FAILED" for d in blocked.checks[2].diagnostics
    )


def test_cli_json_mode_returns_zero_on_valid_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify CLI --json prints structured JSON and exits 0 on PASS."""
    plan_dir, prop_dir = _setup_workspace(tmp_path)
    monkeypatch.setattr(PLAN_AUDIT, "_run_collector", _fake_collector(tmp_path))

    code = PLAN_AUDIT.main(
        [
            "--plan-dir",
            str(plan_dir),
            "--proposal-dir",
            str(prop_dir),
            "--workspace-root",
            str(tmp_path),
            "--json",
        ]
    )

    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["overall"] == "PASS"
    assert not (tmp_path / ".audit").exists()
