"""Unit tests for LINK-001 and REF-001 canonical skill rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from _skill_validator_helpers import profile_data, rules, write_skill

from lib.skill_validator.canonical import (
    check_cross_references,
    check_link_closure,
    discover_workspace,
)
from lib.skill_validator.canonical.links import resolve_link
from lib.skill_validator.canonical.markdown import local_relative_path

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# LINK-001
# ---------------------------------------------------------------------------


def test_link_closure_accepts_contained_forms(tmp_path: Path) -> None:
    """Plain, no-dot, nested, no-dot-up, non-Markdown, and definitions pass."""
    root = write_skill(
        tmp_path,
        files={
            "detail.md": "# Detail\n",
            "reference/a.md": (
                "Read [up](../detail.md) and [skill](../SKILL.md).\n"
            ),
            "reference/nested/b.md": "# Nested\n",
            "reference/guide.md": "# Guide\n",
            "scripts/run.py": "print('ok')\n",
            "my doc.md": "# Spaced\n",
        },
        body=(
            "\n1. Follow the rule.\n\n"
            "See [detail](detail.md), [reference](reference/a.md), "
            "[nested](reference/nested/b.md), [guide][guide], "
            "[script](scripts/run.py), [spaced](my%20doc.md), and "
            "[fragment](#section).\n\n[guide]: reference/guide.md\n"
        ),
    )
    assert check_link_closure(discover_workspace(root)) == []


def test_link_closure_ignores_external_and_non_link_targets(
    tmp_path: Path,
) -> None:
    """URI, absolute, home, image, code, and fenced targets are ignored."""
    root = write_skill(
        tmp_path,
        body=(
            "\n1. Follow the rule.\n\n"
            "[web](https://example.com/missing.md)\n"
            "[mail](mailto:user@example.com)\n"
            "[absolute](/etc/missing.md)\n"
            "[home](~/missing.md)\n"
            "[logo](assets/logo.png)\n"
            "![image](assets/missing.png)\n"
            "`[code](missing.md)`\n\n"
            "```text\n[fenced](missing.md)\n```\n"
        ),
    )
    assert check_link_closure(discover_workspace(root)) == []


def test_markdown_extraction_handles_edge_forms(tmp_path: Path) -> None:
    """Empty, angle, footnote, and image-like forms stay ignored."""
    root = write_skill(
        tmp_path,
        files={"reference/guide.md": "# Guide\n"},
        body=(
            "\n1. Follow the rule.\n\n"
            "[empty]()\n"
            "[broken](<unclosed.md)\n"
            "[spaced](<reference/guide.md>)\n"
            "[angle][angle]\n"
            "[^1]: missing.md\n"
            "[empty-def]: <>\n\n"
            "[angle]: <reference/guide.md>\n"
        ),
    )
    assert check_link_closure(discover_workspace(root)) == []
    assert local_relative_path("") is None
    assert local_relative_path("?query") is None
    assert local_relative_path("bad\x00.md") is None
    assert local_relative_path("reference/guide.md") == Path(
        "reference/guide.md"
    )


def test_resolve_link_reports_an_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An operating-system resolution failure fails closed as an escape."""
    source = tmp_path / "skill" / "SKILL.md"
    source.parent.mkdir()
    source.write_text("# Skill\n", encoding="utf-8")
    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == source.parent / "target.md":
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    result = resolve_link(source, Path("target.md"), source.parent)
    assert result.status == "escaped"
    assert result.path is None


def test_link_closure_rejects_missing_targets(tmp_path: Path) -> None:
    """Missing Markdown, non-Markdown, and definition targets fail."""
    root = write_skill(
        tmp_path,
        body=(
            "\n1. Follow the rule.\n\n"
            "[missing](missing.md)\n"
            "[script](scripts/missing.py)\n"
            "[definition][bad]\n\n[bad]: reference/missing.md\n"
        ),
    )
    result = check_link_closure(discover_workspace(root))
    assert rules(result) == ["LINK-001", "LINK-001", "LINK-001"]
    assert all("does not exist" in item.message for item in result)


def test_link_closure_rejects_sibling_and_symlink_escape(
    tmp_path: Path,
) -> None:
    """Sibling skills and symlinks that leave the workspace fail."""
    sibling = tmp_path / "skills" / "sibling"
    sibling.mkdir(parents=True)
    (sibling / "doc.md").write_text("# Sibling\n", encoding="utf-8")
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n", encoding="utf-8")

    root = write_skill(
        tmp_path,
        body=(
            "\n1. Follow the rule.\n\n"
            "[sibling](../sibling/doc.md)\n"
            "[escape](reference/escape.md)\n"
        ),
    )
    (root / "reference").mkdir(exist_ok=True)
    escape = root / "reference" / "escape.md"
    escape.symlink_to(outside)

    result = check_link_closure(discover_workspace(root))
    assert rules(result) == ["LINK-001", "LINK-001"]
    assert all("escapes" in item.message for item in result)


def test_link_closure_rejects_a_directory_target(tmp_path: Path) -> None:
    """A directory is not a linked file."""
    root = write_skill(
        tmp_path,
        files={"reference/dir/keep.txt": "keep\n"},
        body="\n1. Follow the rule.\n\n[dir](reference/dir)\n",
    )
    result = check_link_closure(discover_workspace(root))
    assert rules(result) == ["LINK-001"]
    assert "does not exist" in result[0].message


def test_link_closure_reports_unreadable_documents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable scoped document fails closed."""
    root = write_skill(
        tmp_path,
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Follow the rule.\n\n[detail](reference/detail.md)\n",
    )
    workspace = discover_workspace(root)
    blocked = (root / "reference" / "detail.md").resolve()
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    result = check_link_closure(workspace)
    assert rules(result) == ["LINK-001"]
    assert "could not be read" in result[0].message


# ---------------------------------------------------------------------------
# REF-001
# ---------------------------------------------------------------------------


def write_passive_target(tmp_path: Path, name: str = "passive-doc") -> Path:
    """Write a passive skill target with one reference document."""
    return write_skill(
        tmp_path,
        name=name,
        class_name="documentation",
        role="reference",
        body="\nReference material.\n",
        files={"reference/details.md": "# Details\n"},
    )


def test_cross_references_accept_document_and_fragment_forms(
    tmp_path: Path,
) -> None:
    """A document path or heading fragment on a passive skill passes."""
    write_passive_target(tmp_path)
    root = write_skill(
        tmp_path,
        files={"reference/details.md": "# Details\n"},
        body=(
            "\n1. Apply the rule.\n\n"
            "Read `passive-doc -> reference/details.md` and "
            "`passive-doc -> #any-heading` and "
            "`passive-doc -> reference/details.md#details`.\n"
        ),
    )
    assert check_cross_references(discover_workspace(root)) == []


def test_cross_references_reject_bad_targets(tmp_path: Path) -> None:
    """Missing, active, mismatched, and escaping targets fail."""
    write_passive_target(tmp_path)
    operation = write_skill(
        tmp_path,
        name="operation-skill",
        files={"reference/x.md": "# X\n"},
    )
    raw = tmp_path / "skills" / "broken-target"
    raw.mkdir(parents=True)
    (raw / "SKILL.md").write_text(
        "---\nname: [broken\n---\nReference.\n", encoding="utf-8"
    )
    mismatched = write_skill(
        tmp_path,
        name="mismatched-dir",
        class_name="documentation",
        role="reference",
        body="\nReference.\n",
        data=profile_data(
            "other-name", class_name="documentation", role="reference"
        ),
    )
    assert operation.is_dir() and mismatched.is_dir()

    root = write_skill(
        tmp_path,
        body=(
            "\n1. Apply the rule.\n\n"
            "`missing-doc -> reference/x.md`\n"
            "`operation-skill -> reference/x.md`\n"
            "`broken-target -> reference/x.md`\n"
            "`mismatched-dir -> reference/x.md`\n"
            "`passive-doc -> reference/missing.md`\n"
            "`passive-doc -> ../operation-skill/reference/x.md`\n"
        ),
    )
    result = check_cross_references(discover_workspace(root))
    assert rules(result) == ["REF-001"] * 6
    messages = " ".join(item.message for item in result)
    assert "does not exist" in messages
    assert "not passive" in messages
    assert "metadata is invalid" in messages
    assert "name does not match" in messages
    assert "escapes" in messages


def test_cross_references_ignore_unrecognized_inline_code(
    tmp_path: Path,
) -> None:
    """Arbitrary mentions, non-canonical destinations, and fenced spans pass."""
    write_passive_target(tmp_path)
    root = write_skill(
        tmp_path,
        body=(
            "\n1. Apply the rule.\n\n"
            "Load `passive-doc` for context.\n"
            "See `see passive-doc -> reference/details.md` for prose.\n"
            "See `passive-doc -> notes.txt` for a plain path.\n"
            "See `a -> b -> reference/x.md` for a chain.\n"
            "See `passive-doc -> #` for an empty fragment.\n\n"
            "```text\npassive-doc -> reference/missing.md\n```\n"
        ),
    )
    result = check_cross_references(discover_workspace(root))
    assert result == []


def test_cross_references_handle_an_unreadable_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable target skill entrypoint fails closed."""
    target = write_passive_target(tmp_path)
    root = write_skill(
        tmp_path,
        body=(
            "\n1. Apply the rule.\n\n"
            "Read `passive-doc -> reference/details.md`.\n"
        ),
    )
    blocked = (target / "SKILL.md").resolve()
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    result = check_cross_references(discover_workspace(root))
    assert rules(result) == ["REF-001"]
    assert "does not exist" in result[0].message


def test_cross_references_reject_target_outside_inventory(
    tmp_path: Path,
) -> None:
    """A target skill root must resolve inside the skills inventory."""
    outside = tmp_path / "outside-skill"
    outside.mkdir()
    (outside / "SKILL.md").write_text(
        "---\nname: passive-doc\ndescription: Reference\n"
        "class: documentation\nselection:\n  role: reference\n"
        "  tags:\n    topics:\n    - docs\n---\nReference.\n",
        encoding="utf-8",
    )
    (outside / "reference").mkdir()
    (outside / "reference" / "details.md").write_text(
        "# Details\n", encoding="utf-8"
    )
    inventory = tmp_path / "skills"
    inventory.mkdir()
    (inventory / "passive-doc").symlink_to(outside, target_is_directory=True)
    source = write_skill(
        tmp_path,
        name="source",
        body=(
            "\n1. Apply the rule.\n\n"
            "Read `passive-doc -> reference/details.md`.\n"
        ),
    )
    result = check_cross_references(discover_workspace(source))
    assert rules(result) == ["REF-001"]
    assert "does not exist" in result[0].message


def test_cross_references_reject_internal_alias_to_other_skill(
    tmp_path: Path,
) -> None:
    """An internal alias cannot select another skill by the alias name."""
    real = write_passive_target(tmp_path, name="real-doc")
    (tmp_path / "skills" / "alias-doc").symlink_to(
        real, target_is_directory=True
    )
    source = write_skill(
        tmp_path,
        name="source",
        body=(
            "\n1. Apply the rule.\n\n"
            "Read `alias-doc -> reference/details.md`.\n"
        ),
    )
    result = check_cross_references(discover_workspace(source))
    assert rules(result) == ["REF-001"]
    assert "does not match its directory" in result[0].message


def test_cross_references_reject_escaping_target_entrypoint(
    tmp_path: Path,
) -> None:
    """A target entrypoint symlink must stay inside the target skill root."""
    target = write_passive_target(tmp_path)
    outside = tmp_path / "outside-entry.md"
    outside.write_text(
        "---\nname: passive-doc\ndescription: Reference\n"
        "class: documentation\nselection:\n  role: reference\n"
        "  tags:\n    topics:\n    - docs\n---\nReference.\n",
        encoding="utf-8",
    )
    entrypoint = target / "SKILL.md"
    entrypoint.unlink()
    entrypoint.symlink_to(outside)
    source = write_skill(
        tmp_path,
        name="source",
        body=(
            "\n1. Apply the rule.\n\n"
            "Read `passive-doc -> reference/details.md`.\n"
        ),
    )
    result = check_cross_references(discover_workspace(source))
    assert rules(result) == ["REF-001"]
    assert "does not exist" in result[0].message


def test_cross_references_report_unreadable_documents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable scoped document is a REF-001 failure."""
    write_passive_target(tmp_path)
    root = write_skill(
        tmp_path,
        files={"reference/details.md": "# Details\n"},
        body="\n1. Apply the rule.\n",
    )
    workspace = discover_workspace(root)
    blocked = (root / "reference" / "details.md").resolve()
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    result = check_cross_references(workspace)
    assert rules(result) == ["REF-001"]
    assert "could not be read" in result[0].message
