"""Unit tests for skill workspace scope, diagnostics, and rule sets."""

from __future__ import annotations

from pathlib import Path

import pytest
from _skill_validator_helpers import rules, write_skill

from lib.skill_validator import canonical
from lib.skill_validator.canonical import (
    EXTERNAL_RULES,
    IMPLEMENTED_RULES,
    REVIEW_ONLY_RULES,
    analyze_routes,
    check_disclosure_routes,
    check_frontmatter,
    check_link_closure,
    discover_workspace,
    sort_diagnostics,
    validate_skill_workspace,
)
from lib.skill_validator.canonical.diagnostics import Diagnostic
from lib.skill_validator.canonical.scope import (
    display_path,
    is_excluded_path,
    is_markdown_file,
    read_text,
)

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# Scope and exclusions
# ---------------------------------------------------------------------------


def test_scope_excludes_support_directories_and_names(tmp_path: Path) -> None:
    """Excluded directories and generated/template names are out of scope."""
    root = write_skill(
        tmp_path,
        files={
            "reference/nested/deep.md": "# Deep\n",
            "README.md": "# Index\n",
            "reference/a.md": "# A\n",
            "templates/skip.md": "# Skip\n",
            "schemas/skip.md": "# Skip\n",
            "fixtures/skip.md": "# Skip\n",
            "generated/skip.md": "# Skip\n",
            "assets/skip.md": "# Skip\n",
            "examples/skip.md": "# Skip\n",
            "vendor/skip.md": "# Skip\n",
            "docs/one.template.md": "# Skip\n",
            "docs/two.generated.md": "# Skip\n",
        },
    )
    (root / "reference" / "broken.md").symlink_to(
        root / "reference" / "missing.md"
    )
    (root / "reference" / "alias.md").symlink_to(root / "reference" / "a.md")
    workspace = discover_workspace(root)
    names = {
        document.relative_to(workspace.root).as_posix()
        for document in workspace.documents
    }
    assert names == {
        "SKILL.md",
        "README.md",
        "reference/a.md",
        "reference/nested/deep.md",
    }
    assert list(workspace.documents) == sorted(
        workspace.documents, key=lambda item: item.as_posix()
    )
    assert workspace.disclosure_documents == tuple(
        document
        for document in workspace.documents
        if document.name != "SKILL.md"
    )


def test_scope_rejects_outside_paths_and_selects_from_files(
    tmp_path: Path,
) -> None:
    """Outside paths are excluded and a file selects its workspace."""
    root = write_skill(tmp_path, files={"reference/a.md": "# A\n"})
    workspace = discover_workspace(root / "SKILL.md")
    assert workspace.root == root.resolve()
    assert workspace.entrypoint == (root / "SKILL.md").resolve()

    nested = discover_workspace(root / "reference" / "a.md")
    assert nested.root == root.resolve()
    assert nested.entrypoint == (root / "SKILL.md").resolve()

    loose = tmp_path / "loose.md"
    loose.write_text("# Loose\n", encoding="utf-8")
    assert discover_workspace(loose).root == tmp_path.resolve()
    assert (
        display_path(tmp_path / "outside.md", workspace.root)
        == (tmp_path / "outside.md").as_posix()
    )
    assert is_excluded_path(tmp_path / "outside.md", workspace.root)


def test_scope_and_routes_agree_on_uppercase_markdown_suffix(
    tmp_path: Path,
) -> None:
    """A route target accepted as Markdown is also in the selected stream."""
    root = write_skill(
        tmp_path,
        files={"reference/detail.MD": "# Upper detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.MD)\n",
    )
    workspace = discover_workspace(root)
    upper = (root / "reference" / "detail.MD").resolve()
    assert is_markdown_file(upper)
    assert upper in workspace.documents
    evidence = analyze_routes(workspace)
    assert evidence.direct == (upper,)
    assert all(path in workspace.documents for path in evidence.direct)
    assert check_link_closure(workspace) == []
    assert check_disclosure_routes(workspace) == []


def test_read_text_rejects_a_path_outside_the_boundary(
    tmp_path: Path,
) -> None:
    """Containment is verified before any source read."""
    boundary = tmp_path / "skill"
    boundary.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n", encoding="utf-8")
    assert read_text(outside, root=boundary) is None
    assert read_text(outside) is not None


def test_workspace_entrypoint_symlink_escape_is_not_read(
    tmp_path: Path,
) -> None:
    """An out-of-workspace entrypoint symlink fails closed."""
    root = write_skill(tmp_path)
    outside = tmp_path / "outside" / "SKILL.md"
    outside.parent.mkdir()
    outside.write_text(
        "---\nname: outer\ndescription: Use when outside\n"
        "class: operation\nselection:\n  role: owner\n"
        "  tags:\n    actions:\n    - run\n---\n1. Outside step.\n",
        encoding="utf-8",
    )
    entrypoint = root / "SKILL.md"
    entrypoint.unlink()
    entrypoint.symlink_to(outside)

    workspace = discover_workspace(root)
    assert workspace.entrypoint == entrypoint
    assert (entrypoint.resolve()) == outside.resolve()
    assert analyze_routes(workspace).direct == ()
    result = check_frontmatter(workspace)
    assert rules(result) == ["FM-001"]
    assert "could not be read" in result[0].message


def test_workspace_entrypoint_alias_inside_is_accepted(
    tmp_path: Path,
) -> None:
    """An internal entrypoint alias stays inside the workspace real path."""
    root = write_skill(tmp_path)
    alias = root / "entry.md"
    alias.write_text(
        (root / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    entrypoint = root / "SKILL.md"
    entrypoint.unlink()
    entrypoint.symlink_to(alias)

    workspace = discover_workspace(root)
    assert workspace.entrypoint == alias.resolve()
    assert check_frontmatter(workspace) == []


def test_default_skills_root_finds_a_nested_inventory(
    tmp_path: Path,
) -> None:
    """A nested ``skills`` inventory and the fallback parent both resolve."""
    from lib.skill_validator.canonical.references import (
        default_skills_root,
    )

    repo = tmp_path / "repo"
    (repo / "skills").mkdir(parents=True)
    root = repo / "source"
    root.mkdir()
    assert default_skills_root(discover_workspace(root)) == repo / "skills"

    bare = tmp_path / "bare" / "source"
    bare.mkdir(parents=True)
    assert default_skills_root(discover_workspace(bare)) == bare.parent


# ---------------------------------------------------------------------------
# Aggregate contract
# ---------------------------------------------------------------------------


def test_validate_workspace_returns_no_diagnostics_for_a_clean_skill(
    tmp_path: Path,
) -> None:
    """A valid single-file skill produces no canonical diagnostics."""
    root = write_skill(tmp_path)
    assert validate_skill_workspace(root) == ()


def test_validate_workspace_absent_stale_and_external_rules(
    tmp_path: Path,
) -> None:
    """Voice, prefix, examples, placeholders, and tables are not canonical."""
    root = write_skill(
        tmp_path,
        description="Creates things",
        body=(
            "\n## Examples\n\n"
            "This is used by people and should be considered.\n\n"
            "1. Apply the rule.\n\n"
            "| a | b |\n|---|---|\n| 1 | 2 |\n\n"
            "Use <<slot>> as a marker.\n"
        ),
    )
    result = validate_skill_workspace(root)
    assert all(item.rule in IMPLEMENTED_RULES for item in result)
    assert not any(item.rule in EXTERNAL_RULES for item in result)
    assert result == ()

    for name in (
        "check_no_declarative_voice",
        "check_description_prefix",
        "check_no_examples_section",
        "check_no_placeholders",
    ):
        assert not hasattr(canonical, name)
    assert sorted(REVIEW_ONLY_RULES) == [
        "DISC-002",
        "H1-001",
        "HEAD-001",
        "STEP-002",
    ]


def test_diagnostics_sort_and_serialize_deterministically(
    tmp_path: Path,
) -> None:
    """Diagnostics serialize with optional lines and sort by rule and path."""
    root = write_skill(
        tmp_path,
        body="\n1. Apply.\n\n[first](missing.md)\n[second](also-missing.md)\n",
    )
    first = validate_skill_workspace(root)
    second = validate_skill_workspace(root)
    assert first == second
    assert sort_diagnostics(list(reversed(list(first)))) == first
    assert rules(first) == ["LINK-001", "LINK-001"]
    payload = first[0].as_dict()
    assert payload["line"] is not None
    assert set(payload) == {"rule", "severity", "message", "path", "line"}

    without_line = Diagnostic("FM-001", "error", "message", "SKILL.md")
    assert "line" not in without_line.as_dict()
    assert sort_diagnostics([without_line]) == (without_line,)
