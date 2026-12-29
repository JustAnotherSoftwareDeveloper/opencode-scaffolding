"""Acceptance tests for the real Make, Python, and Bun skill gate.

These tests exercise the real root ``Makefile``, the real
``python -m cli.check_skill`` adapter run through ``uv``, and the real Bun
``lint-md`` skill profile. Each test builds a disposable checkout that copies
the root Makefile and links the real implementations, so skill workspaces and
temporary streams stay outside the repository working tree.

Observed behavior:

- A live table in a routed disclosure document blocks the gate when
  ``REQUIRE`` names that same document.
- Clean and warning-only results exit zero, and the gate removes its
  temporary stream on success and failure.
- Wrong roots, outside-root skills, spaces, raw dollar literals, and missing
  runtime tools fail closed.

Proof limits:

- Make passes a failing recipe through, but it does not guarantee a child's
  numerical exit code. These tests assert nonzero only, never an exact code.
- The suite covers the transport and gate only. Factory observation and
  legacy-validator nonregression are separate tasks and are not tested here.
- If ``make``, ``uv``, or ``bun`` is absent, the full-path cases report
  ``UNVERIFIED`` through ``pytest.skip`` instead of passing. The missing-tool
  cases run only when their setup tools exist, so an unavailable runtime is
  never reported as observed behavior.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

REPO_ROOT = Path(__file__).resolve().parents[3]
MAKE = shutil.which("make")
TIMEOUT_SECONDS = 240
GATE_TEMP_PREFIX = "opencode-check-skill."
ATOMIC_TEMP_PREFIX = ".opencode-check-skill."


@dataclass(frozen=True)
class GateRun:
    """One observed facade run and its private temporary directory."""

    returncode: int
    stdout: str
    stderr: str
    tempdir: Path

    @property
    def output(self) -> str:
        """Return the combined standard output and error."""
        return self.stdout + self.stderr


def profile_data(name: str) -> dict[str, object]:
    """Build one valid operation profile for fixture workspaces."""
    return {
        "name": name,
        "description": "Use when validating a CLI transport skill",
        "class": "operation",
        "selection": {"role": "owner", "tags": {"actions": ["validate"]}},
    }


def write_workspace(
    root: Path,
    name: str,
    *,
    body: str = "\n1. Apply the rule.\n",
    files: dict[str, str] | None = None,
) -> Path:
    """Write one valid workspace entrypoint and optional documents."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(profile_data(name), sort_keys=False)
        + "---"
        + body,
        encoding="utf-8",
    )
    for relative, content in (files or {}).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def write_skill(
    repo: Path,
    name: str = "demo",
    *,
    parent: str = "skills",
    body: str = "\n1. Apply the rule.\n",
    files: dict[str, str] | None = None,
) -> Path:
    """Write one skill workspace under *repo* and return its root."""
    return write_workspace(repo / parent / name, name, body=body, files=files)


def require_tools(*names: str) -> None:
    """Skip as UNVERIFIED when a runtime tool is not installed."""
    missing = [name for name in names if shutil.which(name) is None]
    if missing:
        pytest.skip(
            "UNVERIFIED: missing runtime tool(s): "
            + ", ".join(missing)
            + "; the real Make, Python, and Bun path was not observed"
        )


def path_without(*names: str, root: Path) -> str:
    """Return PATH with named executables hidden, even when sharing /usr/bin."""
    excluded = set(names)
    entries: list[str] = []
    seen_realdirs: set[str] = set()
    shim_index = 0
    for raw_entry in os.environ.get("PATH", "").split(os.pathsep):
        if not raw_entry:
            continue
        real_dir = os.path.realpath(raw_entry)
        if real_dir in seen_realdirs or not os.path.isdir(real_dir):
            continue
        seen_realdirs.add(real_dir)
        if not any(
            os.path.exists(os.path.join(real_dir, name)) for name in excluded
        ):
            entries.append(raw_entry)
            continue
        shim_dir = root / f"filtered-path-{shim_index}"
        shim_index += 1
        shim_dir.mkdir(parents=True, exist_ok=True)
        for item in os.scandir(real_dir):
            if item.name in excluded:
                continue
            target = shim_dir / item.name
            if not target.exists() and not target.is_symlink():
                target.symlink_to(item.path)
        entries.append(str(shim_dir))
    return os.pathsep.join(entries)


def run_gate(
    repo: Path,
    *arguments: str,
    path: str | None = None,
) -> GateRun:
    """Run the real root facade with an isolated temporary directory."""
    tempdir = Path(tempfile.mkdtemp(prefix="gate-tmp-", dir=repo.parent))
    environment = dict(os.environ)
    environment["TMPDIR"] = str(tempdir)
    environment.pop("PYTHONPATH", None)
    environment.pop("VIRTUAL_ENV", None)
    if path is not None:
        environment["PATH"] = path
    process = subprocess.run(
        [MAKE or "make", "-C", str(repo), *arguments],
        capture_output=True,
        text=True,
        check=False,
        env=environment,
        timeout=TIMEOUT_SECONDS,
    )
    return GateRun(process.returncode, process.stdout, process.stderr, tempdir)


def assert_gate_temp_absent(tempdir: Path) -> None:
    """Assert the facade removed its selected-path stream."""
    leftover = [
        path.name
        for path in tempdir.iterdir()
        if path.name.startswith(GATE_TEMP_PREFIX)
        or path.name.startswith(ATOMIC_TEMP_PREFIX)
    ]
    assert leftover == [], "the gate left temporary files behind: " + ", ".join(
        leftover
    )


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Create a disposable checkout that uses the real facade and tools."""
    repo = tmp_path / "repo root"
    scripts = repo / "scripts"
    scripts.mkdir(parents=True)
    (repo / "Makefile").write_bytes((REPO_ROOT / "Makefile").read_bytes())
    (scripts / "python").symlink_to(
        REPO_ROOT / "scripts" / "python", target_is_directory=True
    )
    (scripts / "node").symlink_to(
        REPO_ROOT / "scripts" / "node", target_is_directory=True
    )
    return repo


def test_clean_result_exits_zero_and_cleans_up(checkout: Path) -> None:
    """A clean routed skill exits zero and leaves no temporary stream."""
    require_tools("make", "uv", "bun")
    write_skill(
        checkout,
        "clean",
        body="\n1. Apply the rule.\n\n[detail](reference/detail.md)\n",
        files={"reference/detail.md": "# Detail\n\nPlain detail.\n"},
    )
    result = run_gate(checkout, "check-skill", "SKILL=skills/clean")
    assert result.returncode == 0, result.output
    assert "error" not in result.output.lower()
    assert "warning" not in result.output.lower()
    assert_gate_temp_absent(result.tempdir)


def test_routed_disclosure_table_blocks(checkout: Path) -> None:
    """A table blocks when REQUIRE names the same routed document."""
    require_tools("make", "uv", "bun")
    write_skill(
        checkout,
        "tablecheck",
        body="\n1. Apply the rule.\n\n[detail](reference/detail.md)\n",
        files={
            "reference/detail.md": (
                "# Detail\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
            )
        },
    )
    result = run_gate(
        checkout,
        "check-skill",
        "SKILL=skills/tablecheck",
        "REQUIRE=reference/detail.md",
    )
    # The route witness exists, so only the Bun table rule can block here.
    assert result.returncode != 0, result.output
    assert "TABLE-001" in result.output
    assert "ROUTE-001" not in result.output
    assert_gate_temp_absent(result.tempdir)


def test_warning_result_exits_zero_and_cleans_up(checkout: Path) -> None:
    """An unrouted candidate warns but still exits zero and cleans up."""
    require_tools("make", "uv", "bun")
    write_skill(
        checkout,
        "warn",
        files={"reference/extra.md": "# Extra\n\nPlain text.\n"},
    )
    result = run_gate(checkout, "check-skill", "SKILL=skills/warn")
    assert result.returncode == 0, result.output
    assert "ROUTE-001 warning" in result.stderr
    assert_gate_temp_absent(result.tempdir)


def test_python_failure_cleans_up_the_temporary_stream(
    checkout: Path,
) -> None:
    """A canonical error before the Bun step still removes the stream."""
    require_tools("make", "uv", "bun")
    write_skill(
        checkout,
        "broken",
        body="\n1. Apply the rule.\n\n[missing](missing.md)\n",
    )
    result = run_gate(checkout, "check-skill", "SKILL=skills/broken")
    assert result.returncode != 0, result.output
    assert "LINK-001 error" in result.output
    assert_gate_temp_absent(result.tempdir)


def test_outside_root_skill_is_rejected(checkout: Path) -> None:
    """An absolute skill path outside the effective root fails closed."""
    require_tools("make", "uv")
    outside = checkout.parent / "outside" / "escape"
    write_workspace(outside, "escape")
    result = run_gate(checkout, "check-skill", f"SKILL={outside}")
    assert result.returncode != 0, result.output
    assert "escapes the effective root" in result.output
    assert_gate_temp_absent(result.tempdir)


def test_wrong_root_without_facade_fails(tmp_path: Path) -> None:
    """A directory without the root Makefile cannot run the gate."""
    require_tools("make")
    wrong = tmp_path / "not the checkout"
    wrong.mkdir()
    result = run_gate(wrong, "check-skill", "SKILL=skills/demo")
    assert result.returncode != 0, result.output
    assert "No rule to make target" in result.output
    assert_gate_temp_absent(result.tempdir)


def test_spaces_in_root_and_skill_paths_are_preserved(
    checkout: Path,
) -> None:
    """Quoted spaces survive the facade as one root and one skill argument."""
    require_tools("make", "uv", "bun")
    assert " " in str(checkout)
    write_skill(checkout, "demo", parent="skills with spaces")
    result = run_gate(checkout, "check-skill", "SKILL=skills with spaces/demo")
    assert result.returncode == 0, result.output
    assert_gate_temp_absent(result.tempdir)


def test_literal_dollar_is_rejected_before_children(
    checkout: Path,
) -> None:
    """A raw dollar literal fails at parse time without running a child."""
    require_tools("make")
    result = run_gate(
        checkout,
        "check-skill",
        "SKILL=skills/$bad",
        path=path_without("uv", "bun", root=checkout.parent),
    )
    assert result.returncode != 0, result.output
    assert "unsupported literal: dollar sign" in result.output
    assert "uv: not found" not in result.output
    assert "bun: not found" not in result.output
    assert_gate_temp_absent(result.tempdir)


def test_unavailable_bun_fails_closed(checkout: Path) -> None:
    """A missing Bun consumer fails the gate after the producer succeeds."""
    require_tools("make", "uv", "bun")
    write_skill(checkout, "demo")
    result = run_gate(
        checkout,
        "check-skill",
        "SKILL=skills/demo",
        path=path_without("bun", root=checkout.parent),
    )
    assert result.returncode != 0, result.output
    assert "bun: not found" in result.output
    assert_gate_temp_absent(result.tempdir)


def test_unavailable_uv_fails_closed(checkout: Path) -> None:
    """A missing Python adapter fails the gate closed."""
    require_tools("make", "uv")
    write_skill(checkout, "demo")
    result = run_gate(
        checkout,
        "check-skill",
        "SKILL=skills/demo",
        path=path_without("uv", root=checkout.parent),
    )
    assert result.returncode != 0, result.output
    assert "uv: not found" in result.output
    assert_gate_temp_absent(result.tempdir)


def test_no_unrelated_or_generic_scan(checkout: Path) -> None:
    """The gate ignores generic rules, excluded files, and unrelated files."""
    require_tools("make", "uv", "bun")
    write_skill(
        checkout,
        "noscan",
        body=(
            "\n1. Apply the rule.\n\n"
            "## Duplicate Heading\n\n"
            "[detail](reference/detail.md)\n\n"
            "## Duplicate Heading\n"
        ),
        files={
            "reference/detail.md": ("# Detail\n\n## Repeated\n\n## Repeated\n"),
            "templates/sample.md": (
                "# Sample\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
            ),
        },
    )
    (checkout / "unrelated.md").write_text(
        "# Unrelated\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n<<placeholder>>\n",
        encoding="utf-8",
    )
    result = run_gate(checkout, "check-skill", "SKILL=skills/noscan")
    assert result.returncode == 0, result.output
    assert "TABLE-001" not in result.output
    assert "PLACE-001" not in result.output
    assert_gate_temp_absent(result.tempdir)
