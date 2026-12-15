"""SCRIPT-001 rule: reject executable script files inside skill workspaces."""

from __future__ import annotations

from pathlib import Path

from .diagnostics import Diagnostic
from .scope import SkillWorkspace

FORBIDDEN_SCRIPT_SUFFIXES = frozenset(
    {".py", ".ts", ".js", ".mjs", ".cjs", ".sh", ".bash", ".bats"}
)
_SKIPPED_DIRS = frozenset({".git", "__pycache__", "node_modules"})


def _is_skipped(path: Path, root: Path) -> bool:
    """Return whether *path* lies under an ignored VCS or cache directory."""
    try:
        rel_parts = path.relative_to(root).parts[:-1]
    except ValueError:
        return True
    return any(part in _SKIPPED_DIRS for part in rel_parts)


def check_no_stray_scripts(workspace: SkillWorkspace) -> list[Diagnostic]:
    """Emit ``SCRIPT-001`` for executable script files under *workspace*.

    Non-executable starter templates using a ``.tmpl`` suffix (for example,
    ``cli.sh.tmpl``) are permitted because their final suffix is ``.tmpl``.
    """
    diagnostics: list[Diagnostic] = []
    if not workspace.root.is_dir():
        return diagnostics

    candidates = sorted(
        workspace.root.rglob("*"), key=lambda item: item.as_posix()
    )
    for candidate in candidates:
        if not candidate.is_file() or _is_skipped(candidate, workspace.root):
            continue
        if candidate.suffix.lower() not in FORBIDDEN_SCRIPT_SUFFIXES:
            continue
        diagnostics.append(
            Diagnostic(
                rule="SCRIPT-001",
                severity="error",
                message=(
                    "Executable script files are forbidden inside skill "
                    "workspaces; move helper scripts under centralized "
                    "scripts/{python,node,shell}/ (use .tmpl for "
                    "non-executable templates)."
                ),
                path=workspace.display(candidate),
            )
        )
    return diagnostics
