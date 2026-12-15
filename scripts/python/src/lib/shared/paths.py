"""Uniform three-tier script-root resolution across runtimes."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

ScriptRuntime = Literal["python", "node", "shell"]
VALID_RUNTIMES: tuple[ScriptRuntime, ...] = ("python", "node", "shell")


def resolve_script_root(
    runtime: ScriptRuntime = "python",
    project_root: Path | None = None,
    *,
    global_config_root: Path | None = None,
) -> tuple[Path, str]:
    """Resolve the centralized script root for *runtime*.

    Resolution order (uniform across ``python``, ``node``, and ``shell``):

    1. Non-empty ``OPENCODE_SCRIPTS_<RUNTIME>`` environment variable.
    2. Project-local ``<project-root>/.opencode/scripts/<runtime>`` when it
       exists as a directory.
    3. Global fallback ``<global-config-root>/scripts/<runtime>`` (defaults to
       ``~/.config/opencode/scripts/<runtime>``).

    Returns:
        A ``(resolved_path, source)`` tuple where *source* is ``"env-var"``,
        ``"project-local"``, or ``"global"``.
    """
    if runtime not in VALID_RUNTIMES:
        raise ValueError(
            f"Unsupported runtime {runtime!r}; expected one of "
            f"{', '.join(VALID_RUNTIMES)}"
        )

    env_var = f"OPENCODE_SCRIPTS_{runtime.upper()}"
    env_value = os.environ.get(env_var, "").strip()
    if env_value:
        return Path(env_value).resolve(), "env-var"

    base = (project_root or Path.cwd()).resolve()
    project_local = base / ".opencode" / "scripts" / runtime
    if project_local.is_dir():
        return project_local.resolve(), "project-local"

    config_root = (
        global_config_root or (Path.home() / ".config" / "opencode")
    ).resolve()
    return (config_root / "scripts" / runtime).resolve(), "global"
