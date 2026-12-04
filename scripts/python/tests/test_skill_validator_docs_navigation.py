"""Regression coverage for reference routes and skill navigation sections."""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.skill_validator.checks import (
    check_cross_references_exist,
    check_reference_route,
)
from lib.skill_validator.registry import run_all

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


def test_direct_detail_link_passes_without_index(tmp_path: Path) -> None:
    """Accept a direct relative route to an existing detail file."""
    skill_dir = tmp_path / "direct-route"
    _write_skill(skill_dir, "# Example\n\n[Details](./reference/details.md)\n")
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_reference_route(skill_dir)

    assert result.name == "reference-route"
    assert result.passed
    assert "reference/details.md" in result.detail


def test_entrypoint_routed_non_empty_index_passes(tmp_path: Path) -> None:
    """Accept a linked index that names an existing detail file."""
    skill_dir = tmp_path / "index-route"
    _write_skill(skill_dir, "# Example\n\n[Index](./reference/README.md)\n")
    _write_reference(
        skill_dir,
        "README.md",
        "# Index\n\n- [Details](./details.md)\n",
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_reference_route(skill_dir)

    assert result.passed
    assert "reference/README.md" in result.detail


def test_orphan_index_is_not_a_route(tmp_path: Path) -> None:
    """Reject a reference index the entrypoint never names."""
    skill_dir = tmp_path / "orphan-index"
    _write_skill(skill_dir, "# Example\n\nNo route here.\n")
    _write_reference(
        skill_dir,
        "README.md",
        "# Index\n\n- [Details](./details.md)\n",
    )
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "names no route" in result.detail


def test_linked_empty_index_is_not_a_route(tmp_path: Path) -> None:
    """Reject a linked index that names no detail file."""
    skill_dir = tmp_path / "empty-index"
    _write_skill(skill_dir, "# Example\n\n[Index](./reference/README.md)\n")
    _write_reference(skill_dir, "README.md", "# Index\n")
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "names no route" in result.detail


def test_missing_declared_detail_target_names_the_path(
    tmp_path: Path,
) -> None:
    """Reject a named detail path whose file is absent."""
    skill_dir = tmp_path / "missing-detail"
    _write_skill(skill_dir, "# Example\n\n[Details](./reference/details.md)\n")

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "does not resolve" in result.detail
    assert "reference/details.md" in result.detail


def test_incidental_unmentioned_reference_file_passes(
    tmp_path: Path,
) -> None:
    """Allow an unmentioned support file beside a direct route."""
    skill_dir = tmp_path / "incidental"
    _write_skill(skill_dir, "# Example\n\n[Used](./reference/used.md)\n")
    _write_reference(skill_dir, "used.md", "# Used\n")
    _write_reference(skill_dir, "support.md", "# Support\n")

    result = check_reference_route(skill_dir)

    assert result.passed
    assert "support.md" not in result.detail


def test_skill_without_reference_files_passes(tmp_path: Path) -> None:
    """Accept a skill that has no local reference files."""
    skill_dir = tmp_path / "no-references"
    _write_skill(skill_dir, "# Example\n\nBody only.\n")

    result = check_reference_route(skill_dir)

    assert result.passed
    assert result.detail == "No local reference files to route"


def test_absent_reference_directory_named_in_inline_code_fails(
    tmp_path: Path,
) -> None:
    """Reject an inline-code path when the reference directory is absent."""
    skill_dir = tmp_path / "absent-named"
    _write_skill(
        skill_dir,
        "# Example\n\nRead `reference/details.md` before acting.\n",
    )

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "reference/details.md" in result.detail


def test_empty_reference_directory_named_in_inline_code_fails(
    tmp_path: Path,
) -> None:
    """Reject an inline-code path when the reference directory is empty."""
    skill_dir = tmp_path / "empty-named"
    _write_skill(
        skill_dir,
        "# Example\n\nRead `reference/details.md` before acting.\n",
    )
    (skill_dir / "reference").mkdir()

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "reference/details.md" in result.detail


@pytest.mark.parametrize(
    "index_body",
    [
        "- `details.md`\n- `missing.md`\n",
        "- `missing.md`\n- `details.md`\n",
    ],
    ids=["existing-then-missing", "missing-then-existing"],
)
def test_index_with_one_missing_inline_target_fails(
    tmp_path: Path, index_body: str
) -> None:
    """Reject an index with one existing and one missing inline target."""
    skill_dir = tmp_path / "partial-index"
    _write_skill(skill_dir, "# Example\n\n[Index](./reference/README.md)\n")
    _write_reference(skill_dir, "README.md", "# Index\n\n" + index_body)
    _write_reference(skill_dir, "details.md", "# Details\n")

    result = check_reference_route(skill_dir)

    assert not result.passed
    assert "reference/missing.md" in result.detail


def test_broken_relative_link_still_fails_cross_references_exist(
    tmp_path: Path,
) -> None:
    """Keep a broken relative link a cross-reference failure."""
    skill_dir = tmp_path / "broken-link"
    _write_skill(skill_dir, "# Example\n\n[Missing](./reference/missing.md)\n")

    result = check_cross_references_exist(skill_dir)

    assert not result.passed
    assert "missing.md" in result.detail


def test_run_all_has_reference_route_and_no_final_section_check(
    tmp_path: Path,
) -> None:
    """Expose the route check and omit the retired final-section check."""
    skill_dir = tmp_path / "aggregate"
    _write_skill(skill_dir, "# Example\n\nBody only.\n")

    names = [check["name"] for check in run_all(skill_dir)["checks"]]

    assert "reference-route" in names
    assert "docs-last-section" not in names
