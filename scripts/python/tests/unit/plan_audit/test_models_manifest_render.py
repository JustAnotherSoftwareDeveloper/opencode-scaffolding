"""Unit tests for plan_audit models, manifest hashing, drift checks, and rendering."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from lib.fs import FileReadError
from lib.plan_audit import (
    AuditDiagnostic,
    AuditInputError,
    AuditIOError,
    AuditResult,
    AuditStatus,
    CheckFamily,
    CheckResult,
    FindingStatus,
    ManifestEntry,
    build_tree_manifest,
    check_snapshot_drift,
    combine_manifests,
    make_diagnostic,
    render_audit_markdown,
    rollup_status,
    serialize_audit_result,
    sha256_bytes,
    sha256_json,
    write_audit_report,
)
from lib.plan_audit import manifest as manifest_mod

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def test_sha256_helpers_are_deterministic() -> None:
    digest_a = sha256_bytes(b"hello")
    digest_b = sha256_bytes(b"hello")
    assert digest_a == digest_b
    assert len(digest_a) == 64

    assert sha256_json({"b": 2, "a": 1}) == sha256_json({"a": 1, "b": 2})


def test_manifest_entry_diagnostic_and_result_serialization() -> None:
    entry = ManifestEntry(label="plan", path="tasks.json", bytes=12, sha256="ab" * 32)
    assert entry.to_dict() == {
        "label": "plan",
        "path": "tasks.json",
        "bytes": 12,
        "sha256": "ab" * 32,
    }

    diag = make_diagnostic(
        CheckFamily.TASK_STRUCTURE,
        FindingStatus.WARNING,
        "CRIT",
        "tasks.json",
        "expected",
        "observed",
        "impact",
    )
    assert diag.finding_id.startswith("TS-CRIT-")
    assert diag.to_dict()["status"] == "WARNING"

    check = CheckResult(
        name="Tasks",
        status=AuditStatus.CONDITIONAL_PASS,
        diagnostics=(diag,),
    )
    assert check.to_dict()["status"] == "CONDITIONAL PASS"

    result = AuditResult(
        audit_id="audit-123",
        timestamp="2026-12-30T00:00:00Z",
        plan_dir="/plan",
        proposal_dir="/proposal",
        output_path="/audit/report.md",
        overall=AuditStatus.CONDITIONAL_PASS,
        proposal_metadata={"status": "draft", "source-documents": ("a.md",)},
        checks=(check,),
        integrity=(diag,),
        manifest=(entry,),
        collector_digest="cc" * 32,
        collector_count=1,
        evidence_gaps=("gap 1",),
        report_markdown="# report\n",
    )
    wire = result.to_dict()
    assert wire == serialize_audit_result(result)
    assert wire["proposal_metadata"] == {
        "status": "draft",
        "source-documents": ["a.md"],
    }
    assert wire["evidence_gaps"] == ["gap 1"]

    # Passing an already-frozen MappingProxyType hits the false branch of __post_init__.
    cloned = AuditResult(
        audit_id="audit-124",
        timestamp="2026-12-30T00:00:00Z",
        plan_dir="/plan",
        proposal_dir="/proposal",
        output_path=None,
        overall=AuditStatus.PASS,
        proposal_metadata=result.proposal_metadata,
    )
    assert cloned.proposal_metadata["status"] == "draft"


def test_rollup_status_precedence() -> None:
    assert rollup_status([]) is AuditStatus.PASS
    assert rollup_status([FindingStatus.PASS]) is AuditStatus.PASS
    assert rollup_status([FindingStatus.WARNING]) is AuditStatus.CONDITIONAL_PASS
    assert (
        rollup_status([FindingStatus.WARNING, FindingStatus.FAIL]) is AuditStatus.FAIL
    )
    assert (
        rollup_status([FindingStatus.FAIL, FindingStatus.BLOCKED])
        is AuditStatus.BLOCKED
    )
    assert rollup_status(["UNKNOWN", FindingStatus.WARNING]) is (
        AuditStatus.CONDITIONAL_PASS
    )


def test_build_combine_and_drift_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan_dir = tmp_path / "plan"
    sub = plan_dir / "nested"
    sub.mkdir(parents=True)
    (plan_dir / "b.bin").write_bytes(b"\xff\xfe\x00")
    (sub / "a.txt").write_text("alpha", encoding="utf-8")
    (plan_dir / "link.txt").symlink_to(sub / "a.txt")

    plan_manifest = build_tree_manifest(plan_dir, "plan")
    assert [entry.path for entry in plan_manifest] == ["b.bin", "nested/a.txt"]

    prop_dir = tmp_path / "proposal"
    prop_dir.mkdir()
    (prop_dir / "PROPOSAL.md").write_text("# P\n", encoding="utf-8")
    prop_manifest = build_tree_manifest(prop_dir, "proposal")

    combined = combine_manifests(plan_manifest, prop_manifest)
    assert [(e.label, e.path) for e in combined] == [
        ("plan", "b.bin"),
        ("plan", "nested/a.txt"),
        ("proposal", "PROPOSAL.md"),
    ]
    assert check_snapshot_drift(combined, combined) == ()

    (sub / "a.txt").write_text("mutated", encoding="utf-8")
    after = combine_manifests(build_tree_manifest(plan_dir, "plan"), prop_manifest)
    drift = check_snapshot_drift(combined, after)
    assert len(drift) == 1
    assert drift[0].criterion == "INPUT-DRIFT"
    assert drift[0].status == FindingStatus.BLOCKED

    def _boom(path: Path) -> str:
        raise FileReadError(path, "denied")

    monkeypatch.setattr(manifest_mod, "sha256_file", _boom)
    with pytest.raises(AuditIOError, match="failed to hash snapshot file"):
        build_tree_manifest(prop_dir, "proposal")


def test_render_and_write_audit_report(tmp_path: Path) -> None:
    clean_check = CheckResult(name="Proposal", status=AuditStatus.PASS)
    clean_result = AuditResult(
        audit_id="audit-clean",
        timestamp="2026-12-30T00:00:00Z",
        plan_dir="/p",
        proposal_dir="/prop",
        output_path=None,
        overall=AuditStatus.PASS,
        checks=(clean_check,),
    )
    clean_md = render_audit_markdown(clean_result)
    assert "No deterministic violations found." in clean_md
    assert "unavailable" in clean_md
    assert "## Remediation Handoff\n\n- None.\n" in clean_md

    fail_diag = AuditDiagnostic(
        finding_id="TS-FAIL-12345678",
        family=CheckFamily.TASK_STRUCTURE,
        status=FindingStatus.FAIL,
        criterion="FAIL",
        location="tasks.json",
        expected="ok",
        observed="bad",
        impact="broken",
    )
    pass_diag = AuditDiagnostic(
        finding_id="TS-PASS-12345678",
        family=CheckFamily.TASK_STRUCTURE,
        status=FindingStatus.PASS,
        criterion="OK",
        location="tasks.json",
        expected="ok",
        observed="ok",
        impact="none",
    )
    failing_result = AuditResult(
        audit_id="audit-fail",
        timestamp="2026-12-30T00:00:00Z",
        plan_dir="/p",
        proposal_dir="/prop",
        output_path="/a/r.md",
        overall=AuditStatus.FAIL,
        checks=(
            CheckResult(
                name="Tasks",
                status=AuditStatus.FAIL,
                diagnostics=(fail_diag, pass_diag),
            ),
        ),
        collector_digest="dd" * 32,
        collector_count=2,
        evidence_gaps=("Need benchmark",),
    )
    failing_md = render_audit_markdown(failing_result)
    assert "TS-FAIL-12345678" in failing_md
    assert "- Need benchmark" in failing_md
    assert "`TS-FAIL-12345678` -> `plan-writer`" in failing_md
    assert "`TS-PASS-12345678` -> `plan-writer`" not in failing_md

    report_path = tmp_path / "reports" / "audit.md"
    write_audit_report(report_path, clean_md)
    assert report_path.read_text(encoding="utf-8") == clean_md

    with pytest.raises(AuditInputError, match="audit output already exists"):
        write_audit_report(report_path, clean_md)

    too_long = tmp_path / ("a" * 300)
    with pytest.raises(AuditIOError, match="failed to write audit report"):
        write_audit_report(too_long, clean_md)
