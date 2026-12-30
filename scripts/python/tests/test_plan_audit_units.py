"""Unit tests for lib.plan_audit capability modules and cli.plan_audit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from cli import plan_audit as plan_audit_cli
from lib.plan_audit import (
    COLLECTOR_COMMAND,
    AuditInputError,
    CollectorResult,
    audit_plan,
    bounded_path_matches,
    build_tree_manifest,
    check_proposal,
    check_skills,
    check_snapshot_drift,
    check_tasks,
    combine_manifests,
    parse_frontmatter,
    render_audit_markdown,
    run_fresh_collector,
    write_audit_report,
)
from lib.plan_audit import runner as runner_mod
from lib.shared.files import sha256_json

pytestmark = pytest.mark.unit


def _proposal_text(
    *,
    readiness: str = "decision-ready",
    questions: str = "- Evidence Gap: None.",
    extra_h2: str = "",
    sources: str = "- [Context](./analysis/context.md)",
) -> str:
    return (
        "---\n"
        'title: "Add Cache"\n'
        'slug: "add-cache"\n'
        'created: "1700000000000"\n'
        'created-at: "2026-12-15T10:00:00Z"\n'
        "status: accepted\n"
        f"readiness: {readiness}\n"
        "source-documents:\n"
        '  - "analysis/context.md"\n'
        "---\n\n"
        "# Add Cache\n\n"
        "## Table of Contents\n\n"
        "```md\n## Ignored Fenced H2\n```\n\n"
        "## Recommendation\n\nUse SQLite.\n\n"
        "## Technical Rationale\n\nSimple.\n\n"
        f"## Questions\n\n{questions}\n\n"
        f"{extra_h2}"
        "## Options Considered\n\n### SQLite\n\nSelected.\n\n"
        "## Implementation Details\n\nAdd cache.\n\n"
        "## Verification Criteria\n\npytest passes.\n\n"
        f"## Sources\n\n{sources}\n"
    )


def _packet(
    tasks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "summary": "Implement cache.",
        "slug": "add-cache",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": [],
            "sharedContracts": ["Cache API"],
        },
        "tasks": tasks
        if tasks is not None
        else [
            {
                "taskId": "task-1",
                "purpose": "Build cache.",
                "context": "Use SQLite.",
                "contracts": ["Cache.get"],
                "filesToRead": ["analysis/context.md"],
                "filesToWrite": ["src/cache.py"],
                "skills": ["generic-executor"],
                "executionInstructions": [{"step": 1, "action": "Write code"}],
                "verification": ["pytest -q"],
                "expectedOutput": "Summary.",
                "dependencies": [],
            }
        ],
    }


def _collector_with_skills(
    tmp_path: Path, entries: list[tuple[str, str]] | None = None
) -> CollectorResult:
    items: list[dict[str, Any]] = []
    for name, sclass in entries or [
        ("generic-executor", "operation"),
        ("task-contract", "documentation"),
    ]:
        skill_md = tmp_path / "skills" / name / "SKILL.md"
        skill_md.parent.mkdir(parents=True, exist_ok=True)
        skill_md.write_text(
            f"---\nname: {name}\nclass: {sclass}\n---\n# {name}\n",
            encoding="utf-8",
        )
        items.append({"name": name, "class": sclass, "path": str(skill_md)})
    return CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=items,
        digest=sha256_json(items),
    )


def test_manifest_and_drift_detection(tmp_path: Path) -> None:
    """Hash regular files deterministically and flag snapshot drift."""
    pdir = tmp_path / "plan"
    pdir.mkdir()
    (pdir / "a.txt").write_text("v1", encoding="utf-8")
    before = combine_manifests(build_tree_manifest(pdir, "plan"), [])
    assert check_snapshot_drift(before, before) == []

    (pdir / "a.txt").write_text("v2", encoding="utf-8")
    after = combine_manifests(build_tree_manifest(pdir, "plan"), [])
    drift = check_snapshot_drift(before, after)
    assert len(drift) == 1
    assert drift[0].criterion == "INPUT-DRIFT"
    assert drift[0].status == "BLOCKED"


def test_proposal_checks_cover_all_defect_classes(tmp_path: Path) -> None:
    """Detect missing/bad proposal, H2 defects, sources, drift, and gaps."""
    assert parse_frontmatter("no fence")[1] is not None
    assert parse_frontmatter("---\nno close\n")[1] is not None
    assert parse_frontmatter("---\n[broken\n---\n")[1] is not None
    assert parse_frontmatter("---\n- list\n---\n")[1] is not None

    # Missing PROPOSAL.md -> BLOCKED
    empty_prop = tmp_path / "empty-prop"
    empty_prop.mkdir()
    res_missing, _, _ = check_proposal(empty_prop, [], [])
    assert res_missing.status == "BLOCKED"

    # Bad frontmatter + invalid readiness + duplicate/out-of-order H2 + bad srcs
    prop = tmp_path / "bad-prop"
    prop.mkdir()
    (prop / "PROPOSAL.md").write_text("plain text\n", encoding="utf-8")
    res_bad_fm, _, _ = check_proposal(
        prop, [], build_tree_manifest(prop, "proposal")
    )
    criteria = {d.criterion for d in res_bad_fm.diagnostics}
    assert {"FRONTMATTER-INVALID", "FRONTMATTER-MISSING", "H2-MISSING"} <= (
        criteria
    )

    # Order violations, optional H2 placement, duplicate H2, unsafe/missing src
    bad_order = (
        "---\n"
        'title: "T"\nslug: "s"\ncreated: "1"\ncreated-at: "2026"\n'
        "status: draft\nreadiness: bogus\n"
        "source-documents:\n  - '../escape.md'\n  - 'missing.md'\n  - 123\n"
        "---\n\n"
        "## Sources\n\n"
        "- [External](https://example.com)\n"
        "- [Anchor](#top)\n"
        "- [Undeclared](./extra.md)\n\n"
        "## Table of Contents\n\n"
        "## Recommendation\n\n"
        "## Recommendation\n\n"
        "## Technical Rationale\n\n"
        "## Questions\n\n"
        "- Evidence Gap: \n"
        "- Evidence Gap: Missing benchmark.\n"
        "- Evidence Gap: Non-blocking detail.\n\n"
        "## Options Considered\n\n"
        "## Implementation Details\n\n"
        "## Verification Criteria\n\n"
        "## Stranded Optional\n"
    )
    (prop / "PROPOSAL.md").write_text(bad_order, encoding="utf-8")
    res_ord, _, gaps = check_proposal(
        prop, [], build_tree_manifest(prop, "proposal")
    )
    ord_criteria = {d.criterion for d in res_ord.diagnostics}
    assert {
        "READINESS-INVALID",
        "DUPLICATE-H2",
        "H2-ORDER",
        "OPTIONAL-H2-ORDER",
        "SOURCE-PATH-UNSAFE",
        "SOURCE-FILE-MISSING",
        "SOURCE-MANIFEST-MISMATCH",
        "SOURCE-UNDECLARED",
    } <= ord_criteria
    assert gaps == ["Missing benchmark."]

    # Source drift both by exact path and by basename copy, plus readiness clash
    prop2 = tmp_path / "prop2"
    (prop2 / "analysis").mkdir(parents=True)
    (prop2 / "analysis" / "context.md").write_text("orig\n", encoding="utf-8")
    (prop2 / "PROPOSAL.md").write_text(
        _proposal_text(
            readiness="decision-ready",
            questions="- Evidence Gap: Missing proof.",
        ),
        encoding="utf-8",
    )
    plan2 = tmp_path / "plan2"
    plan2.mkdir()
    (plan2 / "PROPOSAL.md").write_text("tampered\n", encoding="utf-8")
    (plan2 / "context.md").write_text("tampered copy\n", encoding="utf-8")
    res_drift, _, _ = check_proposal(
        prop2,
        build_tree_manifest(plan2, "plan"),
        build_tree_manifest(prop2, "proposal"),
    )
    drift_criteria = {d.criterion for d in res_drift.diagnostics}
    assert {"READINESS-CONFLICT", "SOURCE-DRIFT"} <= drift_criteria


def test_task_checks_and_path_matching(tmp_path: Path) -> None:
    """Verify tasks.json missing/malformed/schema/DAG/reads and tasks.md."""
    assert bounded_path_matches("", "a.py") is False
    assert bounded_path_matches("src/**", "src/a/b.py") is True
    assert bounded_path_matches("src/*.py", "src/a.py") is True
    assert bounded_path_matches("src/a.py", "src/a.py") is True

    empty = tmp_path / "empty"
    empty.mkdir()
    res_missing, pkt = check_tasks(empty)
    assert res_missing.status == "BLOCKED" and pkt is None

    bad_json = tmp_path / "bad-json"
    bad_json.mkdir()
    (bad_json / "tasks.json").write_text("{broken", encoding="utf-8")
    res_parse, pkt = check_tasks(bad_json)
    assert res_parse.status == "FAIL" and pkt is None

    # Schema violation, duplicate IDs, bad dep, cycle, missing predecessor read,
    # tasks.md missing ID, out-of-order ID, purpose drift, non-mapping task
    complex_dir = tmp_path / "complex"
    complex_dir.mkdir()
    t1 = _packet()["tasks"][0]
    t2 = {
        **t1,
        "taskId": "task-2",
        "purpose": "Second purpose.",
        "filesToRead": ["other.md"],
        "dependencies": [
            {"taskId": "task-1", "handoff": "cache"},
            {"taskId": "ghost", "handoff": "bad"},
        ],
    }
    t3 = {
        **t1,
        "taskId": "task-1",
        "purpose": "Dup purpose.",
        "dependencies": [{"taskId": "task-2", "handoff": "cycle"}],
    }
    packet = _packet(tasks=[t1, t2, t3, "not-a-dict"])  # type: ignore[list-item]
    (complex_dir / "tasks.json").write_text(
        json.dumps(packet), encoding="utf-8"
    )
    (complex_dir / "tasks.md").write_text(
        "## task-2\n## task-1\n", encoding="utf-8"
    )
    res_complex, _ = check_tasks(complex_dir)
    criteria = {d.criterion for d in res_complex.diagnostics}
    assert {
        "SCHEMA-VIOLATION",
        "DUPLICATE-TASK-ID",
        "INVALID-DEPENDENCY",
        "PREDECESSOR-READ-MISSING",
        "DEPENDENCY-CYCLE",
        "TASKS-MD-ORDER",
        "TASKS-MD-PURPOSE-DRIFT",
    } <= criteria

    # Missing taskId in tasks.md and absent tasks.md
    drift_dir = tmp_path / "md-drift"
    drift_dir.mkdir()
    (drift_dir / "tasks.json").write_text(
        json.dumps(_packet()), encoding="utf-8"
    )
    res_no_md, _ = check_tasks(drift_dir)
    assert res_no_md.status == "PASS"
    (drift_dir / "tasks.md").write_text("# Empty\n", encoding="utf-8")
    res_md, _ = check_tasks(drift_dir)
    assert any(d.criterion == "TASKS-MD-DRIFT" for d in res_md.diagnostics)


def test_skill_checks_and_in_process_collector(tmp_path: Path) -> None:
    """Cover collector failure, missing packet, cardinality, mismatch, class."""
    failed_col = CollectorResult(False, COLLECTOR_COMMAND, [], "", "boom")
    assert check_skills(_packet(), failed_col).status == "BLOCKED"
    ok_col = _collector_with_skills(tmp_path)
    assert check_skills(None, ok_col).status == "BLOCKED"

    # Non-mapping task, bad cardinality, missing skill, missing path, metadata
    # mismatch, invalid class, bad composition
    bad_md = tmp_path / "skills" / "bad-meta" / "SKILL.md"
    bad_md.parent.mkdir(parents=True)
    bad_md.write_text("---\nname: wrong\nclass: operation\n---\n")
    weird_col = CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=[
            {"name": "absent-path", "class": "operation", "path": "/no/file"},
            {"name": "bad-meta", "class": "operation", "path": str(bad_md)},
            {
                "name": "inline-skill",
                "class": "inline",
                "path": str(
                    tmp_path / "skills" / "generic-executor" / "SKILL.md"
                ),
            },
            {
                "name": "task-contract",
                "class": "documentation",
                "path": str(tmp_path / "skills" / "task-contract" / "SKILL.md"),
            },
        ],
        digest="abc",
    )
    pkt = _packet(
        tasks=[
            "skip-non-mapping",  # type: ignore[list-item]
            {"skills": []},
            {"skills": ["unknown", "absent-path", "bad-meta"]},
            {"skills": ["inline-skill", "task-contract"]},
        ]
    )
    res = check_skills(pkt, weird_col)
    criteria = {d.criterion for d in res.diagnostics}
    assert {
        "SKILL-CARDINALITY",
        "SKILL-NOT-FOUND",
        "SKILL-PATH-MISSING",
        "SKILL-METADATA-MISMATCH",
        "SKILL-CLASS-INVALID",
        "SKILL-COMPOSITION",
    } <= criteria

    # Verify 1 operation + 3 documentation skills passes, while 5 skills fails
    full_col = _collector_with_skills(
        tmp_path,
        entries=[
            ("generic-executor", "operation"),
            ("doc-one", "documentation"),
            ("doc-two", "documentation"),
            ("doc-three", "documentation"),
            ("doc-four", "documentation"),
        ],
    )
    ok_four = _packet(
        tasks=[
            {
                "skills": [
                    "generic-executor",
                    "doc-one",
                    "doc-two",
                    "doc-three",
                ]
            }
        ]
    )
    assert check_skills(ok_four, full_col).status == "PASS"

    too_many = _packet(
        tasks=[
            {
                "skills": [
                    "generic-executor",
                    "doc-one",
                    "doc-two",
                    "doc-three",
                    "doc-four",
                ]
            }
        ]
    )
    too_many_res = check_skills(too_many, full_col)
    assert too_many_res.status == "FAIL"
    assert any(
        d.criterion == "SKILL-CARDINALITY" for d in too_many_res.diagnostics
    )

    # Real in-process run_fresh_collector success & failure
    proj = tmp_path / "real-proj"
    skill_md = proj / ".opencode" / "skills" / "demo-op" / "SKILL.md"
    skill_md.parent.mkdir(parents=True)
    skill_md.write_text(
        "---\nname: demo-op\ndescription: Demo.\nselection:\n  role: owner\n"
        "  tags:\n    actions: [run]\nclass: operation\n---\n# Demo\n",
        encoding="utf-8",
    )
    live = run_fresh_collector(
        proj,
        config_dir=tmp_path / "empty-cfg",
        home_dir=tmp_path / "empty-home",
        system_dir=tmp_path / "empty-sys",
    )
    assert live.ok is True
    assert [i["id"] for i in live.items] == ["demo-op"]

    bad_proj = tmp_path / "bad-proj"
    bad_skill = bad_proj / ".opencode" / "skills" / "broken" / "SKILL.md"
    bad_skill.parent.mkdir(parents=True)
    bad_skill.write_text("---\nname: [broken\n---\n", encoding="utf-8")
    live_fail = run_fresh_collector(
        bad_proj,
        config_dir=tmp_path / "empty-cfg",
        home_dir=tmp_path / "empty-home",
        system_dir=tmp_path / "empty-sys",
    )
    assert live_fail.ok is False


def test_audit_plan_runner_render_and_cli_callback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise runner boundaries, report rendering, and CLI callback paths."""
    prop = tmp_path / ".proposals" / "p1"
    (prop / "analysis").mkdir(parents=True)
    (prop / "analysis" / "context.md").write_text("# Ctx\n", encoding="utf-8")
    (prop / "PROPOSAL.md").write_text(_proposal_text(), encoding="utf-8")

    plan = tmp_path / ".plans" / "p1"
    (plan / "analysis").mkdir(parents=True)
    (plan / "analysis" / "context.md").write_text("# Ctx\n", encoding="utf-8")
    (plan / "tasks.json").write_text(json.dumps(_packet()), encoding="utf-8")
    (plan / "tasks.md").write_text(
        "## task-1\nPurpose: Build cache.\n", encoding="utf-8"
    )
    col = _collector_with_skills(tmp_path)

    # Missing plan or proposal dir
    with pytest.raises(AuditInputError, match="plan directory"):
        audit_plan(
            plan_dir=tmp_path / "missing",
            proposal_dir=prop,
            workspace_root=tmp_path,
        )
    with pytest.raises(AuditInputError, match="proposal directory"):
        audit_plan(
            plan_dir=plan,
            proposal_dir=tmp_path / "missing",
            workspace_root=tmp_path,
        )

    # Output outside .audit/ and inside audited tree
    with pytest.raises(AuditInputError, match="must resolve under"):
        audit_plan(
            plan_dir=plan,
            proposal_dir=prop,
            output_path=tmp_path / "out.md",
            workspace_root=tmp_path,
        )
    nested_plan = tmp_path / ".audit" / "nested-plan"
    nested_plan.mkdir(parents=True)
    with pytest.raises(AuditInputError, match="cannot lie inside"):
        audit_plan(
            plan_dir=nested_plan,
            proposal_dir=prop,
            output_path=nested_plan / "report.md",
            workspace_root=tmp_path,
        )

    # Auto-named report write + duplicate write_audit_report guard
    res = audit_plan(
        plan_dir=plan,
        proposal_dir=prop,
        workspace_root=tmp_path,
        collector_runner=lambda _: col,
        write_report=True,
    )
    assert res.overall == "PASS"
    assert res.output_path is not None
    assert Path(res.output_path).is_file()
    with pytest.raises(AuditInputError, match="already exists"):
        audit_plan(
            plan_dir=plan,
            proposal_dir=prop,
            output_path=Path(res.output_path),
            workspace_root=tmp_path,
            collector_runner=lambda _: col,
            write_report=True,
        )
    with pytest.raises(AuditInputError, match="already exists"):
        write_audit_report(Path(res.output_path), "dup")

    # Render markdown with findings + evidence gaps
    (prop / "PROPOSAL.md").write_text(
        _proposal_text(questions="- Evidence Gap: Missing benchmark."),
        encoding="utf-8",
    )
    fail_res = audit_plan(
        plan_dir=plan,
        proposal_dir=prop,
        workspace_root=tmp_path,
        collector_runner=lambda _: col,
    )
    md = render_audit_markdown(fail_res)
    assert "Missing benchmark." in md
    assert "plan-writer" in md

    # Direct CLI callback coverage (PASS report, JSON, FAIL=1, BLOCKED=2, err=2)
    assert plan_audit_cli.main.callback is not None
    monkeypatch.setattr(runner_mod, "run_fresh_collector", lambda _r: col)

    with pytest.raises(SystemExit) as exc:
        plan_audit_cli.main.callback(
            plan_dir=tmp_path / "absent",
            proposal_dir=prop,
            output_path=None,
            workspace_root=tmp_path,
            json_output=True,
        )
    assert exc.value.code == 2

    with pytest.raises(SystemExit) as exc:
        plan_audit_cli.main.callback(
            plan_dir=plan,
            proposal_dir=prop,
            output_path=None,
            workspace_root=tmp_path,
            json_output=True,
        )
    assert exc.value.code == 1
    assert json.loads(capsys.readouterr().out)["overall"] == "FAIL"

    # Reset proposal to clean and verify PASS (0) + report path stdout
    (prop / "PROPOSAL.md").write_text(_proposal_text(), encoding="utf-8")
    plan_audit_cli.main.callback(
        plan_dir=plan,
        proposal_dir=prop,
        output_path=Path(".audit/direct-pass.md"),
        workspace_root=tmp_path,
        json_output=False,
    )
    assert "direct-pass.md" in capsys.readouterr().out

    # Blocked collector -> exit 2
    monkeypatch.setattr(
        runner_mod,
        "run_fresh_collector",
        lambda _r: CollectorResult(False, COLLECTOR_COMMAND, [], "", "err"),
    )
    with pytest.raises(SystemExit) as exc:
        plan_audit_cli.main.callback(
            plan_dir=plan,
            proposal_dir=prop,
            output_path=None,
            workspace_root=tmp_path,
            json_output=True,
        )
    assert exc.value.code == 2
