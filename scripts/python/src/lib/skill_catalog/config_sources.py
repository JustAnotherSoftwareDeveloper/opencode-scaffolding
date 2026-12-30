"""OpenCode config file discovery and typed local skill-source extraction."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Final

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from lib.fs import FileReadError, read_utf8_text, resolve_path

from .errors import ConfigSourceError
from .jsonc import parse_jsonc

_CONFIG_FILENAMES: Final[tuple[str, ...]] = ("opencode.json", "opencode.jsonc")
_NonEmptyStr = Annotated[str, Field(strict=True, min_length=1, pattern=r"\S")]
_SKILLS_LIST_ADAPTER: Final[TypeAdapter[list[_NonEmptyStr]]] = TypeAdapter(
    list[_NonEmptyStr],
    config=ConfigDict(strict=True),
)


class _SkillsObjectDTO(BaseModel):
    """Strict V1 `skills` configuration object with `paths` and `urls` lists."""

    model_config = ConfigDict(frozen=True, extra="ignore", strict=True)

    paths: list[_NonEmptyStr] | None = None
    urls: list[_NonEmptyStr] | None = None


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


def _validate_skills_list(value: object, *, config_path: Path) -> tuple[str, ...]:
    try:
        return tuple(_SKILLS_LIST_ADAPTER.validate_python(value))
    except ValidationError as exc:
        raise ConfigSourceError(
            config_path,
            "'skills' must be a list of non-empty strings",
        ) from exc


def _validate_skills_object(
    value: object,
    *,
    config_path: Path,
) -> tuple[str, ...]:
    try:
        dto = _SkillsObjectDTO.model_validate(value)
    except ValidationError as exc:
        loc = exc.errors()[0]["loc"]
        field_name = f"skills.{loc[0]}"
        raise ConfigSourceError(
            config_path,
            f"'{field_name}' must be a list of non-empty strings",
        ) from exc

    entries: list[str] = []
    if dto.paths is not None:
        entries.extend(dto.paths)
    if dto.urls is not None:
        entries.extend(dto.urls)
    return tuple(entries)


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
        return _validate_skills_list(data["skills"], config_path=config_path)
    if isinstance(raw_skills, Mapping):
        return _validate_skills_object(data["skills"], config_path=config_path)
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
            if not cfg_path.exists() and not cfg_path.is_symlink():
                continue
            try:
                resolved = resolve_path(cfg_path)
            except FileReadError as exc:
                raise ConfigSourceError(
                    cfg_path,
                    f"cannot resolve config file: {exc.reason}",
                ) from exc
            if not resolved.is_file() or resolved in seen:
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


def _collect_entries_from_config(
    cfg_file: Path,
    *,
    project_root: Path,
    home_dir: Path,
) -> tuple[list[ConfigSkillRoot], list[str]]:
    try:
        text = read_utf8_text(cfg_file)
    except FileReadError as exc:
        raise ConfigSourceError(
            cfg_file,
            f"cannot read config file: {exc.reason}",
        ) from exc

    parsed = parse_jsonc(text, config_path=cfg_file)
    sources: list[ConfigSkillRoot] = []
    diagnostics: list[str] = []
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
        sources.append(ConfigSkillRoot(path=local_path, origin=f"config:{cfg_file}"))
    return sources, diagnostics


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
        sources, notes = _collect_entries_from_config(
            cfg_file,
            project_root=project_root,
            home_dir=home_dir,
        )
        resolved_sources.extend(sources)
        diagnostics.extend(notes)

    return ConfigSourceDiscovery(
        sources=tuple(resolved_sources),
        diagnostics=tuple(diagnostics),
    )
