"""Shared fixtures and builders for canonical skill validator unit tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from lib.skill_validator.canonical import Diagnostic


def profile_data(
    name: str,
    *,
    class_name: str = "operation",
    role: str = "owner",
    description: str = "Use when validating a demo skill",
    tags: dict[str, list[str]] | None = None,
    selection: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one valid skill metadata profile for fixtures."""
    data: dict[str, Any] = {
        "name": name,
        "description": description,
        "class": class_name,
        "selection": selection
        if selection is not None
        else {
            "role": role,
            "tags": tags or {"actions": ["validate"]},
        },
    }
    return data


def write_skill(
    tmp_path: Path,
    name: str = "demo",
    *,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    files: dict[str, str] | None = None,
    data: dict[str, Any] | None = None,
    description: str = "Use when validating a demo skill",
) -> Path:
    """Write one skill workspace fixture and return its root."""
    root = tmp_path / "skills" / name
    root.mkdir(parents=True)
    if body is None:
        body = (
            "\n1. Apply the canonical rule.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference material.\n"
        )
    metadata = data or profile_data(
        name,
        class_name=class_name,
        role=role,
        description=description,
    )
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---" + body,
        encoding="utf-8",
    )
    for relative, content in (files or {}).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def rules(values: list[Diagnostic] | tuple[Diagnostic, ...]) -> list[str]:
    """Return diagnostic rule identifiers."""
    return [value.rule for value in values]


def write_passive_target(tmp_path: Path, name: str = "passive-doc") -> Path:
    """Write a passive skill target with one reference document."""
    return write_skill(
        tmp_path,
        name=name,
        class_name="documentation",
        role="reference",
        body="\nReference material.\n",
        files={"reference/details.md": "# Details\n"},
    )
