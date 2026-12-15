"""Unit tests for uniform three-tier script-root resolution."""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.shared import VALID_RUNTIMES, ScriptRuntime, resolve_script_root

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("runtime", VALID_RUNTIMES)
def test_env_var_takes_highest_precedence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runtime: ScriptRuntime,
) -> None:
    """Prefer OPENCODE_SCRIPTS_<RUNTIME> over project-local and global roots."""
    env_dir = tmp_path / "env-override" / runtime
    env_dir.mkdir(parents=True)
    local_dir = tmp_path / "proj" / ".opencode" / "scripts" / runtime
    local_dir.mkdir(parents=True)
    monkeypatch.setenv(f"OPENCODE_SCRIPTS_{runtime.upper()}", str(env_dir))

    resolved, source = resolve_script_root(
        runtime, project_root=tmp_path / "proj"
    )
    assert resolved == env_dir.resolve()
    assert source == "env-var"


@pytest.mark.parametrize("runtime", VALID_RUNTIMES)
def test_project_local_uses_dot_opencode_uniformly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runtime: ScriptRuntime,
) -> None:
    """Resolve <project>/.opencode/scripts/<runtime> for all three runtimes."""
    monkeypatch.delenv(f"OPENCODE_SCRIPTS_{runtime.upper()}", raising=False)
    local_dir = tmp_path / ".opencode" / "scripts" / runtime
    local_dir.mkdir(parents=True)

    resolved, source = resolve_script_root(runtime, project_root=tmp_path)
    assert resolved == local_dir.resolve()
    assert source == "project-local"


@pytest.mark.parametrize("runtime", VALID_RUNTIMES)
def test_global_fallback_uses_config_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runtime: ScriptRuntime,
) -> None:
    """Fall back to <global-config-root>/scripts/<runtime> when absent."""
    monkeypatch.delenv(f"OPENCODE_SCRIPTS_{runtime.upper()}", raising=False)
    cfg = tmp_path / "global-cfg"

    resolved, source = resolve_script_root(
        runtime, project_root=tmp_path / "empty", global_config_root=cfg
    )
    assert resolved == (cfg / "scripts" / runtime).resolve()
    assert source == "global"


def test_rejects_unsupported_runtime() -> None:
    """Raise ValueError for unknown runtime identifiers."""
    with pytest.raises(ValueError, match="Unsupported runtime"):
        resolve_script_root("ruby")  # type: ignore[arg-type]
