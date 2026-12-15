"""Unit tests for SCRIPT-001, scope OSError edges, and cli.check_skill."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from cli import check_skill as check_skill_cli
from lib.skill_validator import (
    FORBIDDEN_SCRIPT_SUFFIXES,
    IMPLEMENTED_RULES,
    Diagnostic,
    InvalidInputError,
    ProducerError,
    SelectionError,
    SkillWorkspace,
    check_no_stray_scripts,
    discover_workspace,
    validate_skill_workspace,
)
from lib.skill_validator.canonical import scope as scope_mod
from lib.skill_validator.canonical.scripts import _is_skipped

pytestmark = pytest.mark.unit


def _make_valid_skill(root: Path, name: str = "demo-skill") -> Path:
    skill_dir = root / "skills" / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(
        f"---\n"
        f"name: {name}\n"
        f"description: Use when running demo checks.\n"
        f"selection:\n"
        f"  role: owner\n"
        f"  tags:\n"
        f"    actions: [run demo]\n"
        f"class: operation\n"
        f"---\n\n"
        f"# Demo Skill\n\n"
        f"1. Run the check.\n",
        encoding="utf-8",
    )
    return skill_dir


@pytest.mark.parametrize("suffix", sorted(FORBIDDEN_SCRIPT_SUFFIXES))
def test_script_001_rejects_every_forbidden_executable_suffix(
    tmp_path: Path, suffix: str
) -> None:
    """Emit SCRIPT-001 error for any executable script under a skill."""
    assert "SCRIPT-001" in IMPLEMENTED_RULES
    skill_dir = _make_valid_skill(tmp_path)
    stray = skill_dir / "scripts" / f"helper{suffix}"
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_text("# stray\n", encoding="utf-8")

    diags = validate_skill_workspace(skill_dir, skills_root=tmp_path / "skills")
    script_diags = [d for d in diags if d.rule == "SCRIPT-001"]
    assert len(script_diags) == 1
    assert script_diags[0].severity == "error"
    assert script_diags[0].path == f"scripts/helper{suffix}"


def test_script_001_allows_tmpl_templates_and_skips_caches(
    tmp_path: Path,
) -> None:
    """Permit .tmpl starter templates and ignore __pycache__ / missing dirs."""
    skill_dir = _make_valid_skill(tmp_path)
    templates = skill_dir / "templates"
    templates.mkdir()
    (templates / "cli.sh.tmpl").write_text("#!/usr/bin/env bash\n")
    (templates / "bats.bats.tmpl").write_text("@test 'ok' { true; }\n")
    cache = skill_dir / "__pycache__"
    cache.mkdir()
    (cache / "ignored.py").write_text("x = 1\n")

    diags = validate_skill_workspace(skill_dir, skills_root=tmp_path / "skills")
    assert [d for d in diags if d.rule == "SCRIPT-001"] == []

    absent_ws = SkillWorkspace(
        root=tmp_path / "absent",
        entrypoint=tmp_path / "absent" / "SKILL.md",
        documents=(),
    )
    assert check_no_stray_scripts(absent_ws) == []
    assert _is_skipped(tmp_path / "elsewhere.py", skill_dir) is True


def test_scope_handles_oserror_during_resolve(tmp_path: Path) -> None:
    """Cover fail-closed OSError handlers in skill_validator.canonical.scope."""
    skill_dir = _make_valid_skill(tmp_path)
    nested = skill_dir / "reference" / "a.md"
    nested.parent.mkdir()
    nested.write_text("# A\n", encoding="utf-8")

    with patch.object(Path, "resolve", side_effect=OSError("loop")):
        assert scope_mod.read_text(nested, root=skill_dir) is None

    original_resolve = Path.resolve

    def fail_on_skill_md(self: Path, strict: bool = False) -> Path:
        if self.name == "SKILL.md":
            raise OSError("symlink loop")
        return original_resolve(self, strict=strict)

    with (
        patch.object(Path, "resolve", fail_on_skill_md),
        patch.object(scope_mod, "_select_documents", return_value=()),
    ):
        ws = discover_workspace(nested)
        assert ws.root == nested.parent.resolve()
        ws_dir = discover_workspace(skill_dir)
        assert ws_dir.entrypoint == skill_dir.resolve() / "SKILL.md"


def test_check_skill_cli_callback_formats_and_maps_all_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Cover cli.check_skill callback success, warnings, and exit mappings."""
    assert check_skill_cli.main.callback is not None
    assert (
        check_skill_cli.format_diagnostic(
            Diagnostic("FM-001", "error", "bad", "SKILL.md", 3)
        )
        == "SKILL.md:3: FM-001 error: bad"
    )
    assert (
        check_skill_cli.format_diagnostic(
            Diagnostic("SCRIPT-001", "error", "stray", "a.py")
        )
        == "a.py: SCRIPT-001 error: stray"
    )

    skill_dir = _make_valid_skill(tmp_path)
    out_stream = tmp_path / "paths.nul"
    # Add an unlinked disclosure doc to produce an advisory ROUTE-001 warning.
    ref = skill_dir / "reference" / "extra.md"
    ref.parent.mkdir()
    ref.write_text("# Extra\n", encoding="utf-8")

    check_skill_cli.main.callback(
        root=str(tmp_path),
        skill=str(skill_dir),
        require_list=None,
        selected_paths=str(out_stream),
    )
    assert "ROUTE-001 warning" in capsys.readouterr().err
    assert out_stream.is_file()

    # InvalidInputError -> exit 2
    with pytest.raises(SystemExit) as exc:
        check_skill_cli.main.callback(
            root=str(tmp_path / "missing-root"),
            skill="skills/demo-skill",
            require_list=None,
            selected_paths=str(out_stream),
        )
    assert exc.value.code == 2
    assert "Error:" in capsys.readouterr().err

    # ValidationFailureError -> exit 1
    (skill_dir / "bad.py").write_text("print(1)\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        check_skill_cli.main.callback(
            root=str(tmp_path),
            skill=str(skill_dir),
            require_list=None,
            selected_paths=str(out_stream),
        )
    assert exc.value.code == 1
    assert "SCRIPT-001 error" in capsys.readouterr().err

    # SelectionError, ProducerError, unexpected Exception -> exit 1
    for err in (
        SelectionError("no docs"),
        ProducerError("disk err"),
        RuntimeError("boom"),
        InvalidInputError("bad arg"),
    ):
        monkeypatch.setattr(
            check_skill_cli,
            "run_adapter",
            lambda *_a, _e=err: (_ for _ in ()).throw(_e),
        )
        with pytest.raises(SystemExit) as exc:
            check_skill_cli.main.callback(
                root=str(tmp_path),
                skill="x",
                require_list=None,
                selected_paths=str(out_stream),
            )
        expected_code = 2 if isinstance(err, InvalidInputError) else 1
        assert exc.value.code == expected_code
        assert "Error:" in capsys.readouterr().err
