"""Hermetic unit tests for lib.skill_validator scope, rules, and engine."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
import yaml

from lib.skill_validator import (
    EXTERNAL_RULES,
    IMPLEMENTED_RULES,
    REVIEW_ONLY_RULES,
    Diagnostic,
    LinkResolution,
    LinkStatus,
    LoadedDocument,
    ParsedEntrypoint,
    RuleId,
    Severity,
    SkillWorkspace,
    analyze_routes,
    check_body_nonempty,
    check_cross_references,
    check_disclosure_routes,
    check_frontmatter,
    check_link_closure,
    check_links,
    check_no_stray_scripts,
    check_passive_role,
    check_step_shape,
    default_skills_root,
    discover_workspace,
    is_excluded_path,
    is_markdown_file,
    iter_canonical_references,
    parse_entrypoint,
    parse_entrypoint_text,
    resolve_link,
    sort_diagnostics,
    validate_skill_workspace,
    validate_workspace,
)
from lib.skill_validator import frontmatter as frontmatter_mod
from lib.skill_validator import links as links_mod
from lib.skill_validator import routes as routes_mod

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _metadata(
    name: str = "demo",
    *,
    class_name: str = "operation",
    role: str = "owner",
    description: str = "Use when testing skill validation rules.",
    supports: list[str] | None = None,
) -> dict[str, object]:
    selection: dict[str, object] = {
        "role": role,
        "tags": {"actions": ["validate"]},
    }
    if supports is not None:
        selection["supports"] = supports
    return {
        "name": name,
        "description": description,
        "class": class_name,
        "selection": selection,
    }


def _render_skill_md(
    metadata: dict[str, object],
    body: str,
    *,
    newline: str = "\n",
) -> str:
    header = yaml.safe_dump(metadata, sort_keys=False).replace("\n", newline)
    body_text = body.replace("\n", newline)
    return f"---{newline}{header}---{newline}{body_text}"


def _write_skill(
    root: Path,
    *,
    name: str | None = None,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    files: dict[str, str] | None = None,
    raw_entrypoint: str | None = None,
    metadata: dict[str, object] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    effective_name = name if name is not None else root.name
    if raw_entrypoint is not None:
        (root / "SKILL.md").write_text(raw_entrypoint, encoding="utf-8")
    else:
        meta = (
            metadata
            if metadata is not None
            else _metadata(effective_name, class_name=class_name, role=role)
        )
        default_body = (
            "\n1. Execute the documented check.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference documentation.\n"
        )
        (root / "SKILL.md").write_text(
            _render_skill_md(meta, default_body if body is None else body),
            encoding="utf-8",
        )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestDiagnostics:
    def test_as_dict_and_deterministic_sorting(self) -> None:
        d_no_line = Diagnostic(
            rule=RuleId.FM_001,
            severity=Severity.ERROR,
            message="missing header",
            path="SKILL.md",
        )
        d_line = Diagnostic(
            rule=RuleId.LINK_001,
            severity=Severity.ERROR,
            message="broken link",
            path="SKILL.md",
            line=12,
        )
        assert d_no_line.as_dict() == {
            "rule": "FM-001",
            "severity": "error",
            "message": "missing header",
            "path": "SKILL.md",
        }
        assert d_line.as_dict() == {
            "rule": "LINK-001",
            "severity": "error",
            "message": "broken link",
            "path": "SKILL.md",
            "line": 12,
        }

        d_other = Diagnostic(
            rule=RuleId.FM_001,
            severity=Severity.ERROR,
            message="another issue",
            path="SKILL.md",
            line=3,
        )
        ordered = sort_diagnostics([d_line, d_other, d_no_line])
        assert ordered == (d_no_line, d_other, d_line)


class TestScopeDiscovery:
    def test_markdown_and_exclusion_predicates(self, tmp_path: Path) -> None:
        root = tmp_path / "skill"
        root.mkdir()
        assert is_markdown_file(root / "SKILL.md")
        assert is_markdown_file(root / "NOTES.MD")
        assert not is_markdown_file(root / "notes.txt")

        assert is_excluded_path(tmp_path / "outside.md", root)
        assert is_excluded_path(root / ".git" / "doc.md", root)
        assert is_excluded_path(root / "node_modules" / "pkg" / "README.md", root)
        assert is_excluded_path(root / "TEMPLATES" / "stub.md", root)
        assert is_excluded_path(root / "reference" / "api.generated.md", root)
        assert is_excluded_path(root / "reference" / "draft.template.md", root)
        assert not is_excluded_path(root / "reference" / "guide.md", root)

    def test_workspace_model_display_and_read_document_fallbacks(
        self,
        tmp_path: Path,
    ) -> None:
        root = _write_skill(
            tmp_path / "skills" / "demo",
            files={"reference/extra.md": "# Extra\n"},
        )
        entrypoint = (root / "SKILL.md").resolve()
        extra = (root / "reference" / "extra.md").resolve()

        # Construct directly with default loaded_documents to cover default factory.
        ws = SkillWorkspace(
            root=root.resolve(),
            entrypoint=entrypoint,
            documents=(entrypoint, extra),
            entrypoint_document=LoadedDocument(path=entrypoint, text="cached-entry"),
        )
        assert ws.disclosure_documents == (extra,)
        assert ws.display(extra) == "reference/extra.md"
        assert (
            ws.display(tmp_path / "outside.md") == (tmp_path / "outside.md").as_posix()
        )
        assert ws.read_document(entrypoint).text == "cached-entry"
        assert ws.read_document(extra).text == "# Extra\n"

    def test_discover_workspace_pruning_symlinks_and_ancestors(
        self,
        tmp_path: Path,
    ) -> None:
        # Nonexistent target directory produces empty document selection.
        missing_ws = discover_workspace(tmp_path / "does-not-exist")
        assert missing_ws.documents == ()
        assert missing_ws.read_document(missing_ws.entrypoint).text is None

        # Loose file with no SKILL.md ancestor resolves to its parent directory.
        loose_dir = tmp_path / "loose" / "nested"
        loose_dir.mkdir(parents=True)
        loose_file = loose_dir / "note.md"
        loose_file.write_text("# Loose\n", encoding="utf-8")
        loose_ws = discover_workspace(loose_file)
        assert loose_ws.root == loose_dir.resolve()

        # Ancestor with escaping SKILL.md symlink is skipped when discovering from file.
        outside_skill = tmp_path / "outside_skill.md"
        outside_skill.write_text("# External\n", encoding="utf-8")
        tricky_parent = tmp_path / "tricky"
        tricky_child = tricky_parent / "sub"
        tricky_child.mkdir(parents=True)
        (tricky_parent / "SKILL.md").symlink_to(outside_skill)
        child_doc = tricky_child / "doc.md"
        child_doc.write_text("# Child\n", encoding="utf-8")
        assert discover_workspace(child_doc).root == tricky_child.resolve()

        # Full workspace exercising os.walk pruning, duplicate symlink, dangling link,
        # non-markdown file, excluded suffix, escaping link, and symlink loop.
        root = _write_skill(
            tmp_path / "skills" / "demo",
            files={
                "reference/guide.md": "# Guide\n",
                "reference/skip.generated.md": "# Gen\n",
                "reference/plain.txt": "plain\n",
                ".git/ignored.md": "# Git\n",
                "node_modules/pkg/ignored.md": "# Node\n",
            },
        )
        (root / "reference" / "alias.md").symlink_to(root / "SKILL.md")
        (root / "reference" / "dangling.md").symlink_to(root / "reference" / "gone.md")
        (root / "reference" / "escape.md").symlink_to(outside_skill)
        loop_a = root / "reference" / "loop_a.md"
        loop_b = root / "reference" / "loop_b.md"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)

        # Discover via a nested file inside the skill workspace.
        ws = discover_workspace(root / "reference" / "guide.md")
        assert ws.root == root.resolve()
        rel_docs = [ws.display(doc) for doc in ws.documents]
        assert rel_docs == ["SKILL.md", "reference/guide.md"]

        # Escaping SKILL.md symlink stays anchored lexically as SKILL.md.
        esc_root = tmp_path / "skills" / "esc"
        esc_root.mkdir(parents=True)
        (esc_root / "SKILL.md").symlink_to(outside_skill)
        esc_ws = discover_workspace(esc_root)
        assert esc_ws.display(esc_ws.entrypoint) == "SKILL.md"
        assert esc_ws.read_document(esc_ws.entrypoint).text is None

        # Symlink-loop SKILL.md falls back to lexical entrypoint safely.
        loop_root = tmp_path / "skills" / "loop-entry"
        loop_root.mkdir(parents=True)
        (loop_root / "SKILL.md").symlink_to(loop_root / "SKILL.md")
        loop_ws = discover_workspace(loop_root)
        assert loop_ws.display(loop_ws.entrypoint) == "SKILL.md"
        assert loop_ws.read_document(loop_ws.entrypoint).text is None


class TestFrontmatterStepAndRoleRules:
    def test_bug8_crlf_and_non_closing_dash_line(self, tmp_path: Path) -> None:
        # CRLF frontmatter + a line beginning with `---anything` inside a quoted value
        # must parse cleanly and not falsely terminate frontmatter.
        raw_crlf = (
            "---\r\n"
            "name: crlf-skill\r\n"
            'description: "Use when parsing CRLF frontmatter."\r\n'
            "class: operation\r\n"
            "selection:\r\n"
            "  role: owner\r\n"
            "  tags:\r\n"
            "    actions:\r\n"
            "      - validate\r\n"
            "metadata:\r\n"
            '  note: "first\r\n---not-a-fence\r\nsecond"\r\n'
            "---\r\n"
            "\r\n"
            "1. Execute step.\r\n"
        )
        parsed = parse_entrypoint_text(raw_crlf)
        assert parsed.error is None
        assert parsed.profile is not None
        assert parsed.profile.name == "crlf-skill"
        assert parsed.data is not None
        assert parsed.data["metadata"] == {"note": "first ---not-a-fence second"}

        root = _write_skill(
            tmp_path / "skills" / "crlf-skill",
            raw_entrypoint=raw_crlf,
        )
        ws = discover_workspace(root)
        assert check_frontmatter(ws) == []
        assert check_body_nonempty(ws) == []
        assert check_step_shape(ws) == []
        assert check_passive_role(ws) == []

    def test_parse_entrypoint_and_bug5_non_utf8_fm001(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Unclosed frontmatter -> FrontmatterError.
        unclosed = parse_entrypoint_text("---\nname: demo\n")
        assert unclosed.error is not None
        assert unclosed.body is None

        # Missing leading '---'.
        no_fence = parse_entrypoint_text("# Just markdown\n")
        assert no_fence.error == "frontmatter must start with '---'"
        assert no_fence.data is None
        assert no_fence.body == "# Just markdown\n"

        # parse_entrypoint with valid file, explicit root, and unreadable non-UTF-8.
        root = _write_skill(tmp_path / "skills" / "demo")
        assert parse_entrypoint(root / "SKILL.md") is not None
        assert parse_entrypoint(root / "SKILL.md", root=root) is not None
        assert parse_entrypoint(root / "MISSING.md", root=root) is None

        # BUG-5: non-UTF-8 bytes in SKILL.md emit FM-001 with line=None (never crash).
        bad_root = tmp_path / "skills" / "bad-bytes"
        bad_root.mkdir(parents=True)
        (bad_root / "SKILL.md").write_bytes(b"\xff\xfe\xfd")
        bad_ws = discover_workspace(bad_root)
        fm_diags = check_frontmatter(bad_ws)
        assert len(fm_diags) == 1
        assert fm_diags[0].rule is RuleId.FM_001
        assert fm_diags[0].line is None
        assert "could not be read" in fm_diags[0].message
        assert check_body_nonempty(bad_ws) == []
        assert check_step_shape(bad_ws) == []
        assert check_passive_role(bad_ws) == []

        # Frontmatter parse error emitted as FM-001.
        err_root = _write_skill(
            tmp_path / "skills" / "no-fm",
            raw_entrypoint="# Missing frontmatter\n",
        )
        err_diags = check_frontmatter(discover_workspace(err_root))
        assert len(err_diags) == 1
        assert err_diags[0].rule is RuleId.FM_001

        # Defensive guard: parsed.error is None and parsed.data is None.
        def _null_data(_ws: SkillWorkspace) -> ParsedEntrypoint:
            return ParsedEntrypoint(
                text="",
                data=None,
                profile=None,
                profile_error=None,
                body="",
                body_offset=0,
                error=None,
            )

        monkeypatch.setattr(
            frontmatter_mod,
            "_parse_workspace_entrypoint",
            _null_data,
        )
        guard_diags = check_frontmatter(discover_workspace(root))
        assert len(guard_diags) == 1
        assert guard_diags[0].message == "frontmatter must be a mapping"

    def test_frontmatter_schema_profile_error_and_name_mismatch(
        self,
        tmp_path: Path,
    ) -> None:
        # Missing required root field (empty issue.path) + invalid nested field
        # (non-empty issue.path) + directory name mismatch.
        bad_meta: dict[str, object] = {
            "name": "wrong-name",
            "class": "operation",
            "selection": {"role": "invalid-role", "tags": {"actions": ["run"]}},
        }
        r1 = _write_skill(tmp_path / "skills" / "actual-name", metadata=bad_meta)
        d1 = check_frontmatter(discover_workspace(r1))
        assert any("description" in d.message for d in d1)
        assert any("selection.role:" in d.message for d in d1)
        assert any("does not match directory 'actual-name'" in d.message for d in d1)

        # Passes Draft-2020-12 selection schema, but fails normalize_skill_metadata
        # via self-support in selection.supports.
        self_support = _metadata("self-sup", supports=["self-sup"])
        r2 = _write_skill(tmp_path / "skills" / "self-sup", metadata=self_support)
        d2 = check_frontmatter(discover_workspace(r2))
        assert len(d2) == 1
        assert "selection profile is invalid:" in d2[0].message

    def test_body_step_shape_and_passive_role_rules(self, tmp_path: Path) -> None:
        # BODY-001: whitespace-only body.
        empty_root = _write_skill(tmp_path / "skills" / "empty-body", body="\n   \n")
        empty_ws = discover_workspace(empty_root)
        assert [d.rule for d in check_body_nonempty(empty_ws)] == [RuleId.BODY_001]

        # STEP-001: active class with numbered steps only in fenced code / comments /
        # inline code still fails STEP-001.
        masked_body = (
            "\n```markdown\n1. Code fence step\n```\n"
            "<!-- 2. Comment step -->\n"
            "Inline `3. Inline step` only.\n"
        )
        active_no_steps = _write_skill(
            tmp_path / "skills" / "active-no-steps",
            class_name="operation",
            role="owner",
            body=masked_body,
        )
        s_active = check_step_shape(discover_workspace(active_no_steps))
        assert [d.rule for d in s_active] == [RuleId.STEP_001]

        # STEP-001: passive class with numbered step emits STEP-001 with line number.
        passive_with_step = _write_skill(
            tmp_path / "skills" / "passive-step",
            class_name="documentation",
            role="reference",
            body="\nIntro paragraph.\n\n1. Forbidden step.\n",
        )
        s_passive = check_step_shape(discover_workspace(passive_with_step))
        assert len(s_passive) == 1
        assert s_passive[0].rule is RuleId.STEP_001
        assert s_passive[0].line is not None
        assert s_passive[0].line > 1

        # STEP-001 fallback resolution when profile is None:
        # 1) data is None (no frontmatter) -> []
        no_fm = _write_skill(
            tmp_path / "skills" / "step-no-fm",
            raw_entrypoint="1. Step without frontmatter\n",
        )
        assert check_step_shape(discover_workspace(no_fm)) == []
        # 2) non-string class -> []
        non_str_cls = _write_skill(
            tmp_path / "skills" / "step-int-cls",
            metadata={"name": "step-int-cls", "class": 123},
        )
        assert check_step_shape(discover_workspace(non_str_cls)) == []
        # 3) unknown string class -> []
        unknown_cls = _write_skill(
            tmp_path / "skills" / "step-bad-cls",
            metadata={"name": "step-bad-cls", "class": "unknown-class"},
        )
        assert check_step_shape(discover_workspace(unknown_cls)) == []
        # 4) valid string class with invalid selection (profile is None) -> checked!
        fallback_cls = _write_skill(
            tmp_path / "skills" / "step-fallback",
            metadata={"name": "step-fallback", "class": "operation"},
            body="\nNo numbered steps here.\n",
        )
        assert [d.rule for d in check_step_shape(discover_workspace(fallback_cls))] == [
            RuleId.STEP_001
        ]

        # ROLE-001: passive class with non-reference role fails.
        bad_role = _write_skill(
            tmp_path / "skills" / "bad-role",
            class_name="planning",
            role="owner",
            body="\nPlanning reference.\n",
        )
        assert [d.rule for d in check_passive_role(discover_workspace(bad_role))] == [
            RuleId.ROLE_001
        ]


class TestLinksReferencesRoutesAndScripts:
    def test_links_resolution_and_bug5_non_utf8_link001(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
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

        # Symlink loop hits resolve_link OSError/RuntimeError branch.
        loop_path = root / "reference" / "loop.md"
        loop_path.symlink_to(loop_path)
        assert (
            resolve_link(root / "SKILL.md", root / "reference" / "loop.md", root).status
            is LinkStatus.ESCAPED
        )
        # Directory target is reported as MISSING (not a regular file).
        assert (
            resolve_link(
                root / "SKILL.md", (root / "reference").relative_to(root), root
            ).status
            is LinkStatus.MISSING
        )

        # BUG-5: non-UTF-8 disclosure document emits LINK-001 with line=None.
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

        # Exhaustiveness guard: unexpected LinkStatus triggers assert_never.
        def _bogus_resolve(
            _source: Path,
            _target: Path,
            _root: Path,
        ) -> LinkResolution:
            return LinkResolution(
                status=cast("LinkStatus", "unexpected"),
                path=None,
            )

        monkeypatch.setattr(links_mod, "resolve_link", _bogus_resolve)
        with pytest.raises(AssertionError):
            check_links(ws)

    def test_cross_references_grammar_roots_and_target_checks(
        self,
        tmp_path: Path,
    ) -> None:
        # Grammar edge cases.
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

        # default_skills_root: "skills" parent, sibling "skills/", or parent fallback.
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

        # Build inventory with every target condition.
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

        # Target with no SKILL.md, unreadable SKILL.md, invalid metadata, name mismatch,
        # and active class.
        (inv / "no-entry").mkdir()
        (inv / "bad-bytes").mkdir()
        (inv / "bad-bytes" / "SKILL.md").write_bytes(b"\xff\xfe")
        _write_skill(
            inv / "bad-meta", raw_entrypoint="---\nname: bad-meta\n---\nBody\n"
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
        # Non-UTF-8 doc in workspace also reports REF-001 with line=None.
        (src_root / "reference").mkdir()
        (src_root / "reference" / "corrupt.md").write_bytes(b"\xff\xfe")

        ws = discover_workspace(src_root)
        # Test both inferred and explicit skills_root.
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

    def test_routes_analysis_and_check_disclosure_routes(self, tmp_path: Path) -> None:
        root = _write_skill(
            tmp_path / "skills" / "route-demo",
            body=(
                "\n1. Follow [index](reference/index.md), [self](SKILL.md), "
                "[web](https://example.com), [missing](reference/gone.md), "
                "[txt](reference/data.txt), [excl](templates/t.md), "
                "[badidx](reference/bad_index.md).\n"
                "Soft: `reference/soft_only.md`, ` `, `not-a-file`, "
                "`passive-doc -> reference/x.md`.\n"
            ),
            files={
                "reference/index.md": (
                    "# Index\nBack to [entry](../SKILL.md) and [detail](detail.md).\n"
                ),
                "reference/detail.md": "# Detail\n",
                "reference/soft_only.md": "# Soft only\n",
                "reference/candidate.md": "# Candidate\n",
                "reference/data.txt": "plain\n",
                "templates/t.md": "# Template\n",
            },
        )
        # Non-UTF-8 direct index document exercises _document_edges loaded.text is None.
        (root / "reference" / "bad_index.md").write_bytes(b"\xff\xfe")

        # Symlink loop exercises _permitted_edge source.resolve() error and
        # _required_path path.resolve() error.
        loop_src = root / "reference" / "loop_src.md"
        loop_src.symlink_to(loop_src)

        ws = discover_workspace(root)
        assert (
            routes_mod._permitted_edge(ws, loop_src, "detail.md") is None  # pyright: ignore[reportPrivateUsage]
        )

        evidence = analyze_routes(ws)
        assert (root / "reference" / "index.md").resolve() in evidence.direct
        assert (root / "reference" / "detail.md").resolve() in evidence.indexed
        assert (root / "reference" / "soft_only.md").resolve() in evidence.soft_direct
        assert (root / "reference" / "soft_only.md").resolve() in evidence.candidates
        assert (root / "reference" / "candidate.md").resolve() in evidence.candidates
        assert evidence.soft_references == ("reference/x.md",)

        # Entrypoint unreadable returns empty direct/indexed evidence safely.
        unreadable_root = tmp_path / "skills" / "route-unreadable"
        unreadable_root.mkdir(parents=True)
        (unreadable_root / "SKILL.md").write_bytes(b"\xff\xfe")
        unreadable_ev = analyze_routes(discover_workspace(unreadable_root))
        assert unreadable_ev.direct == ()
        assert unreadable_ev.indexed == ()

        # check_disclosure_routes:
        # - satisfied direct & two-hop (with #fragment and absolute path)
        # - unrouted required detail (soft_only.md) emits ERROR and suppresses WARNING
        # - unpermitted required details (missing, excluded, symlink loop) emit ERROR
        # - unrouted candidate.md emits advisory WARNING
        diags = check_disclosure_routes(
            ws,
            required_details=(
                "reference/index.md#top",
                (root / "reference" / "detail.md").resolve(),
                "reference/soft_only.md",
                "reference/missing.md",
                "templates/t.md",
                "reference/loop_src.md",
            ),
        )
        errors = [d for d in diags if d.severity is Severity.ERROR]
        warnings = [d for d in diags if d.severity is Severity.WARNING]
        assert any(
            d.path == "reference/soft_only.md" and "no route witness" in d.message
            for d in errors
        )
        assert sum("not a permitted document" in d.message for d in errors) == 3
        assert all(d.path != "reference/soft_only.md" for d in warnings)
        assert any(d.path == "reference/candidate.md" for d in warnings)

    def test_script_001_pruning_templates_and_engine_orchestration(
        self,
        tmp_path: Path,
    ) -> None:
        # Nonexistent workspace root returns no SCRIPT-001 diagnostics.
        assert check_no_stray_scripts(discover_workspace(tmp_path / "missing")) == []

        root = _write_skill(
            tmp_path / "skills" / "script-demo",
            files={
                "helper.py": "print('bad')\n",
                "sub/run.sh": "echo bad\n",
                "templates/starter.sh.tmpl": "echo allowed\n",
                ".git/hook.py": "print('pruned')\n",
                "node_modules/pkg/index.js": "console.log('pruned')\n",
                "__pycache__/cached.py": "print('pruned')\n",
            },
        )
        # Non-file entry ending in .py (directory + broken symlink) is ignored.
        (root / "dir_named.py").mkdir()
        (root / "broken.py").symlink_to(root / "does_not_exist.py")

        ws = discover_workspace(root)
        script_diags = check_no_stray_scripts(ws)
        assert [d.path for d in script_diags] == ["helper.py", "sub/run.sh"]
        assert all(d.rule is RuleId.SCRIPT_001 for d in script_diags)

        # Full engine orchestration via validate_workspace and validate_skill_workspace.
        assert len(IMPLEMENTED_RULES) == 8
        assert "PLACE-001" in EXTERNAL_RULES
        assert "H1-001" in REVIEW_ONLY_RULES

        all_diags = validate_skill_workspace(root)
        assert all_diags == validate_workspace(ws)
        assert [d.rule for d in all_diags] == [RuleId.SCRIPT_001, RuleId.SCRIPT_001]
