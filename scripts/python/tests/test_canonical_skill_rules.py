"""Focused tests for the canonical Python skill rule engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from lib.skill_validator import canonical
from lib.skill_validator.canonical import (
    EXTERNAL_RULES,
    IMPLEMENTED_RULES,
    REVIEW_ONLY_RULES,
    analyze_routes,
    check_body_nonempty,
    check_cross_references,
    check_disclosure_routes,
    check_frontmatter,
    check_link_closure,
    check_passive_role,
    check_step_shape,
    discover_workspace,
    sort_diagnostics,
    validate_skill_workspace,
)
from lib.skill_validator.canonical.diagnostics import Diagnostic
from lib.skill_validator.canonical.links import resolve_link
from lib.skill_validator.canonical.markdown import local_relative_path
from lib.skill_validator.canonical.scope import (
    display_path,
    is_excluded_path,
    is_markdown_file,
    read_text,
)

pytestmark = pytest.mark.unit


def profile_data(
    name: str,
    *,
    class_name: str = "operation",
    role: str = "owner",
    description: str = "Use when validating a demo skill",
    tags: dict[str, list[str]] | None = None,
    selection: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one valid skill metadata profile for fixtures."""
    data: dict[str, Any] = {
        "name": name,
        "description": description,
        "class": class_name,
        "selection": selection
        if selection is not None
        else {
            "role": role,
            "tags": tags or {"actions": ["validate"]},
        },
    }
    return data


def write_skill(
    tmp_path: Path,
    name: str = "demo",
    *,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    files: dict[str, str] | None = None,
    data: dict[str, Any] | None = None,
    description: str = "Use when validating a demo skill",
) -> Path:
    """Write one skill workspace fixture and return its root."""
    root = tmp_path / "skills" / name
    root.mkdir(parents=True)
    if body is None:
        body = (
            "\n1. Apply the canonical rule.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference material.\n"
        )
    metadata = data or profile_data(
        name,
        class_name=class_name,
        role=role,
        description=description,
    )
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---" + body,
        encoding="utf-8",
    )
    for relative, content in (files or {}).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def rules(values: list[Diagnostic] | tuple[Diagnostic, ...]) -> list[str]:
    """Return diagnostic rule identifiers."""
    return [value.rule for value in values]


# ---------------------------------------------------------------------------
# FM-001
# ---------------------------------------------------------------------------


def test_frontmatter_accepts_a_valid_profile(tmp_path: Path) -> None:
    """A valid profile and directory identity produce no FM-001 result."""
    root = write_skill(tmp_path)
    assert check_frontmatter(discover_workspace(root)) == []


def test_frontmatter_rejects_invalid_class_and_schema_paths(
    tmp_path: Path,
) -> None:
    """Schema violations name their JSON path."""
    root = write_skill(tmp_path, data=profile_data("demo"))
    text = (root / "SKILL.md").read_text(encoding="utf-8")
    (root / "SKILL.md").write_text(
        text.replace("class: operation", "class: nonsense"),
        encoding="utf-8",
    )
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "class" in result[0].message


def test_frontmatter_rejects_name_directory_mismatch(
    tmp_path: Path,
) -> None:
    """A canonical name that differs from the directory fails FM-001."""
    root = write_skill(
        tmp_path,
        data=profile_data("different-name"),
    )
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "does not match directory" in result[0].message


def test_frontmatter_rejects_missing_and_malformed(
    tmp_path: Path,
) -> None:
    """Missing delimiters, bad YAML, and non-mapping data fail closed."""
    missing = tmp_path / "skills" / "missing"
    missing.mkdir(parents=True)
    assert (
        "could not be read"
        in check_frontmatter(discover_workspace(missing))[0].message
    )

    no_delimiter = tmp_path / "skills" / "no-delimiter"
    no_delimiter.mkdir(parents=True)
    (no_delimiter / "SKILL.md").write_text("# Body only\n", encoding="utf-8")
    assert (
        "must start"
        in check_frontmatter(discover_workspace(no_delimiter))[0].message
    )

    no_close = tmp_path / "skills" / "no-close"
    no_close.mkdir(parents=True)
    (no_close / "SKILL.md").write_text(
        "---\nname: no-close\n", encoding="utf-8"
    )
    assert (
        "closing delimiter"
        in check_frontmatter(discover_workspace(no_close))[0].message
    )

    bad_yaml = tmp_path / "skills" / "bad-yaml"
    bad_yaml.mkdir(parents=True)
    (bad_yaml / "SKILL.md").write_text(
        "---\nname: [broken\n---\n1. Work.\n", encoding="utf-8"
    )
    assert (
        "YAML parse error"
        in check_frontmatter(discover_workspace(bad_yaml))[0].message
    )

    non_mapping = tmp_path / "skills" / "non-mapping"
    non_mapping.mkdir(parents=True)
    (non_mapping / "SKILL.md").write_text(
        "---\n- one\n- two\n---\n1. Work.\n", encoding="utf-8"
    )
    assert (
        "must be a mapping"
        in check_frontmatter(discover_workspace(non_mapping))[0].message
    )


def test_frontmatter_reports_semantic_profile_errors(
    tmp_path: Path,
) -> None:
    """Metadata semantics outside the schema still fail FM-001."""
    data = profile_data(
        "demo",
        selection={
            "role": "owner",
            "tags": {"actions": ["validate"]},
            "supports": ["demo"],
        },
    )
    root = write_skill(tmp_path, data=data)
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "cannot contain the skill itself" in result[0].message


def test_frontmatter_reports_root_schema_errors(tmp_path: Path) -> None:
    """A root-level required-field error omits a JSON path prefix."""
    data = profile_data("demo")
    del data["description"]
    root = write_skill(tmp_path, data=data)
    result = check_frontmatter(discover_workspace(root))
    assert rules(result) == ["FM-001"]
    assert "required" in result[0].message
    assert not result[0].message.startswith(": ")


def test_frontmatter_handles_unreadable_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable entrypoint is an FM-001 failure."""
    root = write_skill(tmp_path)
    workspace = discover_workspace(root)
    blocked = workspace.entrypoint
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    result = check_frontmatter(workspace)
    assert rules(result) == ["FM-001"]
    assert "could not be read" in result[0].message


# ---------------------------------------------------------------------------
# BODY-001, STEP-001, ROLE-001
# ---------------------------------------------------------------------------


def test_body_requires_nonempty_content(tmp_path: Path) -> None:
    """Whitespace-only bodies fail BODY-001; text passes."""
    root = write_skill(tmp_path, body="\n   \n")
    result = check_body_nonempty(discover_workspace(root))
    assert rules(result) == ["BODY-001"]

    good = write_skill(tmp_path, name="good", body="\nReference.\n")
    assert check_body_nonempty(discover_workspace(good)) == []


def test_step_shape_follows_the_entrypoint_class(tmp_path: Path) -> None:
    """Active classes need numbered steps; passive classes forbid them."""
    operation = write_skill(tmp_path, name="operation", body="\nNo steps.\n")
    assert rules(check_step_shape(discover_workspace(operation))) == [
        "STEP-001"
    ]

    with_paren = write_skill(
        tmp_path, name="paren", body="\n1) Apply the rule.\n"
    )
    assert check_step_shape(discover_workspace(with_paren)) == []

    documentation = write_skill(
        tmp_path,
        name="documentation",
        class_name="documentation",
        role="reference",
        body="\n1. This is not allowed.\n",
    )
    result = check_step_shape(discover_workspace(documentation))
    assert rules(result) == ["STEP-001"]
    assert result[0].line is not None
    assert result[0].line > 1


def test_step_shape_ignores_code_and_comments(tmp_path: Path) -> None:
    """Numbered markers in code, comments, and code spans do not count."""
    fenced = write_skill(
        tmp_path,
        name="fenced",
        body="\n```text\n1. Not a step.\n```\n",
    )
    assert rules(check_step_shape(discover_workspace(fenced))) == ["STEP-001"]

    commented = write_skill(
        tmp_path,
        name="commented",
        body="\n<!--\n1. Hidden.\n-->\n",
    )
    assert rules(check_step_shape(discover_workspace(commented))) == [
        "STEP-001"
    ]

    inline = write_skill(
        tmp_path,
        name="inline",
        body="\nUse `1. text` as an example.\n",
    )
    assert rules(check_step_shape(discover_workspace(inline))) == ["STEP-001"]


def test_step_shape_uses_raw_class_when_schema_is_invalid(
    tmp_path: Path,
) -> None:
    """A valid class still drives step shape when other schema fields fail."""
    data = profile_data("demo")
    del data["description"]
    root = write_skill(tmp_path, data=data, body="\nNo steps.\n")
    assert rules(check_step_shape(discover_workspace(root))) == ["STEP-001"]

    invalid = write_skill(tmp_path, name="invalid-class", body="\nNo steps.\n")
    text = (invalid / "SKILL.md").read_text(encoding="utf-8")
    (invalid / "SKILL.md").write_text(
        text.replace("class: operation", "class: nonsense"),
        encoding="utf-8",
    )
    assert check_step_shape(discover_workspace(invalid)) == []


def test_step_shape_allows_explanatory_lists_in_references(
    tmp_path: Path,
) -> None:
    """Reference documents may carry explanatory numbered lists."""
    root = write_skill(
        tmp_path,
        name="passive",
        class_name="planning",
        role="reference",
        body="\nPlanning reference.\n",
        files={"reference/details.md": "1. Explain the data.\n"},
    )
    assert check_step_shape(discover_workspace(root)) == []


def test_body_and_shape_skip_an_unreadable_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Body, step, and role checks defer to FM-001 on an unreadable file."""
    root = write_skill(tmp_path)
    workspace = discover_workspace(root)
    blocked = workspace.entrypoint
    original = Path.read_text

    def reject(self: Path, *args: Any, **kwargs: Any) -> str:
        if self == blocked:
            raise OSError("denied")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject)
    assert check_body_nonempty(workspace) == []
    assert check_step_shape(workspace) == []
    assert check_passive_role(workspace) == []


def test_passive_role_rule(tmp_path: Path) -> None:
    """Planning and documentation classes must use the reference role."""
    wrong = write_skill(
        tmp_path,
        name="wrong-role",
        class_name="documentation",
        role="owner",
        body="\nReference.\n",
    )
    result = check_passive_role(discover_workspace(wrong))
    assert rules(result) == ["ROLE-001"]

    right = write_skill(
        tmp_path,
        name="right-role",
        class_name="documentation",
        role="reference",
        body="\nReference.\n",
    )
    assert check_passive_role(discover_workspace(right)) == []

    active = write_skill(tmp_path, name="active", role="owner")
    assert check_passive_role(discover_workspace(active)) == []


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
