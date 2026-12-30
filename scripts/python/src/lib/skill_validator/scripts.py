"""SCRIPT-001: reject executable script files inside skill workspaces."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Final

from .diagnostics import Diagnostic, RuleId, Severity

if TYPE_CHECKING:
    from .scope import SkillWorkspace

FORBIDDEN_SCRIPT_SUFFIXES: Final[frozenset[str]] = frozenset(
    {".py", ".ts", ".js", ".mjs", ".cjs", ".sh", ".bash", ".bats"}
)
_SKIPPED_DIRS: Final[frozenset[str]] = frozenset(
    {".git", "__pycache__", "node_modules"}
)


def check_no_stray_scripts(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Emit `SCRIPT-001` for executable script files inside a skill workspace.

    Non-executable starter templates using a `.tmpl` suffix (for example,
    `cli.sh.tmpl`) are permitted because their final suffix is `.tmpl`. VCS and
    cache directories (`.git`, `__pycache__`, `node_modules`) are pruned before
    traversal via `os.walk`.

    Args:
        workspace: Selected skill workspace to scan for stray script files.

    Returns:
        Deterministically ordered list of `SCRIPT-001` error diagnostics.
    """
    if not workspace.root.is_dir():
        return []

    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(
        workspace.root,
        topdown=True,
        followlinks=False,
    ):
        # Prune ignored VCS and cache trees in place so os.walk never enters them.
        dirnames[:] = sorted(
            name for name in dirnames if name.lower() not in _SKIPPED_DIRS
        )
        current_dir = Path(dirpath)
        for filename in filenames:
            candidate = current_dir / filename
            if (
                candidate.is_file()
                and candidate.suffix.lower() in FORBIDDEN_SCRIPT_SUFFIXES
            ):
                found.append(candidate)

    found.sort(key=lambda item: item.as_posix())
    return [
        Diagnostic(
            rule=RuleId.SCRIPT_001,
            severity=Severity.ERROR,
            message=(
                "Executable script files are forbidden inside skill "
                "workspaces; move helper scripts under centralized "
                "scripts/{python,node,shell}/ (use .tmpl for "
                "non-executable templates)."
            ),
            path=workspace.display(candidate),
        )
        for candidate in found
    ]
