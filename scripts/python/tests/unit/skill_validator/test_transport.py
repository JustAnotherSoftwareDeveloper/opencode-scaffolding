"""Unit tests for lib.skill_validator NUL-stream transport and run_adapter."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from lib.skill_validator import (
    AdapterResult,
    AdapterSelection,
    Diagnostic,
    ProducerError,
    RuleId,
    SelectionError,
    Severity,
    ValidationFailureError,
    discover_workspace,
    encode_selected_paths,
    run_adapter,
    select_documents,
    write_selected_paths,
)

pytestmark = pytest.mark.unit


def _write_valid_skill(
    root: Path,
    *,
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": root.name,
        "description": "Use when testing selected-path transport.",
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


class TestTransport:
    def test_encode_and_write_selected_paths(self, tmp_path: Path) -> None:
        root = _write_valid_skill(
            tmp_path / "skills" / "demo",
            files={"reference/a.md": "# A\n", "reference/b.md": "# B\n"},
        )
        selected = select_documents(discover_workspace(root))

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

        result = run_adapter(repo, "skills/demo", None, out_paths)
        assert out_paths.is_file()
        assert len(result.warnings) == 1
        assert result.warnings[0].rule is RuleId.ROUTE_001
        assert result.warnings[0].severity is Severity.WARNING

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

        blocked_paths = tmp_path / "blocked.nul"
        with pytest.raises(ValidationFailureError) as exc_info:
            run_adapter(repo, skill, "reference/candidate.md", blocked_paths)
        assert exc_info.value.diagnostics[0].rule is RuleId.ROUTE_001
        assert not blocked_paths.exists()
