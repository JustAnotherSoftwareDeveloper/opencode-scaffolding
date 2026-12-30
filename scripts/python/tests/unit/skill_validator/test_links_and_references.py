"""Unit tests for lib.skill_validator LINK-001 and REF-001 checks."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
import yaml

from lib.skill_validator import (
    LinkResolution,
    LinkStatus,
    check_cross_references,
    check_link_closure,
    check_links,
    default_skills_root,
    discover_workspace,
    iter_canonical_references,
    resolve_link,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _write_skill(
    root: Path,
    *,
    name: str | None = None,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    files: dict[str, str] | None = None,
    raw_entrypoint: str | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    if raw_entrypoint is not None:
        (root / "SKILL.md").write_text(raw_entrypoint, encoding="utf-8")
    else:
        meta: dict[str, object] = {
            "name": name if name is not None else root.name,
            "description": "Use when testing skill validation rules.",
            "class": class_name,
            "selection": {"role": role, "tags": {"actions": ["validate"]}},
        }
        default_body = (
            "\n1. Execute the documented check.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference documentation.\n"
        )
        (root / "SKILL.md").write_text(
            "---\n"
            + yaml.safe_dump(meta, sort_keys=False)
            + "---\n"
            + (default_body if body is None else body),
            encoding="utf-8",
        )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestLinksAndReferences:
    def test_links_resolution_and_non_utf8_link001(self, tmp_path: Path) -> None:
        outside = tmp_path / "outside.md"
        outside.write_text("# Outside\n", encoding="utf-8")

        root = _write_skill(
            tmp_path / "skills" / "link-demo",
            body=(
                "\n1. Read [ok](reference/ok.md), [tmpl](templates/stub.txt), "
                "![img](missing.png), [web](https://example.com), "
                "[frag](#sec), [missing](reference/missing.md), "
                "[escape](../outside.md), and [sym](reference/sym_out.md).\n"
            ),
            files={
                "reference/ok.md": "# Ok\n",
                "templates/stub.txt": "template\n",
            },
        )
        (root / "reference" / "sym_out.md").symlink_to(outside)

        loop_path = root / "reference" / "loop.md"
        loop_path.symlink_to(loop_path)
        assert (
            resolve_link(root / "SKILL.md", root / "reference" / "loop.md", root).status
            is LinkStatus.ESCAPED
        )
        assert (
            resolve_link(
                root / "SKILL.md", (root / "reference").relative_to(root), root
            ).status
            is LinkStatus.MISSING
        )

        (root / "reference" / "corrupt.md").write_bytes(b"\xff\xfe\x00")
        ws = discover_workspace(root)
        diags = check_links(ws)
        assert check_link_closure(ws) == diags

        messages = [(d.path, d.line, d.message) for d in diags]
        assert any(
            path == "reference/corrupt.md"
            and line is None
            and "could not be read" in msg
            for path, line, msg in messages
        )
        assert any(
            "linked file does not exist: reference/missing.md" in msg
            for _, _, msg in messages
        )
        assert any(
            "link target escapes the skill workspace: ../outside.md" in msg
            for _, _, msg in messages
        )
        assert any(
            "link target escapes the skill workspace: reference/sym_out.md" in msg
            for _, _, msg in messages
        )

        def _bogus_resolver(
            _source: Path,
            _target: Path,
            _root: Path,
        ) -> LinkResolution:
            return LinkResolution(status=cast("LinkStatus", "unexpected"), path=None)

        with pytest.raises(AssertionError):
            check_links(ws, link_resolver=_bogus_resolver)

    def test_cross_references_grammar_roots_and_target_checks(
        self,
        tmp_path: Path,
    ) -> None:
        refs = iter_canonical_references(
            "Ignore `plain`, `a -> b -> c`, `Bad_Name -> doc.md`, "
            "`passive-doc -> #`, `passive-doc -> notes.txt`. "
            "Keep `passive-doc -> reference/details.md`, "
            "`passive-doc -> reference/details.md#sec`, and `passive-doc -> #top`."
        )
        assert [(r.skill, r.destination) for r in refs] == [
            ("passive-doc", "reference/details.md"),
            ("passive-doc", "reference/details.md#sec"),
            ("passive-doc", "#top"),
        ]

        in_skills = _write_skill(tmp_path / "repo" / "skills" / "one")
        assert (
            default_skills_root(discover_workspace(in_skills))
            == (tmp_path / "repo" / "skills").resolve()
        )

        sibling_base = tmp_path / "with-sibling"
        (sibling_base / "skills").mkdir(parents=True)
        sib_skill = _write_skill(sibling_base / "custom-skill")
        assert (
            default_skills_root(discover_workspace(sib_skill))
            == (sibling_base / "skills").resolve()
        )

        standalone = _write_skill(tmp_path / "standalone" / "alone")
        assert (
            default_skills_root(discover_workspace(standalone))
            == (tmp_path / "standalone").resolve()
        )

        inv = tmp_path / "inv" / "skills"
        inv.mkdir(parents=True)

        outside_dir = tmp_path / "outside-target"
        _write_skill(
            outside_dir,
            name="outside-target",
            class_name="documentation",
            role="reference",
        )
        (inv / "escaped-skill").symlink_to(outside_dir)

        _write_skill(
            inv / "passive-ok",
            class_name="documentation",
            role="reference",
            files={"reference/details.md": "# Details\n"},
        )
        (inv / "passive-ok" / "reference" / "esc.md").symlink_to(
            outside_dir / "SKILL.md"
        )

        (inv / "no-entry").mkdir()
        (inv / "bad-bytes").mkdir()
        (inv / "bad-bytes" / "SKILL.md").write_bytes(b"\xff\xfe")
        _write_skill(
            inv / "bad-meta",
            raw_entrypoint="---\nname: bad-meta\n---\nBody\n",
        )
        _write_skill(
            inv / "wrong-dir",
            name="other-name",
            class_name="documentation",
            role="reference",
        )
        _write_skill(inv / "active-target", class_name="operation", role="owner")

        source_body = (
            "\n1. Check references:\n"
            "- `passive-ok -> reference/details.md`\n"
            "- `passive-ok -> #section`\n"
            "- `passive-ok -> reference/missing.md`\n"
            "- `passive-ok -> ../active-target/SKILL.md`\n"
            "- `passive-ok -> reference/esc.md`\n"
            "- `missing-skill -> reference/a.md`\n"
            "- `escaped-skill -> reference/a.md`\n"
            "- `no-entry -> reference/a.md`\n"
            "- `bad-bytes -> reference/a.md`\n"
            "- `bad-meta -> reference/a.md`\n"
            "- `wrong-dir -> reference/a.md`\n"
            "- `active-target -> reference/a.md`\n"
        )
        src_root = _write_skill(inv / "caller", body=source_body)
        (src_root / "reference").mkdir()
        (src_root / "reference" / "corrupt.md").write_bytes(b"\xff\xfe")

        ws = discover_workspace(src_root)
        diags = check_cross_references(ws)
        assert check_cross_references(ws, skills_root=inv) == diags
        msgs = [d.message for d in diags]
        assert any("document could not be read" in m for m in msgs)
        assert any("referenced skill does not exist: missing-skill" in m for m in msgs)
        assert any("referenced skill does not exist: escaped-skill" in m for m in msgs)
        assert any("referenced skill does not exist: no-entry" in m for m in msgs)
        assert any("referenced skill does not exist: bad-bytes" in m for m in msgs)
        assert any("referenced skill metadata is invalid: bad-meta" in m for m in msgs)
        assert any("name does not match its directory: wrong-dir" in m for m in msgs)
        assert any(
            "not passive planning or documentation: active-target" in m for m in msgs
        )
        assert any(
            "escapes the target skill workspace: ../active-target/SKILL.md" in m
            for m in msgs
        )
        assert any(
            "escapes the target skill workspace: reference/esc.md" in m for m in msgs
        )
        assert any(
            "referenced document does not exist: reference/missing.md" in m
            for m in msgs
        )
