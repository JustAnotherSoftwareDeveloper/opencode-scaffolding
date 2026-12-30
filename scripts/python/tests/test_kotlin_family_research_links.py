"""Reject local research provenance in Kotlin-family skill documents."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterable

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
FAMILY = (
    "kotlin-domain-planning",
    "enterprise-kotlin-writer",
    "android-kotlin-writer",
    "kotlin-style-guide",
    "kotlin-enterprise-architecture-guide",
    "kotlin-android-architecture-guide",
    "kotlin-tooling-guide",
    "kotlin-testing-guide",
)

# Match local paths and provenance labels; allow skill links and publisher URLs.
RESEARCH_REFERENCE = re.compile(
    r"(?:"
    r"(?:\.research|\.plans/(?:[^\s/)]+/)*research)(?:/|(?=[\s)#]))"
    r"|\bresearch[- ](?:artifact|bundle|record)s?\b"
    r"|\b(?:according to|based on|as shown in|from)\s+(?:the\s+)?research\b"
    r"|\b(?:claim|dossier)\s+C\d+\b"
    r"|\b\d{8,13}-kotlin-[a-z0-9-]+\b"
    r")",
    re.IGNORECASE,
)


def _research_references(
    documents: Iterable[tuple[str, str]],
) -> list[str]:
    """Return locations containing a local research path or provenance."""
    findings: list[str] = []
    for location, text in documents:
        match = RESEARCH_REFERENCE.search(text)
        if match:
            findings.append(f"{location}: {match.group(0)}")
    return findings


@pytest.mark.parametrize(
    "text",
    [
        "[source](../../.research/runtime/README.md)",
        "Evidence path: `.research/runtime/answer.md`",
        "See .plans/123/research/claims.md for provenance.",
        "This research bundle informed the recommendation.",
        "According to the research, this is supported.",
        "The conclusion follows claim C12.",
        "Source: 20261226-kotlin-ecosystem-research",
        "Source: 1798299034479-kotlin-enterprise-android-ecosystem",
    ],
)
def test_research_artifact_paths_and_provenance_are_rejected(text: str) -> None:
    """Reject path, Markdown-link, bundle, and claim-only provenance forms."""
    assert _research_references([("sample.md", text)])


def test_final_skill_internal_and_external_links_are_allowed() -> None:
    """Do not flag normal final-skill references or external source URLs."""
    text = (
        "[Focused guide](reference/guide.md)\n"
        "[Publisher docs](https://kotlinlang.org/docs/coding-conventions.html)\n"
        "[Android docs](https://developer.android.com/build/releases/gradle-plugin)\n"
    )
    assert _research_references([("sample.md", text)]) == []


def test_every_kotlin_family_markdown_has_no_research_reference() -> None:
    """Scan every entrypoint and progressive disclosure, including new files."""
    assert len(FAMILY) == 8

    documents: list[tuple[str, str]] = []
    for skill in FAMILY:
        workspace = ROOT / "skills" / skill
        assert (workspace / "SKILL.md").is_file(), (
            f"missing final skill entrypoint: {workspace / 'SKILL.md'}"
        )
        documents.extend(
            (
                path.relative_to(ROOT).as_posix(),
                path.read_text(encoding="utf-8"),
            )
            for path in sorted(workspace.rglob("*.md"))
        )

    assert documents
    assert _research_references(documents) == []
