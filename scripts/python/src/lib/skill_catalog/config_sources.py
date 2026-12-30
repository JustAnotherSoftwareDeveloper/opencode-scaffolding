"""Offline JSONC parser and OpenCode config skill-source discovery."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .errors import ConfigSourceError

_CONFIG_FILENAMES: tuple[str, ...] = ("opencode.json", "opencode.jsonc")


def _strip_comments(text: str) -> str:
    """Remove // and /* ... */ comments outside JSON double-quoted strings."""
    out: list[str] = []
    idx = 0
    length = len(text)
    in_string = False

    while idx < length:
        char = text[idx]
        if in_string:
            out.append(char)
            if char == "\\" and idx + 1 < length:
                idx += 1
                out.append(text[idx])
            elif char == '"':
                in_string = False
            idx += 1
            continue

        if char == '"':
            in_string = True
            out.append(char)
            idx += 1
            continue

        if char == "/" and idx + 1 < length:
            nxt = text[idx + 1]
            if nxt == "/":
                idx += 2
                while idx < length and text[idx] not in ("\n", "\r"):
                    idx += 1
                continue
            if nxt == "*":
                end = text.find("*/", idx + 2)
                if end == -1:
                    raise ValueError("unterminated block comment")
                newlines = text[idx + 2 : end].count("\n")
                out.append("\n" * newlines if newlines else " ")
                idx = end + 2
                continue

        out.append(char)
        idx += 1

    return "".join(out)


def _strip_trailing_commas(text: str) -> str:
    """Remove commas immediately preceding } or ] outside JSON strings."""
    out: list[str] = []
    idx = 0
    length = len(text)
    in_string = False

    while idx < length:
        char = text[idx]
        if in_string:
            out.append(char)
            if char == "\\" and idx + 1 < length:
                idx += 1
                out.append(text[idx])
            elif char == '"':
                in_string = False
            idx += 1
            continue

        if char == '"':
            in_string = True
            out.append(char)
            idx += 1
            continue

        if char == ",":
            lookahead = idx + 1
            while lookahead < length and text[lookahead] in " \t\r\n":
                lookahead += 1
            if lookahead < length and text[lookahead] in ("}", "]"):
                idx += 1
                continue

        out.append(char)
        idx += 1

    return "".join(out)


def strip_jsonc(text: str) -> str:
    """Convert JSONC text with comments and trailing commas into strict JSON."""
    return _strip_trailing_commas(_strip_comments(text))


def parse_jsonc(text: str, *, config_path: Path) -> dict[str, Any]:
    """Parse one JSON or JSONC config file into a top-level mapping."""
    try:
        parsed = json.loads(strip_jsonc(text))
    except ValueError as exc:
        raise ConfigSourceError(config_path, f"malformed JSONC: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ConfigSourceError(
            config_path,
            f"root must be a JSON object (got {type(parsed).__name__})",
        )
    return parsed


def _require_string_list(
    value: object, *, field_name: str, config_path: Path
) -> list[str]:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise ConfigSourceError(
            config_path, f"'{field_name}' must be a list of non-empty strings"
        )
    return list(value)


def extract_skill_entries(
    data: Mapping[str, Any], *, config_path: Path
) -> list[str]:
    """Extract V2 ``skills`` array or V1 ``skills.{paths,urls}`` entries."""
    raw_skills = data.get("skills")
    if raw_skills is None:
        return []
    if isinstance(raw_skills, list):
        return _require_string_list(
            raw_skills, field_name="skills", config_path=config_path
        )
    if isinstance(raw_skills, Mapping):
        entries: list[str] = []
        for key in ("paths", "urls"):
            if key in raw_skills and raw_skills[key] is not None:
                entries.extend(
                    _require_string_list(
                        raw_skills[key],
                        field_name=f"skills.{key}",
                        config_path=config_path,
                    )
                )
        return entries
    raise ConfigSourceError(
        config_path,
        "'skills' must be a list of paths/URLs or an object with "
        "'paths'/'urls'",
    )


def _iter_config_files(
    *,
    ancestors: tuple[Path, ...],
    config_dir: Path,
    system_dir: Path | None,
) -> list[Path]:
    """Return existing config files in OpenCode V2 merge order."""
    candidate_dirs: list[Path] = [config_dir]
    candidate_dirs.extend(ancestors)
    candidate_dirs.extend(ancestor / ".opencode" for ancestor in ancestors)
    if system_dir is not None:
        candidate_dirs.append(system_dir)

    found: list[Path] = []
    seen: set[Path] = set()
    for directory in candidate_dirs:
        for filename in _CONFIG_FILENAMES:
            cfg_path = directory / filename
            if not cfg_path.is_file():
                continue
            resolved = cfg_path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            found.append(resolved)
    return found


def _resolve_local_entry(
    raw: str, *, project_root: Path, home_dir: Path
) -> Path:
    if raw == "~":
        return home_dir
    if raw.startswith("~/"):
        return home_dir / raw[2:]
    candidate = Path(raw)
    if not candidate.is_absolute():
        return project_root / candidate
    return candidate


def discover_config_skill_sources(
    *,
    project_root: Path,
    config_dir: Path,
    ancestors: tuple[Path, ...],
    system_dir: Path | None,
    home_dir: Path,
) -> tuple[tuple[tuple[Path, str], ...], tuple[str, ...]]:
    """Load local skill roots declared in discovered ``opencode.json(c)``."""
    resolved_paths: list[tuple[Path, str]] = []
    diagnostics: list[str] = []

    for cfg_file in _iter_config_files(
        ancestors=ancestors, config_dir=config_dir, system_dir=system_dir
    ):
        try:
            text = cfg_file.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigSourceError(
                cfg_file, f"cannot read config file: {exc}"
            ) from exc
        parsed = parse_jsonc(text, config_path=cfg_file)
        for raw_entry in extract_skill_entries(parsed, config_path=cfg_file):
            if raw_entry.startswith(("http://", "https://")):
                diagnostics.append(
                    f"Skipped remote skill catalog URL in {cfg_file}: "
                    f"{raw_entry}"
                )
                continue
            local_path = _resolve_local_entry(
                raw_entry, project_root=project_root, home_dir=home_dir
            )
            if not local_path.exists() and not local_path.is_symlink():
                diagnostics.append(
                    f"Warning: configured skill path does not exist "
                    f"({cfg_file}): {local_path}"
                )
                continue
            resolved_paths.append((local_path, f"config:{cfg_file}"))

    return tuple(resolved_paths), tuple(diagnostics)
