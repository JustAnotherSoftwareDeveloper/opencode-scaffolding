"""Reject local research provenance in the final Python-family skill documents."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
FAMILY = (
    "python-project-writer",
    "python-project-test-writer",
    "python-project-dependencies",
    "python-quality-workflow",
    "python-package-distribution",
    "python-project-reference",
    "python-domain-planning",
    "python-source-style-guide",
)

# Match local planning paths and provenance labels; allow skill links and
# publisher URLs. Inference identifiers are local evidence labels as well, so
# the identifier branch covers claim, dossier, and inference forms.
PROVENANCE_REFERENCE = re.compile(
    r"(?:"
    r"(?:\.research|\.plans/(?:[^\s/)]+/)*research)"
    r"(?:/|(?=[\s)#`'\"\]),]))"
    r"|\bresearch[- ](?:artifacts?|bundles?|records?|claims?)\b"
    r"|\b(?:according to|based on|as shown in|from)\s+(?:the\s+)?research\b"
    r"|\b(?:claim|dossier|inference)s?\s+[A-Z]\d+\b"
    r"|\b(?:C|D|I)\d{2,}\b"
    r"|(?:\.proposals)(?:/|(?=[\s)#`'\"\]),]))"
    r"|\bPROPOSAL\.md\b"
    r"|\b\d{8}-\d{6}-python-[a-z0-9-]+\b"
    r"|\baccess[- ]logs?\b"
    r"|\b(?:accessed|retrieved)\s+on\s+\d{4}-\d{2}-\d{2}\b"
    r")",
    re.IGNORECASE,
)


def _provenance_references(
    documents: Iterable[tuple[str, str]],
) -> list[str]:
    """Return each provenance match with its 1-based document line."""
    findings: list[str] = []
    for location, text in documents:
        for match in PROVENANCE_REFERENCE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"{location}:{line}: {match.group(0)}")
    return findings


@pytest.mark.parametrize(
    "text",
    [
        "[source](../../.research/runtime/README.md)",
        "Evidence path: `.research/runtime/answer.md`",
        "See .plans/123/research/claims.md for provenance.",
        "This research artifact informed the recommendation.",
        "This research bundle informed the recommendation.",
        "This research record informed the recommendation.",
        "This research claim informed the recommendation.",
        "According to the research, this is supported.",
        "Based on the research, this is supported.",
        "As shown in the research, this is supported.",
        "The conclusion follows from the research.",
        "The conclusion follows claim C12.",
        "The conclusion follows dossier D07.",
        "The conclusion follows inference I01.",
        "The unlabelled identifier C12 appears here.",
        "The unlabelled identifier I01 appears here.",
        "See .proposals/123/requirements/notes.md.",
        "Read PROPOSAL.md before using this page.",
        "Source: 20261116-154500-python-family-upgrade",
        "Access log: publisher response recorded.",
        "The page was retrieved on 2026-11-16.",
    ],
    ids=[
        "research-path",
        "research-path-inline-code",
        "plans-research-path",
        "research-artifact",
        "research-bundle",
        "research-record",
        "research-claim",
        "according-to-research",
        "based-on-research",
        "as-shown-in-research",
        "from-research",
        "claim-identifier",
        "dossier-identifier",
        "inference-identifier",
        "standalone-claim-identifier",
        "standalone-inference-identifier",
        "proposals-path",
        "proposal-file",
        "dated-bundle",
        "access-log",
        "access-date",
    ],
)
def test_research_paths_and_provenance_are_rejected(text: str) -> None:
    """Reject every local provenance form fixed by the plan."""
    assert _provenance_references([("sample.md", text)])


def test_final_skill_internal_and_external_links_are_allowed() -> None:
    """Do not flag skill-relative links, publisher URLs, or ordinary headings."""
    text = (
        "# Runtime And Importability\n"
        "## Limits And Evidence\n"
        "## Research Notes\n"
        "[Focused guide](reference/guide.md)\n"
        "[Sibling route](../../python-source-style-guide/reference/README.md)\n"
        "[Publisher docs](https://docs.python.org/3/library/importlib.html)\n"
        "`python-source-style-guide -> reference/python-source-style-guide.md`\n"
        "The publisher documents HTTP 404 responses.\n"
        "[Status reference](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/404)\n"
    )
    assert _provenance_references([("sample.md", text)]) == []


def test_multiple_findings_report_each_line() -> None:
    """Report every finding in a document with its own 1-based line."""
    text = (
        "# Sample page\n"
        "An ordinary paragraph.\n"
        "The conclusion follows claim C12.\n"
        "More ordinary prose.\n"
        "See .research/runtime/answer.md for provenance.\n"
        "And a second identifier I01.\n"
    )
    assert _provenance_references([("sample.md", text)]) == [
        "sample.md:3: claim C12",
        "sample.md:5: .research/",
        "sample.md:6: I01",
    ]


def test_every_final_python_family_markdown_document_has_no_research_reference() -> (
    None
):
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
    assert _provenance_references(documents) == []
