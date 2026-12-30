"""Integration tests for the check-skill CLI adapter and NUL path transport."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import yaml

from cli import check_skill
from cli.runtime import ExitCode

if TYPE_CHECKING:
    from click.testing import CliRunner

pytestmark = pytest.mark.integration


def _write_skill_workspace(
    repo: Path,
    name: str,
    *,
    class_name: str = "operation",
    role: str = "owner",
    body: str,
    files: dict[str, str] | None = None,
) -> Path:
    root = repo / "skills" / name
    root.mkdir(parents=True, exist_ok=True)
    metadata: dict[str, object] = {
        "name": name,
        "description": f"Use when running integration checks for {name}.",
        "class": class_name,
        "selection": {
            "role": role,
            "tags": {"actions": ["validate"]},
        },
    }
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---\n" + body,
        encoding="utf-8",
    )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


def _decode_nul_stream(path: Path) -> list[Path]:
    raw = path.read_bytes()
    assert raw.endswith(b"\x00")
    return [Path(entry.decode("utf-8")) for entry in raw[:-1].split(b"\x00")]


def test_end_to_end_valid_skill_two_hop_routes_cross_ref_and_nul_stream(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    _write_skill_workspace(
        repo,
        "passive-guide",
        class_name="documentation",
        role="reference",
        body="\nPassive reference material.\n",
        files={"reference/contract.md": "# Contract\n"},
    )
    skill = _write_skill_workspace(
        repo,
        "active-owner",
        body=(
            "\n1. Consult [index](reference/index.md) and "
            "`passive-guide -> reference/contract.md`.\n"
        ),
        files={
            "reference/index.md": "# Index\nSee [detail](detail.md).\n",
            "reference/detail.md": "# Detail\n",
            "templates/starter.sh.tmpl": "#!/usr/bin/env bash\n",
            ".git/ignored.py": "print('pruned')\n",
            "node_modules/pkg/index.js": "module.exports = {};\n",
        },
    )
    selected_out = tmp_path / "selected.nul"

    res = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/active-owner",
            "--require-list",
            "reference/detail.md#top",
            "--selected-paths",
            str(selected_out),
        ],
    )
    assert res.exit_code == ExitCode.SUCCESS, res.stderr
    assert res.stderr == ""
    assert _decode_nul_stream(selected_out) == [
        (skill / "SKILL.md").resolve(),
        (skill / "reference" / "detail.md").resolve(),
        (skill / "reference" / "index.md").resolve(),
    ]


def test_advisory_warning_vs_required_route_failure(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    _write_skill_workspace(
        repo,
        "demo",
        body="\n1. Execute step.\n",
        files={"reference/orphan.md": "# Orphan\n"},
    )

    # Without --require-list: exits 0, warns on stderr, writes complete NUL stream.
    warn_out = tmp_path / "warn.nul"
    warn_res = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/demo",
            "--selected-paths",
            str(warn_out),
        ],
    )
    assert warn_res.exit_code == ExitCode.SUCCESS
    assert "reference/orphan.md: ROUTE-001 warning:" in warn_res.stderr
    assert len(_decode_nul_stream(warn_out)) == 2

    # With --require-list: exits 1, reports ROUTE-001 error, does not emit stream.
    fail_out = tmp_path / "fail.nul"
    fail_res = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/demo",
            "--require-list",
            "reference/orphan.md",
            "--selected-paths",
            str(fail_out),
        ],
    )
    assert fail_res.exit_code == ExitCode.FAILURE
    assert "reference/orphan.md: ROUTE-001 error:" in fail_res.stderr
    assert not fail_out.exists()


def test_bug5_non_utf8_bug8_crlf_and_usage_or_producer_errors(
    runner: CliRunner,
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"

    # BUG-5: non-UTF-8 bytes in SKILL.md fail cleanly with FM-001 (exit 1, no crash).
    bad_bytes = repo / "skills" / "corrupt"
    bad_bytes.mkdir(parents=True)
    (bad_bytes / "SKILL.md").write_bytes(b"\xff\xfe\xfd")
    corrupt_out = tmp_path / "corrupt.nul"
    r_corrupt = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/corrupt",
            "--selected-paths",
            str(corrupt_out),
        ],
    )
    assert r_corrupt.exit_code == ExitCode.FAILURE
    assert "SKILL.md: FM-001 error:" in r_corrupt.stderr
    assert not corrupt_out.exists()

    # BUG-8: CRLF frontmatter containing a line starting with `---not-fence` passes.
    crlf_dir = repo / "skills" / "crlf-ok"
    crlf_dir.mkdir(parents=True)
    (crlf_dir / "SKILL.md").write_bytes(
        b"---\r\n"
        b"name: crlf-ok\r\n"
        b"description: Use when checking CRLF handling.\r\n"
        b"class: operation\r\n"
        b"selection:\r\n"
        b"  role: owner\r\n"
        b"  tags:\r\n"
        b"    actions:\r\n"
        b"      - check\r\n"
        b"metadata:\r\n"
        b'  text: "line1\r\n---not-fence\r\nline2"\r\n'
        b"---\r\n"
        b"\r\n"
        b"1. Execute check.\r\n"
    )
    crlf_out = tmp_path / "crlf.nul"
    r_crlf = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/crlf-ok",
            "--selected-paths",
            str(crlf_out),
        ],
    )
    assert r_crlf.exit_code == ExitCode.SUCCESS, r_crlf.stderr
    assert _decode_nul_stream(crlf_out) == [(crlf_dir / "SKILL.md").resolve()]

    # Exit 2 on escaping skill path.
    r_escape = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "../outside",
            "--selected-paths",
            str(tmp_path / "unused.nul"),
        ],
    )
    assert r_escape.exit_code == ExitCode.USAGE

    # Exit 1 when --selected-paths parent directory does not exist (ProducerError).
    r_prod = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/crlf-ok",
            "--selected-paths",
            str(tmp_path / "missing-parent" / "out.nul"),
        ],
    )
    assert r_prod.exit_code == ExitCode.FAILURE
    assert "cannot write" in r_prod.stderr


def test_empty_path_options_fail_closed_without_writing_selected_paths(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    _write_skill_workspace(repo, "demo", body="\n1. Execute step.\n")
    monkeypatch.chdir(repo)

    empty_root_out = tmp_path / "should-not-exist-root.nul"
    r_root = runner.invoke(
        check_skill.main,
        [
            "--root",
            "",
            "--skill",
            "skills/demo",
            "--selected-paths",
            str(empty_root_out),
        ],
    )
    assert r_root.exit_code == ExitCode.USAGE
    assert r_root.stdout == ""
    assert r_root.stderr == "Error: effective root must not be empty\n"
    assert not empty_root_out.exists()

    empty_skill_out = tmp_path / "should-not-exist-skill.nul"
    r_skill = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "",
            "--selected-paths",
            str(empty_skill_out),
        ],
    )
    assert r_skill.exit_code == ExitCode.USAGE
    assert r_skill.stdout == ""
    assert r_skill.stderr == "Error: skill path must not be empty\n"
    assert not empty_skill_out.exists()

    r_selected = runner.invoke(
        check_skill.main,
        [
            "--root",
            str(repo),
            "--skill",
            "skills/demo",
            "--selected-paths",
            "",
        ],
    )
    assert r_selected.exit_code == ExitCode.USAGE
    assert r_selected.stdout == ""
    assert r_selected.stderr == "Error: selected-paths must not be empty\n"
