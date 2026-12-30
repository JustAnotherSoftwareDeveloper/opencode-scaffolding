"""Unit tests for plan_audit proposal structure and source-drift checks."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from lib.fs import FileReadError
from lib.plan_audit import (
    AuditStatus,
    ManifestEntry,
    build_tree_manifest,
    check_proposal,
    check_proposal_headings,
    check_proposal_sources,
    extract_blocking_evidence_gaps,
    extract_internal_links,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _valid_proposal_text(
    *,
    readiness: str = "decision-ready",
    questions_body: str = "- Evidence Gap: None.\n",
    sources_body: str = "- [source.md](source.md)\n",
    extra_h2: str = "",
) -> str:
    return (
        "---\n"
        "title: Sample Proposal\n"
        "slug: sample-proposal\n"
        "created: 2026-12-30\n"
        "created-at: 1767000000000\n"
        "status: proposed\n"
        f"readiness: {readiness}\n"
        "source-documents:\n"
        "  - source.md\n"
        "---\n\n"
        "# Sample Proposal\n\n"
        "## Table of Contents\n\n- Intro\n\n"
        "## Recommendation\n\nShip it.\n\n"
        "## Technical Rationale\n\nBecause.\n\n"
        f"## Questions\n\n{questions_body}\n"
        f"{extra_h2}"
        "## Options Considered\n\nOption A.\n\n"
        "## Implementation Details\n\nDetails.\n\n"
        "## Verification Criteria\n\nTests.\n\n"
        f"## Sources\n\n{sources_body}"
    )


def test_extract_blocking_evidence_gaps_filters_non_blocking() -> None:
    body = (
        "- Regular bullet\n"
        "- Evidence Gap:\n"
        "- Evidence Gap: None\n"
        "* Evidence Gap: none.\n"
        "- Evidence Gap: Minor note (non-blocking)\n"
        "- Evidence Gap: Does not block readiness at all.\n"
        "- Evidence Gap: Missing load benchmark.\n"
    )
    assert extract_blocking_evidence_gaps(body) == ("Missing load benchmark.",)


def test_extract_internal_links_ignores_external_and_fences() -> None:
    text = (
        "```markdown\n[ignored](ignored.md)\n```\n"
        "[ext](https://example.com) [frag](#top) "
        "[good](./a/b.md) [escape](../secret.md)\n"
    )
    assert extract_internal_links(text) == ("a/b.md", "")


def test_check_proposal_headings_catches_duplicates_missing_order_and_optional() -> (
    None
):
    valid_body = _valid_proposal_text(extra_h2="## Risks\n\nLow.\n\n").split(
        "---\n\n", 1
    )[1]
    assert check_proposal_headings(valid_body) == ()

    # Missing H2 + duplicate H2.
    dup_missing = "## Recommendation\n\n## Recommendation\n"
    diags = check_proposal_headings(dup_missing)
    criteria = {d.criterion for d in diags}
    assert "DUPLICATE-H2" in criteria
    assert "H2-MISSING" in criteria

    # Out-of-order required H2 + misplaced optional H2.
    out_of_order = (
        "## Misplaced Optional\n\n"
        "## Recommendation\n\n"
        "## Table of Contents\n\n"
        "## Technical Rationale\n\n"
        "## Questions\n\n"
        "## Options Considered\n\n"
        "## Implementation Details\n\n"
        "## Verification Criteria\n\n"
        "## Sources\n"
    )
    order_diags = check_proposal_headings(out_of_order)
    order_criteria = {d.criterion for d in order_diags}
    assert "H2-ORDER" in order_criteria
    assert "OPTIONAL-H2-ORDER" in order_criteria


def test_check_proposal_missing_symlink_and_unreadable(tmp_path: Path) -> None:
    prop_dir = tmp_path / "proposal"
    prop_dir.mkdir()

    check, meta, gaps = check_proposal(prop_dir, (), ())
    assert check.status is AuditStatus.BLOCKED
    assert check.diagnostics[0].criterion == "PROPOSAL-MISSING"
    assert meta == {}
    assert gaps

    # Symlink PROPOSAL.md is rejected as missing/symlink.
    outside = tmp_path / "outside.md"
    outside.write_text("# hi", encoding="utf-8")
    (prop_dir / "PROPOSAL.md").symlink_to(outside)
    sym_check, _, _ = check_proposal(prop_dir, (), ())
    assert sym_check.diagnostics[0].criterion == "PROPOSAL-MISSING"

    # Non-UTF-8 bytes trigger PROPOSAL-UNREADABLE without uncaught UnicodeDecodeError.
    (prop_dir / "PROPOSAL.md").unlink()
    (prop_dir / "PROPOSAL.md").write_bytes(b"\xff\xfe\x00invalid")
    bad_check, _, bad_gaps = check_proposal(prop_dir, (), ())
    assert bad_check.status is AuditStatus.BLOCKED
    assert bad_check.diagnostics[0].criterion == "PROPOSAL-UNREADABLE"
    assert bad_gaps


def test_check_proposal_frontmatter_readiness_and_fenced_h2_bug8(
    tmp_path: Path,
) -> None:
    prop_dir = tmp_path / "proposal"
    plan_dir = tmp_path / "plan"
    prop_dir.mkdir()
    plan_dir.mkdir()
    (prop_dir / "source.md").write_text("evidence\n", encoding="utf-8")
    (plan_dir / "source.md").write_text("evidence\n", encoding="utf-8")

    # BUG-8 regression: `## Fake` inside a fenced code block in Questions must not
    # truncate the Questions section or register as a misplaced H2.
    questions_with_fence = (
        "```markdown\n## Fake Heading Inside Fence\n```\n"
        "- Evidence Gap: Blocking gap after fence.\n"
    )
    prop_text = _valid_proposal_text(
        readiness="decision-ready",
        questions_body=questions_with_fence,
    )
    (prop_dir / "PROPOSAL.md").write_text(prop_text, encoding="utf-8")
    (plan_dir / "PROPOSAL.md").write_text(prop_text, encoding="utf-8")

    plan_m = build_tree_manifest(plan_dir, "plan")
    prop_m = build_tree_manifest(prop_dir, "proposal")
    check, meta, gaps = check_proposal(prop_dir, plan_m, prop_m)
    assert meta["slug"] == "sample-proposal"
    assert gaps == ("Blocking gap after fence.",)
    criteria = {d.criterion for d in check.diagnostics}
    assert "READINESS-CONFLICT" in criteria
    assert "OPTIONAL-H2-ORDER" not in criteria

    # Invalid YAML frontmatter.
    (prop_dir / "PROPOSAL.md").write_text(
        "---\n: [unclosed\n---\n# Hi\n", encoding="utf-8"
    )
    bad_yaml_check, _, _ = check_proposal(prop_dir, (), ())
    assert "FRONTMATTER-INVALID" in {d.criterion for d in bad_yaml_check.diagnostics}

    # Missing frontmatter altogether.
    (prop_dir / "PROPOSAL.md").write_text("# No frontmatter\n", encoding="utf-8")
    no_fm_check, _, _ = check_proposal(prop_dir, (), ())
    assert "FRONTMATTER-INVALID" in {d.criterion for d in no_fm_check.diagnostics}
    assert "FRONTMATTER-MISSING" in {d.criterion for d in no_fm_check.diagnostics}

    # Invalid readiness value.
    invalid_ready = _valid_proposal_text(readiness="totally-ready")
    (prop_dir / "PROPOSAL.md").write_text(invalid_ready, encoding="utf-8")
    ready_check, _, _ = check_proposal(
        prop_dir, plan_m, build_tree_manifest(prop_dir, "proposal")
    )
    assert "READINESS-INVALID" in {d.criterion for d in ready_check.diagnostics}

    # Strict DTO rejects invalid frontmatter field types.
    bad_type = _valid_proposal_text().replace("title: Sample Proposal", "title: 42", 1)
    (prop_dir / "PROPOSAL.md").write_text(bad_type, encoding="utf-8")
    bad_type_check, bad_type_meta, _ = check_proposal(
        prop_dir, plan_m, build_tree_manifest(prop_dir, "proposal")
    )
    assert "FRONTMATTER-INVALID" in {d.criterion for d in bad_type_check.diagnostics}
    assert bad_type_meta["title"] == 42


def test_check_proposal_sources_unsafe_missing_undeclared_drift_and_unreadable(
    tmp_path: Path,
) -> None:
    prop_dir = tmp_path / "proposal"
    prop_dir.mkdir()
    (prop_dir / "PROPOSAL.md").write_text("prop\n", encoding="utf-8")
    (prop_dir / "ok.md").write_text("ok\n", encoding="utf-8")
    (prop_dir / "fallback.md").write_text("fallback\n", encoding="utf-8")
    (prop_dir / "unhashed.md").write_text("unhashed\n", encoding="utf-8")

    body = "## Sources\n\n- [ok](ok.md)\n- [extra](extra.md)\n- [escape](../bad.md)\n"
    prop_manifest = (
        ManifestEntry(label="proposal", path="PROPOSAL.md", bytes=5, sha256="aa" * 32),
        ManifestEntry(label="proposal", path="ok.md", bytes=3, sha256="bb" * 32),
        ManifestEntry(label="proposal", path="fallback.md", bytes=9, sha256="cc" * 32),
    )
    plan_manifest = (
        ManifestEntry(label="plan", path="PROPOSAL.md", bytes=5, sha256="aa" * 32),
        ManifestEntry(label="plan", path="ok.md", bytes=3, sha256="dd" * 32),
        ManifestEntry(
            label="plan", path="copied/fallback.md", bytes=9, sha256="ee" * 32
        ),
    )

    declared, diags = check_proposal_sources(
        prop_dir,
        body,
        ["../escape.md", 123, "missing.md", "ok.md", "fallback.md", "unhashed.md"],
        plan_manifest,
        prop_manifest,
    )
    assert declared == ("missing.md", "ok.md", "fallback.md", "unhashed.md")
    criteria = {d.criterion for d in diags}
    assert "SOURCE-PATH-UNSAFE" in criteria
    assert "SOURCE-FILE-MISSING" in criteria
    assert "SOURCE-MANIFEST-MISMATCH" in criteria
    assert "SOURCE-UNDECLARED" in criteria
    assert "SOURCE-DRIFT" in criteria

    # Non-list declared_raw and unreadable source file via sha256_file failure.
    _, non_list_diags = check_proposal_sources(prop_dir, "", "not-a-list", (), ())
    assert non_list_diags == ()

    def _fail_hash(path: Path) -> str:
        raise FileReadError(path, "io boom")

    _, unreadable_diags = check_proposal_sources(
        prop_dir,
        "## Sources\n\n- [unhashed](unhashed.md)\n",
        ["unhashed.md"],
        (),
        (),
        hash_file=_fail_hash,
    )
    assert "SOURCE-FILE-UNREADABLE" in {d.criterion for d in unreadable_diags}

    # Matching basename in plan_manifest does not emit drift.
    plan_matching_basename = (
        ManifestEntry(label="plan", path="sub/fallback.md", bytes=9, sha256="cc" * 32),
    )
    _, clean_diags = check_proposal_sources(
        prop_dir,
        "## Sources\n\n- [fallback](fallback.md)\n",
        ["fallback.md"],
        plan_matching_basename,
        prop_manifest,
    )
    assert "SOURCE-DRIFT" not in {d.criterion for d in clean_diags}
