"""Canonical YAML frontmatter parser with CRLF safety and alias-expansion guards."""

from __future__ import annotations

import re
from collections.abc import Hashable
from types import MappingProxyType
from typing import Protocol, cast, override

import yaml

from .errors import FrontmatterError
from .models import FrontmatterResult

DEFAULT_MAX_FRONTMATTER_BYTES = 262_144  # 256 KiB cap against oversized headers.
DEFAULT_MAX_YAML_ALIASES = 1_000  # Bound anchor expansion against billion-laughs bombs.

_OPENING_FENCE = re.compile(r"^---[ \t]*(?:\r\n|\n)")
_CLOSING_FENCE = re.compile(r"^---[ \t]*(?:\r\n|\n|$)", re.MULTILINE)


class _YamlLoaderControl(Protocol):
    """Typed control surface exposed by PyYAML SafeLoader internals."""

    def check_event(self, *choices: type[yaml.Event]) -> bool: ...

    def construct_object(
        self,
        node: yaml.Node,
        deep: bool = False,  # noqa: FBT001, FBT002  # Matches PyYAML signature.
    ) -> object: ...

    def dispose(self) -> None: ...


class _BoundedSafeLoader(yaml.SafeLoader):
    """YAML SafeLoader subclass enforcing alias limits and unique mapping keys."""

    max_aliases: int = DEFAULT_MAX_YAML_ALIASES

    def __init__(self, stream: str) -> None:
        super().__init__(stream)
        self._alias_count = 0

    @override
    def compose_node(
        self,
        parent: yaml.Node | None,
        index: int,
    ) -> yaml.Node | None:
        # Count every alias dereference before PyYAML expands cyclic or nested anchors.
        ctrl = cast("_YamlLoaderControl", self)
        if ctrl.check_event(yaml.AliasEvent):
            self._alias_count += 1
            if self._alias_count > self.max_aliases:
                raise FrontmatterError(
                    f"YAML frontmatter exceeds alias limit ({self.max_aliases})"
                )
        return super().compose_node(parent, index)

    @override
    def construct_mapping(
        self,
        node: yaml.MappingNode,
        deep: bool = False,
    ) -> dict[Hashable, object]:
        # Reject duplicate explicit keys before flatten_mapping merges `<<:` overrides.
        seen: set[Hashable] = set()
        ctrl = cast("_YamlLoaderControl", self)
        for key_node, _value_node in node.value:
            # PyYAML handles merge tags inside flatten_mapping (no object constructor).
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = ctrl.construct_object(key_node, deep=deep)
            if not isinstance(key, Hashable):
                raise FrontmatterError(
                    "Frontmatter mapping keys must be hashable",
                    line=key_node.start_mark.line + 1,
                )
            if key in seen:
                raise FrontmatterError(
                    f"Duplicate YAML key {key!r}",
                    line=key_node.start_mark.line + 1,
                )
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _safe_load_bounded(raw_yaml: str) -> object:
    loader = _BoundedSafeLoader(raw_yaml)
    try:
        return loader.get_single_data()
    finally:
        cast("_YamlLoaderControl", loader).dispose()


def _validate_mapping(loaded: object) -> MappingProxyType[str, object]:
    if not isinstance(loaded, dict):
        raise FrontmatterError("Frontmatter must be a YAML mapping")
    normalized: dict[str, object] = {}
    raw_dict = cast("dict[object, object]", loaded)
    for key, value in raw_dict.items():
        if not isinstance(key, str):
            raise FrontmatterError("Frontmatter keys must be strings")
        normalized[key] = value
    return MappingProxyType(normalized)


def parse_frontmatter(
    text: str,
    *,
    max_bytes: int = DEFAULT_MAX_FRONTMATTER_BYTES,
) -> FrontmatterResult:
    """Parse optional leading YAML frontmatter delimited by `---` lines.

    Handles both LF and CRLF line endings. When text does not begin with a `---`
    delimiter line, returns a result with `data=None` and the original text as `body`.

    Args:
        text: Full Markdown document text.
        max_bytes: Maximum allowed UTF-8 byte length of the YAML block.

    Returns:
        Frozen FrontmatterResult containing the read-only mapping and body slice.

    Raises:
        FrontmatterError: If the frontmatter block is unclosed, exceeds max_bytes,
            triggers the YAML alias limit, fails YAML parsing, or is not a string-keyed
            mapping.
    """
    opening = _OPENING_FENCE.match(text)
    if opening is None:
        return FrontmatterResult(
            data=None,
            body=text,
            body_offset=0,
            raw_yaml=None,
        )

    yaml_start = opening.end()
    closing = _CLOSING_FENCE.search(text, pos=yaml_start)
    if closing is None:
        raise FrontmatterError("Missing closing frontmatter delimiter '---'", line=1)

    raw_yaml = text[yaml_start : closing.start()]
    encoded_len = len(raw_yaml.encode("utf-8"))
    if encoded_len > max_bytes:
        raise FrontmatterError(
            f"Frontmatter size {encoded_len} exceeds limit {max_bytes} bytes",
            line=1,
        )

    try:
        loaded = _safe_load_bounded(raw_yaml)
    except yaml.YAMLError as exc:
        raise FrontmatterError(f"Invalid YAML frontmatter: {exc}") from exc

    return FrontmatterResult(
        data=_validate_mapping(loaded),
        body=text[closing.end() :],
        body_offset=closing.end(),
        raw_yaml=raw_yaml,
    )
