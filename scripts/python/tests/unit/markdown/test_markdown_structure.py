"""Unit tests for lib.markdown masking, headings, inline code, and link extraction."""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.markdown import (
    IgnoredTargetReason,
    InlineCodeSpan,
    LineIndex,
    LinkForm,
    LinkTarget,
    extract_headings,
    extract_section_body,
    ignored_target_reason,
    iter_inline_code,
    iter_link_targets,
    iter_route_links,
    local_relative_path,
    mask_fenced_code,
    mask_html_comments,
    mask_inline_code,
    normalize_link_label,
    normalize_relative_link,
    prose_text,
)

pytestmark = pytest.mark.unit


def test_line_index_maps_offsets_across_lines() -> None:
    text = "first\nsecond\nthird"
    index = LineIndex(text)
    assert index.line_at(0) == 1
    assert index.line_at(5) == 1  # '\n' at end of line 1
    assert index.line_at(6) == 2
    assert index.line_at(13) == 3


def test_mask_fenced_code_handles_backticks_tildes_indentation_and_nesting() -> None:
    doc = (
        "Prose before\n"
        "    ```not-a-fence-4-spaces\n"
        "  ````python\n"
        "    ````\n"
        "  ```\n"
        "  ~~~\n"
        "  code line\n"
        "  ````  \n"
        "Between fences\n"
        "~~~sh\n"
        "echo hi\n"
        "~~~\n"
        "After\n"
    )
    masked = mask_fenced_code(doc)
    assert len(masked) == len(doc)
    assert masked.count("\n") == doc.count("\n")
    lines = masked.splitlines()
    assert lines[0] == "Prose before"
    assert lines[1] == "    ```not-a-fence-4-spaces"
    for idx in range(2, 8):
        assert lines[idx].strip() == ""
    assert lines[8] == "Between fences"
    for idx in range(9, 12):
        assert lines[idx].strip() == ""
    assert lines[12] == "After"


def test_mask_html_comments_and_prose_text_preserve_line_numbers() -> None:
    doc = (
        "Line 1 <!-- inline --> end\n"
        "<!-- multi\nline\ncomment -->\n"
        "```\n`fenced`\n```\n"
        "Live `code`\n"
    )
    no_comments = mask_html_comments(doc)
    assert len(no_comments) == len(doc)
    assert "inline" not in no_comments
    assert "multi" not in no_comments
    assert "`fenced`" in no_comments

    live = prose_text(doc)
    assert "`fenced`" not in live
    assert "multi" not in live
    assert "Live `code`" in live


def test_iter_inline_code_and_mask_inline_code_edge_cases() -> None:
    plain = "No backticks here at all."
    assert mask_inline_code(plain) == plain
    assert list(iter_inline_code(plain)) == []

    doc = (
        "Single `alpha` and multi ``a `b` c``.\n"
        "Unclosed `start here\n\n"
        "Next para `real` and trailing `"
    )
    spans = list(iter_inline_code(doc))
    assert spans == [
        InlineCodeSpan(line=1, text="alpha"),
        InlineCodeSpan(line=1, text="a `b` c"),
        InlineCodeSpan(line=4, text="real"),
    ]

    masked = mask_inline_code(doc)
    assert len(masked) == len(doc)
    assert "alpha" not in masked
    assert "a `b` c" not in masked
    assert "start here" in masked
    assert "real" not in masked


def test_extract_headings_and_section_body_ignore_fenced_code() -> None:
    doc = (
        "# Top Title\n\n"
        "## Overview ##\n"
        "Intro text.\n"
        "### Details\n"
        "```markdown\n"
        "## Fake Heading\n"
        "```\n"
        "More details.\n"
        "## Next Section\n"
        "Tail content.\n"
    )
    all_headings = extract_headings(doc)
    assert [(h.level, h.title, h.line) for h in all_headings] == [
        (1, "Top Title", 1),
        (2, "Overview", 3),
        (3, "Details", 5),
        (2, "Next Section", 10),
    ]

    h2_only = extract_headings(doc, level=2)
    assert [h.title for h in h2_only] == ["Overview", "Next Section"]

    overview = extract_section_body(doc, "Overview")
    assert overview is not None
    assert "### Details" in overview
    assert "## Fake Heading" in overview
    assert "Next Section" not in overview

    tail = extract_section_body(doc, "Next Section")
    assert tail == "\nTail content.\n"

    assert extract_section_body(doc, "Overview", level=3) is None
    assert extract_section_body(doc, "Missing") is None


def test_normalize_link_label_collapses_whitespace_and_casefolds() -> None:
    assert normalize_link_label("  Foo \n\t Bar  ") == "foo bar"


def test_iter_link_targets_covers_inline_angle_parens_escapes_and_definitions() -> None:
    doc = (
        'See [one](docs/a\\)b.md "title") and [parens](dir/f(1).md).\n'
        "Angle [ang](<dir/my (file).md>) and image ![pic](img/pic.png).\n"
        "Bad links: [empty]() [spaces](   ) [unclosed-ang]( <broken) "
        "[nl](a\nb.md) [eof](unterminated\n"
        "[bad-ang-nl](<a\n) `ignored [code](skip.md)`\n"
        "[ref-a]: docs/ref.md 'title'\n"
        "[ref-b]: <docs/angle ref.md>\n"
        "[empty-def]: <>\n"
        "[^1]: footnote should be skipped\n"
    )
    targets = list(iter_link_targets(doc))
    assert targets == [
        LinkTarget(
            line=1, target=r"docs/a\)b.md", is_image=False, form=LinkForm.INLINE
        ),
        LinkTarget(line=1, target="dir/f(1).md", is_image=False, form=LinkForm.INLINE),
        LinkTarget(
            line=2, target="dir/my (file).md", is_image=False, form=LinkForm.INLINE
        ),
        LinkTarget(line=2, target="img/pic.png", is_image=True, form=LinkForm.INLINE),
        LinkTarget(
            line=7, target="docs/ref.md", is_image=False, form=LinkForm.DEFINITION
        ),
        LinkTarget(
            line=8, target="docs/angle ref.md", is_image=False, form=LinkForm.DEFINITION
        ),
    ]

    # Unclosed inline link reaching EOF without newline.
    assert list(iter_link_targets("[eof](still-open")) == []


def test_iter_route_links_covers_inline_reference_collapsed_and_shortcut() -> None:
    doc = (
        "[First Short] before any inline link.\n"
        "Inline [go](a.md), image ![img](pic.png), empty [e]().\n"
        "Full [read][Ref A], collapsed [Ref A][], img ref ![alt][Ref A], "
        "missing [x][Missing].\n"
        "Shortcut [Ref A], img shortcut ![Ref A], unknown [Nope], "
        "followed by [Ref A](not-closed and [Ref A][not-closed.\n"
        "[first short]: first.md\n"
        "[ref a]: target.md\n"
    )
    routes = list(iter_route_links(doc))
    assert routes == [
        LinkTarget(line=2, target="a.md", is_image=False, form=LinkForm.INLINE),
        LinkTarget(line=3, target="target.md", is_image=False, form=LinkForm.REFERENCE),
        LinkTarget(line=3, target="target.md", is_image=False, form=LinkForm.REFERENCE),
        LinkTarget(line=1, target="first.md", is_image=False, form=LinkForm.SHORTCUT),
        LinkTarget(line=4, target="target.md", is_image=False, form=LinkForm.SHORTCUT),
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", IgnoredTargetReason.EMPTY),
        ("   ", IgnoredTargetReason.EMPTY),
        ("#section", IgnoredTargetReason.FRAGMENT),
        ("?query=1", IgnoredTargetReason.FRAGMENT),
        ("https://example.com/page", IgnoredTargetReason.URI),
        ("mailto:user@example.com", IgnoredTargetReason.URI),
        ("/etc/hosts", IgnoredTargetReason.ABSOLUTE),
        ("\\windows\\path", IgnoredTargetReason.ABSOLUTE),
        ("~/notes.md", IgnoredTargetReason.ABSOLUTE),
        ("assets/diagram.PNG", IgnoredTargetReason.IMAGE),
        ("docs/guide.md", None),
        ("docs/guide.md#intro?v=1", None),
    ],
)
def test_ignored_target_reason_classifications(
    raw: str,
    expected: IgnoredTargetReason | None,
) -> None:
    assert ignored_target_reason(raw) is expected


def test_local_relative_path_decodes_and_rejects_ignored_or_nul() -> None:
    assert local_relative_path("docs/my%20guide.md#top?x=1") == Path("docs/my guide.md")
    assert local_relative_path("https://example.com") is None
    assert local_relative_path("img.svg") is None
    assert local_relative_path("bad%00name.md") is None
    assert local_relative_path("bad\x00name.md") is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", None),
        ("   #anchor", None),
        ("?only-query=1", None),
        ("https://example.com/a", None),
        ("mailto:dev@example.com", None),
        ("/abs/path.md", ""),
        ("\\abs\\path.md", ""),
        (".", ""),
        ("./", ""),
        ("..", ""),
        ("../escape.md", ""),
        ("a/../../escape.md", ""),
        ("./docs/sub/../guide.md#part", "docs/guide.md"),
        ("docs\\nested\\file.md?q=1", "docs/nested/file.md"),
    ],
)
def test_normalize_relative_link_three_way_contract(
    raw: str,
    expected: str | None,
) -> None:
    assert normalize_relative_link(raw) == expected
