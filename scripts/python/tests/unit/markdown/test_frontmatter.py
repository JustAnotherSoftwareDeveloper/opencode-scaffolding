"""Unit tests for lib.markdown YAML frontmatter parsing and security bounds."""

from __future__ import annotations

from types import MappingProxyType

import pytest

from lib.errors import OpenCodeScriptError
from lib.markdown import (
    DEFAULT_MAX_FRONTMATTER_BYTES,
    DEFAULT_MAX_YAML_ALIASES,
    FrontmatterError,
    parse_frontmatter,
)

pytestmark = pytest.mark.unit


def test_frontmatter_error_attributes_and_inheritance() -> None:
    err = FrontmatterError("bad header", line=3)
    assert isinstance(err, OpenCodeScriptError)
    assert err.reason == "bad header"
    assert err.line == 3
    assert str(err) == "bad header"


def test_parse_frontmatter_absent_when_no_opening_fence() -> None:
    text = "# Heading\n\nBody paragraph.\n"
    result = parse_frontmatter(text)
    assert result.data is None
    assert result.body == text
    assert result.body_offset == 0
    assert result.raw_yaml is None

    # A line starting with ---foo is not an opening delimiter.
    not_fence = "---foo\nkey: val\n---\n"
    result_not_fence = parse_frontmatter(not_fence)
    assert result_not_fence.data is None
    assert result_not_fence.body == not_fence


def test_parse_frontmatter_lf_crlf_and_eof_closing_fence() -> None:
    lf_doc = "---\nname: alpha\ncount: 2\n---\n# Body\n"
    lf_res = parse_frontmatter(lf_doc)
    assert isinstance(lf_res.data, MappingProxyType)
    assert dict(lf_res.data) == {"name": "alpha", "count": 2}
    assert lf_res.body == "# Body\n"
    assert lf_res.body_offset == lf_doc.index("# Body")
    assert lf_res.raw_yaml == "name: alpha\ncount: 2\n"

    crlf_doc = "---  \r\nname: beta\r\n---\t\r\nBody\r\n"
    crlf_res = parse_frontmatter(crlf_doc)
    assert crlf_res.data is not None
    assert dict(crlf_res.data) == {"name": "beta"}
    assert crlf_res.body == "Body\r\n"
    assert crlf_res.body_offset == crlf_doc.index("Body")

    eof_doc = "---\nname: gamma\n---"
    eof_res = parse_frontmatter(eof_doc)
    assert eof_res.data is not None
    assert dict(eof_res.data) == {"name": "gamma"}
    assert eof_res.body == ""
    assert eof_res.body_offset == len(eof_doc)


def test_parse_frontmatter_ignores_non_closing_triple_dash_prefix() -> None:
    # `---foo` at column 0 is not a closing fence; only a bare `---` closes it.
    doc = "---\n---foo: bar\n---\nAfter\n"
    res = parse_frontmatter(doc)
    assert res.data is not None
    assert dict(res.data) == {"---foo": "bar"}
    assert res.body == "After\n"

    # Without a true closing `---`, `---foo` does not close the block.
    unclosed = "---\nname: alpha\n---foo\n"
    with pytest.raises(FrontmatterError, match="Missing closing") as exc_info:
        parse_frontmatter(unclosed)
    assert exc_info.value.line == 1


def test_parse_frontmatter_rejects_oversized_block() -> None:
    assert DEFAULT_MAX_FRONTMATTER_BYTES == 262_144
    doc = "---\nkey: " + ("x" * 64) + "\n---\nbody\n"
    with pytest.raises(FrontmatterError, match="exceeds limit") as exc_info:
        parse_frontmatter(doc, max_bytes=32)
    assert exc_info.value.line == 1


def test_parse_frontmatter_allows_small_alias_and_blocks_alias_bomb() -> None:
    small_alias = "---\nbase: &a hello\ncopy: *a\n---\nbody\n"
    res = parse_frontmatter(small_alias)
    assert res.data is not None
    assert res.data["base"] == "hello"
    assert res.data["copy"] == "hello"

    # Construct a real YAML payload exceeding DEFAULT_MAX_YAML_ALIASES dereferences.
    refs = ", ".join("*a" for _ in range(DEFAULT_MAX_YAML_ALIASES + 1))
    bomb = f"---\nbase: &a x\nbomb: [{refs}]\n---\nbody\n"
    with pytest.raises(FrontmatterError, match="exceeds alias limit"):
        parse_frontmatter(bomb)


def test_parse_frontmatter_rejects_invalid_yaml_non_mapping_and_non_string_keys() -> (
    None
):
    bad_syntax = "---\nkey: [unclosed\n---\n"
    with pytest.raises(FrontmatterError, match="Invalid YAML frontmatter"):
        parse_frontmatter(bad_syntax)

    list_root = "---\n- one\n- two\n---\n"
    with pytest.raises(FrontmatterError, match="must be a YAML mapping"):
        parse_frontmatter(list_root)

    empty_root = "---\n\n---\n"
    with pytest.raises(FrontmatterError, match="must be a YAML mapping"):
        parse_frontmatter(empty_root)

    int_key = "---\n123: value\n---\n"
    with pytest.raises(FrontmatterError, match="keys must be strings"):
        parse_frontmatter(int_key)


@pytest.mark.parametrize(
    ("doc", "expected_key", "expected_line"),
    [
        pytest.param(
            "---\nname: alpha\nname: beta\n---\n",
            "'name'",
            2,
            id="top-level-duplicate",
        ),
        pytest.param(
            '---\n"name": alpha\nname: beta\n---\n',
            "'name'",
            2,
            id="quoted-and-unquoted-duplicate",
        ),
        pytest.param(
            "---\nmeta:\n  tag: a\n  tag: b\n---\n",
            "'tag'",
            3,
            id="nested-duplicate",
        ),
    ],
)
def test_parse_frontmatter_rejects_duplicate_yaml_mapping_keys(
    doc: str,
    expected_key: str,
    expected_line: int,
) -> None:
    with pytest.raises(
        FrontmatterError, match=f"Duplicate YAML key {expected_key}"
    ) as exc_info:
        parse_frontmatter(doc)
    assert exc_info.value.line == expected_line


def test_parse_frontmatter_rejects_unhashable_key_and_allows_merge_override() -> None:
    unhashable = "---\n[a, b]: value\n---\n"
    with pytest.raises(FrontmatterError, match="must be hashable") as exc_info:
        parse_frontmatter(unhashable)
    assert exc_info.value.line == 1

    merge_doc = "---\nbase: &b\n  a: 1\nchild:\n  <<: *b\n  a: 2\n---\nbody\n"
    res = parse_frontmatter(merge_doc)
    assert res.data is not None
    assert res.data["child"] == {"a": 2}
