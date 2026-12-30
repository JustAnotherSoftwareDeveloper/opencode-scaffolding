"""Pure str-to-data Markdown scanning and YAML frontmatter parsing engine.

Exports FrontmatterError for malformed frontmatter; FrontmatterResult, LinkTarget,
LinkForm, IgnoredTargetReason, InlineCodeSpan, ReferenceDefinition, and MarkdownHeading
as immutable models; parse_frontmatter for bounded YAML headers; masking utilities; and
extract_headings, extract_section_body, iter_inline_code, iter_link_targets,
iter_route_links, ignored_target_reason, local_relative_path, and
normalize_relative_link for Markdown analysis.
"""

from __future__ import annotations

from .errors import FrontmatterError as FrontmatterError
from .frontmatter import DEFAULT_MAX_FRONTMATTER_BYTES as DEFAULT_MAX_FRONTMATTER_BYTES
from .frontmatter import DEFAULT_MAX_YAML_ALIASES as DEFAULT_MAX_YAML_ALIASES
from .frontmatter import parse_frontmatter as parse_frontmatter
from .masking import LineIndex as LineIndex
from .masking import mask_fenced_code as mask_fenced_code
from .masking import mask_html_comments as mask_html_comments
from .masking import mask_inline_code as mask_inline_code
from .masking import prose_text as prose_text
from .models import FrontmatterResult as FrontmatterResult
from .models import IgnoredTargetReason as IgnoredTargetReason
from .models import InlineCodeSpan as InlineCodeSpan
from .models import LinkForm as LinkForm
from .models import LinkTarget as LinkTarget
from .models import MarkdownHeading as MarkdownHeading
from .models import ReferenceDefinition as ReferenceDefinition
from .structure import extract_headings as extract_headings
from .structure import extract_section_body as extract_section_body
from .structure import ignored_target_reason as ignored_target_reason
from .structure import iter_inline_code as iter_inline_code
from .structure import iter_link_targets as iter_link_targets
from .structure import iter_route_links as iter_route_links
from .structure import local_relative_path as local_relative_path
from .structure import normalize_link_label as normalize_link_label
from .structure import normalize_relative_link as normalize_relative_link

__all__ = [
    "DEFAULT_MAX_FRONTMATTER_BYTES",
    "DEFAULT_MAX_YAML_ALIASES",
    "FrontmatterError",
    "FrontmatterResult",
    "IgnoredTargetReason",
    "InlineCodeSpan",
    "LineIndex",
    "LinkForm",
    "LinkTarget",
    "MarkdownHeading",
    "ReferenceDefinition",
    "extract_headings",
    "extract_section_body",
    "ignored_target_reason",
    "iter_inline_code",
    "iter_link_targets",
    "iter_route_links",
    "local_relative_path",
    "mask_fenced_code",
    "mask_html_comments",
    "mask_inline_code",
    "normalize_link_label",
    "normalize_relative_link",
    "parse_frontmatter",
    "prose_text",
]
