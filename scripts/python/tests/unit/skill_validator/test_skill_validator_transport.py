"""Unit tests for lib.skill_validator.transport and cli.check_skill callbacks."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import yaml

from cli import check_skill
from cli.runtime import ExitCode
from lib.skill_validator import (
    AdapterResult,
    AdapterSelection,
    Diagnostic,
    InvalidInputError,
    ProducerError,
    RuleId,
    SelectionError,
    Severity,
    SkillWorkspace,
    ValidationFailureError,
    discover_workspace,
    encode_selected_paths,
    parse_require_list,
    resolve_effective_root,
    resolve_reference_inventory,
    resolve_skill_path,
    run_adapter,
    select_documents,
    select_workspace,
    write_selected_paths,
)

if TYPE_CHECKING:
    from click.testing import CliRunner

pytestmark = pytest.mark.unit


def _write_valid_skill(
    root: Path,
    *,
    name: str | None = None,
    body: str = "\n1. Execute verified check.\n",
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": name if name is not None else root.name,
        "description": "Use when testing transport and CLI adapter.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["validate"]},
        },
    }
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n" + body,
        encoding="utf-8",
    )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestTransportPrimitives:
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

        ws = select_workspace(resolved_root, skill)
        assert ws.root == skill.resolve()

        # Directory without SKILL.md -> InvalidInputError.
        plain_dir = repo / "plain"
        plain_dir.mkdir()
        with pytest.raises(InvalidInputError, match="does not select a skill"):
            select_workspace(resolved_root, plain_dir)

        # Escaping SKILL.md symlink -> InvalidInputError.
        outside_md = tmp_path / "ext.md"
        outside_md.write_text("# Ext\n", encoding="utf-8")
        esc_skill = repo / "skills" / "esc"
        esc_skill.mkdir(parents=True)
        (esc_skill / "SKILL.md").symlink_to(outside_md)
        with pytest.raises(InvalidInputError, match="does not select a skill"):
            select_workspace(resolved_root, esc_skill)

        # Symlink loop SKILL.md -> InvalidInputError ("cannot be resolved").
        loop_skill = repo / "skills" / "loop"
        loop_skill.mkdir(parents=True)
        (loop_skill / "SKILL.md").symlink_to(loop_skill / "SKILL.md")
        with pytest.raises(InvalidInputError, match="cannot be resolved"):
            select_workspace(resolved_root, loop_skill)

        # Workspace root above effective_root: parent has SKILL.md, effective_root is
        # a subdirectory containing a loose file.
        outer = _write_valid_skill(tmp_path / "outer")
        inner_root = outer / "subroot"
        inner_root.mkdir()
        inner_file = inner_root / "note.md"
        inner_file.write_text("# Note\n", encoding="utf-8")
        with pytest.raises(InvalidInputError, match="outside the effective root"):
            select_workspace(inner_root.resolve(), inner_file.resolve())

        # resolve_reference_inventory: contained skills dir, missing, escaping, loop.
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

    def test_select_documents_require_list_encoding_and_atomic_write(
        self,
        tmp_path: Path,
    ) -> None:
        root = _write_valid_skill(
            tmp_path / "skills" / "demo",
            files={"reference/a.md": "# A\n", "reference/b.md": "# B\n"},
        )
        ws = discover_workspace(root)
        selected = select_documents(ws)
        assert selected == (
            (root / "SKILL.md").resolve(),
            (root / "reference" / "a.md").resolve(),
            (root / "reference" / "b.md").resolve(),
        )

        # Empty documents -> SelectionError.
        empty_ws = SkillWorkspace(
            root=ws.root,
            entrypoint=ws.entrypoint,
            documents=(),
        )
        with pytest.raises(SelectionError, match="selected no document paths"):
            select_documents(empty_ws)

        # Symlink loop entrypoint -> SelectionError.
        loop_entry = root / "loop_entry.md"
        loop_entry.symlink_to(loop_entry)
        loop_ws = SkillWorkspace(
            root=ws.root,
            entrypoint=loop_entry,
            documents=(ws.entrypoint,),
        )
        with pytest.raises(SelectionError, match="entrypoint cannot be resolved"):
            select_documents(loop_ws)

        # Entrypoint missing from documents -> SelectionError.
        no_entry_ws = SkillWorkspace(
            root=ws.root,
            entrypoint=ws.entrypoint,
            documents=((root / "reference" / "a.md").resolve(),),
        )
        with pytest.raises(SelectionError, match="not a selected document"):
            select_documents(no_entry_ws)

        # Non-file path in documents -> SelectionError.
        missing_doc_ws = SkillWorkspace(
            root=ws.root,
            entrypoint=ws.entrypoint,
            documents=(ws.entrypoint, (root / "reference" / "ghost.md").resolve()),
        )
        with pytest.raises(SelectionError, match="not a file"):
            select_documents(missing_doc_ws)

        # parse_require_list: None, empty segments, fragments, dedupe, and errors.
        assert parse_require_list(ws, None) == ()
        parsed_req = parse_require_list(
            ws,
            " : reference/a.md#sec : reference/a.md : reference/b.md : ",
        )
        assert parsed_req == (
            (root / "reference" / "a.md").resolve(),
            (root / "reference" / "b.md").resolve(),
        )

        with pytest.raises(InvalidInputError, match="not a document path"):
            parse_require_list(ws, "#fragment-only")

        with pytest.raises(InvalidInputError, match="must be skill-relative"):
            parse_require_list(ws, "/etc/passwd")

        with pytest.raises(InvalidInputError, match="escapes the skill workspace"):
            parse_require_list(ws, "../outside.md")

        # encode_selected_paths and write_selected_paths.
        with pytest.raises(SelectionError, match="no selected paths"):
            encode_selected_paths(())

        with pytest.raises(SelectionError, match="contains a NUL byte"):
            encode_selected_paths((Path("bad\x00file.md"),))

        encoded = encode_selected_paths(selected)
        assert encoded.endswith(b"\x00")
        assert [
            Path(part.decode("utf-8")) for part in encoded[:-1].split(b"\x00")
        ] == list(selected)

        out_file = tmp_path / "selected.paths"
        assert write_selected_paths(selected, out_file) == out_file
        assert out_file.read_bytes() == encoded

        with pytest.raises(ProducerError, match="cannot write"):
            write_selected_paths(selected, tmp_path / "missing_dir" / "out.paths")

    def test_run_adapter_and_adapter_result_warnings(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        skill = _write_valid_skill(
            repo / "skills" / "demo",
            files={"reference/candidate.md": "# Unrouted candidate\n"},
        )
        out_paths = tmp_path / "selected.nul"

        # Passing run with advisory warning still writes selected_paths.
        result = run_adapter(repo, "skills/demo", None, out_paths)
        assert out_paths.is_file()
        assert len(result.warnings) == 1
        assert result.warnings[0].rule is RuleId.ROUTE_001
        assert result.warnings[0].severity is Severity.WARNING

        # Direct AdapterResult.warnings filtering with mixed severities.
        mixed = AdapterResult(
            selection=AdapterSelection(
                root=result.selection.root,
                workspace=result.selection.workspace,
                required_details=(),
                selected_paths=result.selection.selected_paths,
            ),
            diagnostics=(
                Diagnostic(
                    rule=RuleId.FM_001,
                    severity=Severity.ERROR,
                    message="err",
                    path="SKILL.md",
                ),
                result.warnings[0],
            ),
            selected_paths_file=out_paths,
        )
        assert len(mixed.warnings) == 1

        # Failing run (missing required detail route) raises ValidationFailureError
        # and does not create output file.
        blocked_paths = tmp_path / "blocked.nul"
        with pytest.raises(ValidationFailureError) as exc_info:
            run_adapter(repo, skill, "reference/candidate.md", blocked_paths)
        assert exc_info.value.diagnostics[0].rule is RuleId.ROUTE_001
        assert not blocked_paths.exists()


class TestCheckSkillCliCallbacks:
    def test_format_diagnostic_with_and_without_line(self) -> None:
        no_line = Diagnostic(
            rule=RuleId.FM_001,
            severity=Severity.ERROR,
            message="bad header",
            path="SKILL.md",
        )
        with_line = Diagnostic(
            rule=RuleId.LINK_001,
            severity=Severity.ERROR,
            message="missing file",
            path="SKILL.md",
            line=7,
        )
        assert (
            check_skill.format_diagnostic(no_line)
            == "SKILL.md: FM-001 error: bad header"
        )
        assert (
            check_skill.format_diagnostic(with_line)
            == "SKILL.md:7: LINK-001 error: missing file"
        )

    def test_cli_exit_codes_and_error_handlers(
        self,
        runner: CliRunner,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        repo = tmp_path / "repo"
        _write_valid_skill(
            repo / "skills" / "clean",
            body="\n1. Follow [guide](reference/guide.md).\n",
            files={"reference/guide.md": "# Guide\n"},
        )
        _write_valid_skill(
            repo / "skills" / "warn",
            files={"reference/candidate.md": "# Advisory\n"},
        )

        # Exit 0 clean.
        clean_out = tmp_path / "clean.nul"
        r_clean = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/clean",
                "--selected-paths",
                str(clean_out),
            ],
        )
        assert r_clean.exit_code == ExitCode.SUCCESS
        assert r_clean.stderr == ""
        assert clean_out.is_file()

        # Exit 0 with advisory warning emitted to stderr.
        warn_out = tmp_path / "warn.nul"
        r_warn = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/warn",
                "--selected-paths",
                str(warn_out),
            ],
        )
        assert r_warn.exit_code == ExitCode.SUCCESS
        assert "ROUTE-001 warning" in r_warn.stderr
        assert warn_out.is_file()

        # Exit 1 on ValidationFailureError.
        fail_out = tmp_path / "fail.nul"
        r_fail = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/warn",
                "--require-list",
                "reference/candidate.md",
                "--selected-paths",
                str(fail_out),
            ],
        )
        assert r_fail.exit_code == ExitCode.FAILURE
        assert "ROUTE-001 error" in r_fail.stderr
        assert not fail_out.exists()

        # Exit 2 on InvalidInputError.
        r_usage = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "../escape",
                "--selected-paths",
                str(tmp_path / "unused.nul"),
            ],
        )
        assert r_usage.exit_code == ExitCode.USAGE
        assert "escapes the effective root" in r_usage.stderr

        # Exit 1 on SkillValidatorError (ProducerError when output parent is missing).
        r_prod = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/clean",
                "--selected-paths",
                str(tmp_path / "no-such-dir" / "out.nul"),
            ],
        )
        assert r_prod.exit_code == ExitCode.FAILURE
        assert "cannot write" in r_prod.stderr

        # Exit 1 on unexpected OSError from run_adapter.
        def _raise_os_error(
            _root: str,
            _skill: str,
            _req: str | None,
            _out: str,
        ) -> AdapterResult:
            raise OSError("disk full")

        monkeypatch.setattr(check_skill, "run_adapter", _raise_os_error)
        r_os = runner.invoke(
            check_skill.main,
            [
                "--root",
                str(repo),
                "--skill",
                "skills/clean",
                "--selected-paths",
                str(clean_out),
            ],
        )
        assert r_os.exit_code == ExitCode.FAILURE
        assert "filesystem error during skill validation: disk full" in r_os.stderr
