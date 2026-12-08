"""Canonical coverage for reference routes and skill navigation sections.

These cases mirror the retired aggregate navigation tests through the canonical
``LINK-001`` and ``ROUTE-001`` checks. Route candidates are advisory warnings;
only invocation-scoped required details or broken links are hard failures.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.skill_validator.canonical import (
    check_disclosure_routes,
    check_link_closure,
    discover_workspace,
)

pytestmark = pytest.mark.unit


def _write_skill(skill_dir: Path, body: str) -> Path:
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(body, encoding="utf-8")
    return skill_file


def _write_reference(skill_dir: Path, name: str, text: str) -> Path:
    reference_dir = skill_dir / "reference"
    reference_dir.mkdir(parents=True, exist_ok=True)
    path = reference_dir / name
    path.write_text(text, encoding="utf-8")
    return path


def _rules(diagnostics: list) -> list[str]:
    return [item.rule for item in diagnostics]


def _severities(diagnostics: list) -> set[str]:
    return {item.severity for item in diagnostics}


def test_direct_detail_link_passes_without_index(tmp_path: Path) -> None:
    """Accept a direct relative route to an existing detail file."""
    skill_dir = tmp_path / "direct-route"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Details](reference/details.md)\n"
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    workspace = discover_workspace(skill_dir)
    assert check_link_closure(workspace) == []
    assert check_disclosure_routes(workspace) == []


def test_entrypoint_routed_non_empty_index_passes(tmp_path: Path) -> None:
    """Accept a linked index that names an existing detail file."""
    skill_dir = tmp_path / "index-route"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Index](reference/README.md)\n"
    )
    _write_reference(
        skill_dir,
        "README.md",
        "# Index\n\n- [Details](details.md)\n",
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    assert check_disclosure_routes(discover_workspace(skill_dir)) == []


def test_orphan_index_is_an_advisory_candidate(tmp_path: Path) -> None:
    """Warn, rather than block, when the entrypoint never names the index."""
    skill_dir = tmp_path / "orphan-index"
    _write_skill(skill_dir, "# Example\n\n1. Apply.\n\nNo route here.\n")
    _write_reference(
        skill_dir,
        "README.md",
        "# Index\n\n- [Details](details.md)\n",
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_disclosure_routes(discover_workspace(skill_dir))

    assert _rules(result) == ["ROUTE-001", "ROUTE-001"]
    assert _severities(result) == {"warning"}
    assert {item.path for item in result} == {
        "reference/README.md",
        "reference/details.md",
    }


def test_linked_empty_index_leaves_detail_unrouted(tmp_path: Path) -> None:
    """A linked index that names no detail leaves the detail a warning."""
    skill_dir = tmp_path / "empty-index"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Index](reference/README.md)\n"
    )
    _write_reference(skill_dir, "README.md", "# Index\n")
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_disclosure_routes(discover_workspace(skill_dir))

    assert _rules(result) == ["ROUTE-001"]
    assert result[0].severity == "warning"
    assert result[0].path == "reference/details.md"


def test_missing_declared_detail_target_names_the_path(
    tmp_path: Path,
) -> None:
    """Reject a named detail path whose file is absent."""
    skill_dir = tmp_path / "missing-detail"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Details](reference/details.md)\n"
    )

    result = check_link_closure(discover_workspace(skill_dir))

    assert _rules(result) == ["LINK-001"]
    assert "does not exist" in result[0].message
    assert "reference/details.md" in result[0].message


def test_incidental_unmentioned_reference_file_is_a_warning(
    tmp_path: Path,
) -> None:
    """Treat an unmentioned support file as advisory, not a failure."""
    skill_dir = tmp_path / "incidental"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Used](reference/used.md)\n"
    )
    _write_reference(skill_dir, "used.md", "# Used\n")
    _write_reference(skill_dir, "support.md", "# Support\n")

    result = check_disclosure_routes(discover_workspace(skill_dir))

    assert _rules(result) == ["ROUTE-001"]
    assert result[0].severity == "warning"
    assert result[0].path == "reference/support.md"


def test_skill_without_reference_files_passes(tmp_path: Path) -> None:
    """Accept a skill that has no local reference files."""
    skill_dir = tmp_path / "no-references"
    _write_skill(skill_dir, "# Example\n\n1. Apply.\n\nBody only.\n")

    workspace = discover_workspace(skill_dir)
    assert check_link_closure(workspace) == []
    assert check_disclosure_routes(workspace) == []


def test_inline_code_path_is_soft_evidence_only(tmp_path: Path) -> None:
    """A legacy inline-code path is a warning unless explicitly required."""
    skill_dir = tmp_path / "inline-named"
    _write_skill(
        skill_dir,
        "# Example\n\n1. Apply.\n\nRead `reference/details.md` first.\n",
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    workspace = discover_workspace(skill_dir)
    advisory = check_disclosure_routes(workspace)
    assert _rules(advisory) == ["ROUTE-001"]
    assert advisory[0].severity == "warning"

    required = check_disclosure_routes(
        workspace, required_details=("reference/details.md",)
    )
    assert _rules(required) == ["ROUTE-001"]
    assert required[0].severity == "error"


def test_broken_relative_link_still_fails_link_closure(
    tmp_path: Path,
) -> None:
    """Keep a broken relative link a canonical closure failure."""
    skill_dir = tmp_path / "broken-link"
    _write_skill(
        skill_dir, "# Example\n\n1. Apply.\n\n[Missing](reference/missing.md)\n"
    )

    result = check_link_closure(discover_workspace(skill_dir))

    assert _rules(result) == ["LINK-001"]
    assert "reference/missing.md" in result[0].message
