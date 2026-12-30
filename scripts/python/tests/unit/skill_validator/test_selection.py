"""Unit tests for lib.skill_validator workspace selection and require-list parsing."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from lib.skill_validator import (
    InvalidInputError,
    SelectionError,
    SkillWorkspace,
    discover_workspace,
    parse_require_list,
    resolve_effective_root,
    resolve_reference_inventory,
    resolve_skill_path,
    select_documents,
    select_workspace,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _write_valid_skill(
    root: Path,
    *,
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": root.name,
        "description": "Use when testing workspace selection.",
        "class": "operation",
        "selection": {"role": "owner", "tags": {"actions": ["validate"]}},
    }
    (root / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(meta, sort_keys=False)
        + "---\n\n1. Execute verified check.\n",
        encoding="utf-8",
    )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestSelection:
    def test_resolve_effective_root_and_skill_path(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidInputError, match="must not be empty"):
            resolve_effective_root("   ")

        loop_dir = tmp_path / "loop_root"
        loop_dir.symlink_to(loop_dir)
        with pytest.raises(InvalidInputError, match="cannot be resolved"):
            resolve_effective_root(loop_dir)

        not_a_dir = tmp_path / "file.txt"
        not_a_dir.write_text("hi\n", encoding="utf-8")
        with pytest.raises(InvalidInputError, match="not a directory"):
            resolve_effective_root(not_a_dir)

        repo = tmp_path / "repo"
        skill = _write_valid_skill(repo / "skills" / "demo")
        resolved_root = resolve_effective_root(repo)
        assert resolved_root == repo.resolve()

        with pytest.raises(InvalidInputError, match="must not be empty"):
            resolve_skill_path(resolved_root, "  ")

        with pytest.raises(InvalidInputError, match="escapes the effective root"):
            resolve_skill_path(resolved_root, "../outside")

        outside = tmp_path / "outside"
        outside.mkdir()
        (repo / "escape_link").symlink_to(outside)
        with pytest.raises(InvalidInputError, match="escapes the effective root"):
            resolve_skill_path(resolved_root, "escape_link")

        with pytest.raises(InvalidInputError, match="does not exist"):
            resolve_skill_path(resolved_root, "skills/missing")

        assert resolve_skill_path(resolved_root, "skills/demo") == skill.resolve()
        assert resolve_skill_path(resolved_root, skill) == skill.resolve()

    def test_select_workspace_and_reference_inventory(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        skill = _write_valid_skill(repo / "skills" / "demo")
        resolved_root = resolve_effective_root(repo)

        assert select_workspace(resolved_root, skill).root == skill.resolve()

        plain_dir = repo / "plain"
        plain_dir.mkdir()
        with pytest.raises(InvalidInputError, match="does not select a skill"):
            select_workspace(resolved_root, plain_dir)

        outside_md = tmp_path / "ext.md"
        outside_md.write_text("# Ext\n", encoding="utf-8")
        esc_skill = repo / "skills" / "esc"
        esc_skill.mkdir(parents=True)
        (esc_skill / "SKILL.md").symlink_to(outside_md)
        with pytest.raises(InvalidInputError, match="does not select a skill"):
            select_workspace(resolved_root, esc_skill)

        loop_skill = repo / "skills" / "loop"
        loop_skill.mkdir(parents=True)
        (loop_skill / "SKILL.md").symlink_to(loop_skill / "SKILL.md")
        with pytest.raises(InvalidInputError, match="cannot be resolved"):
            select_workspace(resolved_root, loop_skill)

        outer = _write_valid_skill(tmp_path / "outer")
        inner_root = outer / "subroot"
        inner_root.mkdir()
        inner_file = inner_root / "note.md"
        inner_file.write_text("# Note\n", encoding="utf-8")
        with pytest.raises(InvalidInputError, match="outside the effective root"):
            select_workspace(inner_root.resolve(), inner_file.resolve())

        assert resolve_reference_inventory(resolved_root) == (repo / "skills").resolve()

        no_skills = tmp_path / "no_skills"
        no_skills.mkdir()
        assert resolve_reference_inventory(no_skills.resolve()) == no_skills.resolve()

        esc_inv = tmp_path / "esc_inv"
        esc_inv.mkdir()
        (esc_inv / "skills").symlink_to(repo / "skills")
        assert resolve_reference_inventory(esc_inv.resolve()) == esc_inv.resolve()

        loop_inv = tmp_path / "loop_inv"
        loop_inv.mkdir()
        (loop_inv / "skills").symlink_to(loop_inv / "skills")
        assert resolve_reference_inventory(loop_inv.resolve()) == loop_inv.resolve()

    def test_select_documents_and_parse_require_list(self, tmp_path: Path) -> None:
        root = _write_valid_skill(
            tmp_path / "skills" / "demo",
            files={"reference/a.md": "# A\n", "reference/b.md": "# B\n"},
        )
        ws = discover_workspace(root)
        assert select_documents(ws) == (
            (root / "SKILL.md").resolve(),
            (root / "reference" / "a.md").resolve(),
            (root / "reference" / "b.md").resolve(),
        )

        with pytest.raises(SelectionError, match="selected no document paths"):
            select_documents(
                SkillWorkspace(root=ws.root, entrypoint=ws.entrypoint, documents=())
            )

        loop_entry = root / "loop_entry.md"
        loop_entry.symlink_to(loop_entry)
        with pytest.raises(SelectionError, match="entrypoint cannot be resolved"):
            select_documents(
                SkillWorkspace(
                    root=ws.root, entrypoint=loop_entry, documents=(ws.entrypoint,)
                )
            )

        with pytest.raises(SelectionError, match="not a selected document"):
            select_documents(
                SkillWorkspace(
                    root=ws.root,
                    entrypoint=ws.entrypoint,
                    documents=((root / "reference" / "a.md").resolve(),),
                )
            )

        with pytest.raises(SelectionError, match="not a file"):
            select_documents(
                SkillWorkspace(
                    root=ws.root,
                    entrypoint=ws.entrypoint,
                    documents=(
                        ws.entrypoint,
                        (root / "reference" / "ghost.md").resolve(),
                    ),
                )
            )

        assert parse_require_list(ws, None) == ()
        assert parse_require_list(
            ws,
            " : reference/a.md#sec : reference/a.md : reference/b.md : ",
        ) == (
            (root / "reference" / "a.md").resolve(),
            (root / "reference" / "b.md").resolve(),
        )

        with pytest.raises(InvalidInputError, match="not a document path"):
            parse_require_list(ws, "#fragment-only")

        with pytest.raises(InvalidInputError, match="must be skill-relative"):
            parse_require_list(ws, "/etc/passwd")

        with pytest.raises(InvalidInputError, match="escapes the skill workspace"):
            parse_require_list(ws, "../outside.md")
