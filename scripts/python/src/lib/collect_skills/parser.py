"""SKILL.md frontmatter extraction for collector discovery."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def extract_frontmatter(file_path: Path) -> dict[str, Any] | None:
    """Parse the YAML frontmatter block from a SKILL.md file.

    Reads *file_path*, looks for the first two lines consisting of exactly
    ``---`` (with optional trailing whitespace), extracts the content between
    them, and parses it as YAML.

    Returns:
    -------
    dict[str, Any] | None
        The parsed frontmatter dictionary, or *None* if no ``---`` delimiters
        are found.

    Raises:
    ------
    FileNotFoundError
        *file_path* does not exist.
    PermissionError
        *file_path* cannot be read.
    yaml.YAMLError
        The extracted YAML is malformed.
    ValueError
        The parsed YAML value is not a ``dict``.
    """
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # Frontmatter is valid only when it starts the file.  Keeping this rule
    # identical to the authoring and validator readers prevents body content
    # that happens to contain a delimiter from becoming metadata.
    if not lines or lines[0].rstrip() != "---":
        return None
    start_idx = 0

    # Locate the second --- delimiter after start_idx.
    end_idx: int | None = None
    for i in range(start_idx + 1, len(lines)):
        if lines[i].rstrip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return None

    # Extract the raw YAML content between the delimiters.
    yaml_lines = lines[start_idx + 1 : end_idx]
    yaml_text = "\n".join(yaml_lines)

    parsed = yaml.safe_load(yaml_text)

    if parsed is None:
        # An empty frontmatter block (e.g. ``---\n---``) yields None.
        return {}

    if not isinstance(parsed, dict):
        raise ValueError(
            f"Frontmatter in {file_path} must be a mapping "
            f"(got {type(parsed).__name__})"
        )

    return dict(parsed)
