"""Unit tests for lib.skill_validator diagnostics and workspace scope discovery."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from lib.skill_validator import (
    Diagnostic,
    LoadedDocument,
    RuleId,
    Severity,
    SkillWorkspace,
    discover_workspace,
    is_excluded_path,
    is_markdown_file,
    sort_diagnostics,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _write_skill(
    root: Path,
    *,
    name: str | None = None,
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": name if name is not None else root.name,
        "description": "Use when testing skill validation rules.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["validate"]},
        },
    }
    (root / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(meta, sort_keys=False)
        + "---\n\n1. Execute the documented check.\n",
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
        assert sort_diagnostics([d_line, d_other, d_no_line]) == (
            d_no_line,
            d_other,
            d_line,
        )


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
        missing_ws = discover_workspace(tmp_path / "does-not-exist")
        assert missing_ws.documents == ()
        assert missing_ws.read_document(missing_ws.entrypoint).text is None

        loose_dir = tmp_path / "loose" / "nested"
        loose_dir.mkdir(parents=True)
        loose_file = loose_dir / "note.md"
        loose_file.write_text("# Loose\n", encoding="utf-8")
        assert discover_workspace(loose_file).root == loose_dir.resolve()

        outside_skill = tmp_path / "outside_skill.md"
        outside_skill.write_text("# External\n", encoding="utf-8")
        tricky_parent = tmp_path / "tricky"
        tricky_child = tricky_parent / "sub"
        tricky_child.mkdir(parents=True)
        (tricky_parent / "SKILL.md").symlink_to(outside_skill)
        child_doc = tricky_child / "doc.md"
        child_doc.write_text("# Child\n", encoding="utf-8")
        assert discover_workspace(child_doc).root == tricky_child.resolve()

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

        ws = discover_workspace(root / "reference" / "guide.md")
        assert ws.root == root.resolve()
        assert [ws.display(doc) for doc in ws.documents] == [
            "SKILL.md",
            "reference/guide.md",
        ]

        esc_root = tmp_path / "skills" / "esc"
        esc_root.mkdir(parents=True)
        (esc_root / "SKILL.md").symlink_to(outside_skill)
        esc_ws = discover_workspace(esc_root)
        assert esc_ws.display(esc_ws.entrypoint) == "SKILL.md"
        assert esc_ws.read_document(esc_ws.entrypoint).text is None

        loop_root = tmp_path / "skills" / "loop-entry"
        loop_root.mkdir(parents=True)
        (loop_root / "SKILL.md").symlink_to(loop_root / "SKILL.md")
        loop_ws = discover_workspace(loop_root)
        assert loop_ws.display(loop_ws.entrypoint) == "SKILL.md"
        assert loop_ws.read_document(loop_ws.entrypoint).text is None
