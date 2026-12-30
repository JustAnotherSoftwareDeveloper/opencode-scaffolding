"""OpenCode config file discovery and local skill-source extraction."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

from lib.fs import FileReadError, read_utf8_text

from .errors import ConfigSourceError
from .jsonc import parse_jsonc

_CONFIG_FILENAMES: Final[tuple[str, ...]] = ("opencode.json", "opencode.jsonc")


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfigSkillRoot:
    """One local skill directory declared in an OpenCode configuration file.

    Attributes:
        path: Resolved local filesystem path scheduled for skill scanning.
        origin: Diagnostic origin label identifying the declaring config file.
    """

    path: Path
    origin: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfigSourceDiscovery:
    """Immutable result of discovering local skill roots from OpenCode config files.

    Attributes:
        sources: Local skill roots extracted in OpenCode V2 config merge order.
        diagnostics: Non-fatal messages for skipped remote URLs or missing paths.
    """

    sources: tuple[ConfigSkillRoot, ...]
    diagnostics: tuple[str, ...]


def _require_string_list(
    value: object,
    *,
    field_name: str,
    config_path: Path,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigSourceError(
            config_path,
            f"'{field_name}' must be a list of non-empty strings",
        )
    items = cast("list[object]", value)
    strings: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise ConfigSourceError(
                config_path,
                f"'{field_name}' must be a list of non-empty strings",
            )
        strings.append(item)
    return tuple(strings)


def extract_skill_entries(
    data: Mapping[str, object],
    *,
    config_path: Path,
) -> tuple[str, ...]:
    """Extract V2 `skills` array or V1 `skills.{paths,urls}` entries from config data.

    Args:
        data: Top-level parsed OpenCode config mapping.
        config_path: Config file path attached to raised ConfigSourceError messages.

    Returns:
        Tuple of non-empty skill path or URL strings in declaration order.

    Raises:
        ConfigSourceError: If `skills` has an invalid shape or non-string entries.
    """
    raw_skills = data.get("skills")
    if raw_skills is None:
        return ()
    if isinstance(raw_skills, list):
        return _require_string_list(
            cast("list[object]", raw_skills),
            field_name="skills",
            config_path=config_path,
        )
    if isinstance(raw_skills, Mapping):
        raw_map = cast("Mapping[object, object]", raw_skills)
        entries: list[str] = []
        for key in ("paths", "urls"):
            if key in raw_map and raw_map[key] is not None:
                entries.extend(
                    _require_string_list(
                        raw_map[key],
                        field_name=f"skills.{key}",
                        config_path=config_path,
                    )
                )
        return tuple(entries)
    raise ConfigSourceError(
        config_path,
        "'skills' must be a list of paths/URLs or an object with 'paths'/'urls'",
    )


def _iter_config_files(
    *,
    ancestors: tuple[Path, ...],
    config_dir: Path,
    system_dir: Path | None,
) -> list[Path]:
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
    raw: str,
    *,
    project_root: Path,
    home_dir: Path,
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
) -> ConfigSourceDiscovery:
    """Load local skill roots declared in discovered `opencode.json(c)` files.

    Args:
        project_root: Resolved project root used to anchor relative config entries.
        config_dir: Resolved global OpenCode configuration directory.
        ancestors: Farthest-first ancestor directories ending at project_root.
        system_dir: Optional system-level OpenCode configuration directory.
        home_dir: Resolved user home directory used to expand leading `~`.

    Returns:
        ConfigSourceDiscovery containing extracted local roots and diagnostics.

    Raises:
        ConfigSourceError: If a discovered config file cannot be read or is invalid.
    """
    resolved_sources: list[ConfigSkillRoot] = []
    diagnostics: list[str] = []

    for cfg_file in _iter_config_files(
        ancestors=ancestors,
        config_dir=config_dir,
        system_dir=system_dir,
    ):
        try:
            text = read_utf8_text(cfg_file)
        except FileReadError as exc:
            raise ConfigSourceError(
                cfg_file,
                f"cannot read config file: {exc.reason}",
            ) from exc
        parsed = parse_jsonc(text, config_path=cfg_file)
        for raw_entry in extract_skill_entries(parsed, config_path=cfg_file):
            if raw_entry.startswith(("http://", "https://")):
                diagnostics.append(
                    f"Skipped remote skill catalog URL in {cfg_file}: {raw_entry}"
                )
                continue
            local_path = _resolve_local_entry(
                raw_entry,
                project_root=project_root,
                home_dir=home_dir,
            )
            # Let broken symlinks pass through to the scanner so they fail closed as
            # SearchRootError instead of being downgraded to a missing-path warning.
            if not local_path.exists() and not local_path.is_symlink():
                diagnostics.append(
                    f"Warning: configured skill path does not exist "
                    f"({cfg_file}): {local_path}"
                )
                continue
            resolved_sources.append(
                ConfigSkillRoot(path=local_path, origin=f"config:{cfg_file}")
            )

    return ConfigSourceDiscovery(
        sources=tuple(resolved_sources),
        diagnostics=tuple(diagnostics),
    )
