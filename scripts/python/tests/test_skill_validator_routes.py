"""Unit tests for ROUTE-001 disclosure route witness rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from _skill_validator_helpers import rules, write_passive_target, write_skill

from lib.skill_validator.canonical import (
    analyze_routes,
    check_disclosure_routes,
    check_link_closure,
    discover_workspace,
)

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# ROUTE-001
# ---------------------------------------------------------------------------


def test_routes_accept_direct_and_populated_index(tmp_path: Path) -> None:
    """A direct edge and one populated index hop both witness a detail."""
    direct = write_skill(
        tmp_path,
        name="direct",
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.md)\n",
    )
    direct_routes = check_disclosure_routes(discover_workspace(direct))
    assert direct_routes == []

    indexed = write_skill(
        tmp_path,
        name="indexed",
        files={
            "reference/index.md": ("[detail](detail.md)\n[self](index.md)\n"),
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\n[index](reference/index.md)\n",
    )
    workspace = discover_workspace(indexed)
    evidence = analyze_routes(workspace)
    assert evidence.direct == ((indexed / "reference" / "index.md").resolve(),)
    assert evidence.indexed == (
        (indexed / "reference" / "detail.md").resolve(),
    )
    assert check_disclosure_routes(workspace) == []


def test_route_edges_ignore_external_missing_image_and_self_targets(
    tmp_path: Path,
) -> None:
    """Only live local nonself Markdown edges become route evidence."""
    root = write_skill(
        tmp_path,
        files={"reference/incidental.md": "# Incidental\n"},
        body=(
            "\n1. Apply.\n\n"
            "[web](https://example.com/x.md)\n"
            "![image](assets/pic.png)\n"
            "[missing](missing.md)\n"
            "[empty]()\n"
            "[undefined][missing-label]\n"
            "[missing-shortcut]\n"
            "[self](SKILL.md)\n"
        ),
    )
    evidence = analyze_routes(discover_workspace(root))
    assert evidence.direct == ()
    assert evidence.indexed == ()
    assert evidence.candidates == (
        (root / "reference" / "incidental.md").resolve(),
    )


def test_routes_handle_an_unreadable_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable index cannot prove a second hop."""
    root = write_skill(
        tmp_path,
        files={
            "reference/index.md": "[detail](detail.md)\n",
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\n[index](reference/index.md)\n",
    )
    workspace = discover_workspace(root)
    blocked = (root / "reference" / "index.md").resolve()
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    evidence = analyze_routes(workspace)
    assert evidence.indexed == ()
    assert evidence.candidates == (
        (root / "reference" / "detail.md").resolve(),
    )


def test_routes_warn_for_empty_index_and_unrouted_documents(
    tmp_path: Path,
) -> None:
    """A stub index cannot prove a second hop and unrouted docs warn."""
    root = write_skill(
        tmp_path,
        files={
            "reference/index.md": "# Empty index\n",
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\n[index](reference/index.md)\n",
    )
    workspace = discover_workspace(root)
    result = check_disclosure_routes(workspace)
    assert rules(result) == ["ROUTE-001"]
    assert result[0].severity == "warning"
    assert result[0].path == "reference/detail.md"


def test_routes_hard_fail_only_for_required_details(
    tmp_path: Path,
) -> None:
    """An explicit required detail without a witness is a hard error."""
    root = write_skill(
        tmp_path,
        files={
            "reference/index.md": "# Empty index\n",
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\n[index](reference/index.md)\n",
    )
    workspace = discover_workspace(root)
    result = check_disclosure_routes(
        workspace, required_details=("reference/detail.md",)
    )
    assert rules(result) == ["ROUTE-001"]
    assert result[0].severity == "error"
    assert "no route witness" in result[0].message


def test_routes_accept_a_required_direct_detail(tmp_path: Path) -> None:
    """A required detail with a direct witness produces no diagnostic."""
    root = write_skill(
        tmp_path,
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.md)\n",
    )
    assert (
        check_disclosure_routes(
            discover_workspace(root),
            required_details=("reference/detail.md",),
        )
        == []
    )


def test_routes_reject_non_permitted_required_details(
    tmp_path: Path,
) -> None:
    """Excluded, missing, and outside-root required details fail."""
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n", encoding="utf-8")
    root = write_skill(
        tmp_path,
        files={"templates/t.md": "# Template\n"},
        body="\n1. Apply.\n",
    )
    workspace = discover_workspace(root)
    result = check_disclosure_routes(
        workspace,
        required_details=(
            "templates/t.md",
            "reference/missing.md",
            outside,
        ),
    )
    assert rules(result) == ["ROUTE-001"] * 3
    assert all("not a permitted document" in item.message for item in result)


def test_routes_do_not_use_backlinks_self_edges_or_cycles(
    tmp_path: Path,
) -> None:
    """Backlinks, self edges, and cycles are not route shortcuts."""
    backlink = write_skill(
        tmp_path,
        name="backlink",
        files={"reference/detail.md": "[back](../SKILL.md)\n"},
        body="\n1. Apply.\n",
    )
    backlink_workspace = discover_workspace(backlink)
    assert analyze_routes(backlink_workspace).direct == ()
    assert rules(check_disclosure_routes(backlink_workspace)) == ["ROUTE-001"]

    self_edge = write_skill(
        tmp_path,
        name="self-edge",
        files={"reference/self.md": "[self](self.md)\n"},
        body="\n1. Apply.\n",
    )
    assert rules(check_disclosure_routes(discover_workspace(self_edge))) == [
        "ROUTE-001"
    ]

    cycle = write_skill(
        tmp_path,
        name="cycle",
        files={
            "reference/a.md": "[b](b.md)\n",
            "reference/b.md": "[a](a.md)\n",
        },
        body="\n1. Apply.\n",
    )
    cycle_workspace = discover_workspace(cycle)
    cycle_evidence = analyze_routes(cycle_workspace)
    assert cycle_evidence.candidates == (
        (cycle / "reference" / "a.md").resolve(),
        (cycle / "reference" / "b.md").resolve(),
    )
    assert rules(check_disclosure_routes(cycle_workspace)) == [
        "ROUTE-001",
        "ROUTE-001",
    ]


def test_routes_accept_a_legitimate_two_hop_cycle(tmp_path: Path) -> None:
    """A live entrypoint edge into a cycle still witnesses the second hop."""
    root = write_skill(
        tmp_path,
        files={
            "reference/a.md": "[b](b.md)\n",
            "reference/b.md": "[a](a.md)\n",
        },
        body="\n1. Apply.\n\n[a](reference/a.md)\n",
    )
    workspace = discover_workspace(root)
    evidence = analyze_routes(workspace)
    assert evidence.indexed == ((root / "reference" / "b.md").resolve(),)
    assert check_disclosure_routes(workspace) == []


def test_routes_treat_legacy_inline_paths_as_soft_only(
    tmp_path: Path,
) -> None:
    """A resolving inline path is soft evidence, not a hard witness."""
    root = write_skill(
        tmp_path,
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\nRead `reference/detail.md` for detail.\n",
    )
    workspace = discover_workspace(root)
    evidence = analyze_routes(workspace)
    detail = (root / "reference" / "detail.md").resolve()
    assert evidence.direct == ()
    assert evidence.soft_direct == (detail,)
    assert evidence.candidates == (detail,)
    result = check_disclosure_routes(workspace)
    assert rules(result) == ["ROUTE-001"]
    assert result[0].severity == "warning"
    required = check_disclosure_routes(
        workspace, required_details=("reference/detail.md",)
    )
    assert rules(required) == ["ROUTE-001"]
    assert required[0].severity == "error"


def test_routes_do_not_use_a_soft_inline_path_as_the_first_hop(
    tmp_path: Path,
) -> None:
    """A soft inline index mention cannot create a hard two-hop witness."""
    root = write_skill(
        tmp_path,
        files={
            "reference/index.md": "[detail](detail.md)\n",
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\nRead `reference/index.md` for the index.\n",
    )
    workspace = discover_workspace(root)
    evidence = analyze_routes(workspace)
    assert evidence.direct == ()
    assert evidence.indexed == ()
    assert evidence.soft_direct == (
        (root / "reference" / "index.md").resolve(),
    )
    required = check_disclosure_routes(
        workspace, required_details=("reference/detail.md",)
    )
    errors = [item for item in required if item.severity == "error"]
    assert rules(errors) == ["ROUTE-001"]
    assert errors[0].path == "reference/detail.md"


def test_routes_accept_live_reference_style_links(tmp_path: Path) -> None:
    """A used reference-style link is a hard direct or indexed witness."""
    direct = write_skill(
        tmp_path,
        name="reference-direct",
        files={"reference/detail.md": "# Detail\n"},
        body=(
            "\n1. Apply.\n\n"
            "[Read the detail][detail]\n\n"
            "[detail]: reference/detail.md\n"
        ),
    )
    direct_workspace = discover_workspace(direct)
    detail = (direct / "reference" / "detail.md").resolve()
    assert analyze_routes(direct_workspace).direct == (detail,)
    assert (
        check_disclosure_routes(
            direct_workspace,
            required_details=("reference/detail.md",),
        )
        == []
    )

    indexed = write_skill(
        tmp_path,
        name="reference-indexed",
        files={
            "reference/index.md": (
                "[Read the detail][detail]\n\n[detail]: detail.md\n"
            ),
            "reference/detail.md": "# Detail\n",
        },
        body="\n1. Apply.\n\n[index](reference/index.md)\n",
    )
    indexed_workspace = discover_workspace(indexed)
    evidence = analyze_routes(indexed_workspace)
    assert evidence.direct == ((indexed / "reference" / "index.md").resolve(),)
    assert evidence.indexed == (
        (indexed / "reference" / "detail.md").resolve(),
    )
    assert (
        check_disclosure_routes(
            indexed_workspace,
            required_details=("reference/detail.md",),
        )
        == []
    )

    collapsed = write_skill(
        tmp_path,
        name="reference-collapsed",
        files={"reference/detail.md": "# Detail\n"},
        body=("\n1. Apply.\n\n[detail][]\n\n[detail]: reference/detail.md\n"),
    )
    collapsed_workspace = discover_workspace(collapsed)
    assert analyze_routes(collapsed_workspace).direct == (
        (collapsed / "reference" / "detail.md").resolve(),
    )

    shortcut = write_skill(
        tmp_path,
        name="reference-shortcut",
        files={"reference/detail.md": "# Detail\n"},
        body=("\n1. Apply.\n\n[detail]\n\n[detail]: reference/detail.md\n"),
    )
    shortcut_workspace = discover_workspace(shortcut)
    assert analyze_routes(shortcut_workspace).direct == (
        (shortcut / "reference" / "detail.md").resolve(),
    )


def test_routes_do_not_use_unused_or_image_only_definitions(
    tmp_path: Path,
) -> None:
    """An unused definition or image-only use never satisfies a hard route."""
    unused = write_skill(
        tmp_path,
        name="unused-definition",
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail]: reference/detail.md\n",
    )
    unused_workspace = discover_workspace(unused)
    unused_detail = (unused / "reference" / "detail.md").resolve()
    assert analyze_routes(unused_workspace).direct == ()
    assert check_link_closure(unused_workspace) == []
    required = check_disclosure_routes(
        unused_workspace, required_details=("reference/detail.md",)
    )
    assert rules(required) == ["ROUTE-001"]
    assert required[0].severity == "error"
    assert unused_detail in analyze_routes(unused_workspace).candidates

    image = write_skill(
        tmp_path,
        name="image-only",
        files={"reference/detail.md": "# Detail\n"},
        body=(
            "\n1. Apply.\n\n"
            "![Detail preview][detail]\n\n"
            "[detail]: reference/detail.md\n"
        ),
    )
    image_workspace = discover_workspace(image)
    assert analyze_routes(image_workspace).direct == ()
    assert check_link_closure(image_workspace) == []
    required = check_disclosure_routes(
        image_workspace, required_details=("reference/detail.md",)
    )
    assert rules(required) == ["ROUTE-001"]
    assert required[0].severity == "error"


def test_routes_track_cross_skill_arrow_spans_as_soft_evidence(
    tmp_path: Path,
) -> None:
    """An arrow span is recorded but is not a local route witness."""
    write_passive_target(tmp_path)
    root = write_skill(
        tmp_path,
        files={"reference/detail.md": "# Detail\n"},
        body=(
            "\n1. Apply.\n\n"
            "Read `passive-doc -> reference/details.md` when needed.\n"
        ),
    )
    workspace = discover_workspace(root)
    evidence = analyze_routes(workspace)
    assert evidence.soft_references == ("reference/details.md",)
    assert rules(check_disclosure_routes(workspace)) == ["ROUTE-001"]


def test_routes_exclude_excluded_and_non_markdown_targets(
    tmp_path: Path,
) -> None:
    """Excluded and non-Markdown targets close but are not route candidates."""
    root = write_skill(
        tmp_path,
        files={
            "templates/t.md": "# Template\n",
            "scripts/run.py": "print('ok')\n",
            "reference/incidental.md": "# Incidental\n",
        },
        body=(
            "\n1. Apply.\n\n"
            "[template](templates/t.md)\n"
            "[script](scripts/run.py)\n"
        ),
    )
    workspace = discover_workspace(root)
    assert check_link_closure(workspace) == []
    evidence = analyze_routes(workspace)
    assert evidence.candidates == (
        (root / "reference" / "incidental.md").resolve(),
    )
    result = check_disclosure_routes(workspace)
    assert rules(result) == ["ROUTE-001"]
    assert result[0].severity == "warning"
