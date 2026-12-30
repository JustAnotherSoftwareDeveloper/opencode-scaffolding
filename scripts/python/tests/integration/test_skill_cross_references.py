"""Check explicit skill loading and the skill-to-document reference contract."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml

from tests.helpers import REPO_ROOT

pytestmark = pytest.mark.integration

ROOT = REPO_ROOT
SKILLS = ROOT / "skills"
CROSS_REFERENCE = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*) -> ([^`\n]+)`")
PLACEHOLDER_REFERENCES = frozenset({("skill-name", "path[#anchor]")})
CONSUMERS = (
    "skill-factory",
    "skill-reviewer",
    "generic-analysis",
    "generic-audit",
    "generic-executor",
    "generic-research",
    "breakdown-tasks",
    "proposal",
    "plan-writer",
    "plan-audit",
    "skill-script-python-writer",
    "skill-architect",
    "enterprise-python-writer",
)


@pytest.mark.parametrize("consumer", CONSUMERS)
def test_cross_references_resolve_within_the_named_passive_skill(
    consumer: str,
) -> None:
    """Verify each skill reference resolves within its named workspace."""
    consumer_root = SKILLS / consumer
    references = [
        (doc_path, match)
        for doc_path in sorted(consumer_root.rglob("*.md"))
        for match in CROSS_REFERENCE.finditer(doc_path.read_text(encoding="utf-8"))
        if match.groups() not in PLACEHOLDER_REFERENCES
    ]
    assert references, (
        f"{consumer_root}: expected explicit skill-to-document references"
    )

    for source, match in references:
        name, destination = match.groups()
        workspace = SKILLS / name
        entry_point = workspace / "SKILL.md"
        assert entry_point.is_file(), f"{source}: unknown referenced skill {name}"
        entry_text = entry_point.read_text(encoding="utf-8")
        metadata = yaml.safe_load(entry_text.split("---", 2)[1])
        assert metadata["name"] == name
        assert metadata["class"] in {"planning", "documentation"}

        document, separator, fragment = destination.partition("#")
        if document:
            path = Path(document)
            assert not path.is_absolute()
            assert ".." not in path.parts
            assert path.suffix == ".md"
            target = (workspace / path).resolve()
            assert target.is_relative_to(workspace.resolve())
            assert target.is_file(), f"{source}: missing destination {destination}"
            target_text = target.read_text(encoding="utf-8")
        else:
            assert separator
            assert fragment
            target_text = entry_text

        if separator:
            headings = re.findall(r"^#{1,6}\s+(.+)$", target_text, re.MULTILINE)
            anchors = {
                re.sub(r"[^\w-]", "", heading.lower().replace(" ", "-"))
                for heading in headings
            }
            assert fragment in anchors, f"{source}: missing heading {destination}"


def test_plan_writer_loads_shared_semantics_and_planning_skills() -> None:
    """Verify plan-writer collects and loads task-contract and planning."""
    text = (SKILLS / "plan-writer" / "SKILL.md").read_text(encoding="utf-8")
    lowered = " ".join(text.split()).lower()
    assert "collect-skills --class planning" in lowered
    assert "collect-skills --class documentation" in lowered
    assert "load `task-contract` via the `skill` tool" in lowered
    assert "load each via the `skill` tool" in lowered
    assert "markdown-writing-guide -> reference/writing-quality.md" in lowered
    assert "block on non-zero exit" in lowered


def test_breakdown_tasks_loads_planning_skills_via_skill_tool() -> None:
    """Verify breakdown-tasks collects and loads planning and task-contract."""
    text = (SKILLS / "breakdown-tasks" / "SKILL.md").read_text(encoding="utf-8")
    lowered = " ".join(text.split()).lower()
    assert "collect-skills --class planning" in lowered
    assert "load `task-contract` via the `skill` tool" in lowered
    assert "load each via the `skill` tool" in lowered
    assert "reading `skill.md` does not substitute for loading it" in lowered
    assert "block on an absent winner, stale path, or load failure" in lowered


def test_cross_reference_policy_is_indexed_and_loads_before_resolution() -> None:
    """Verify cross-reference guidance is indexed and loaded before use."""
    policy = SKILLS / "skill-authoring-guide/reference/cross-references.md"
    text = policy.read_text(encoding="utf-8")
    index = (SKILLS / "skill-authoring-guide/SKILL.md").read_text(encoding="utf-8")
    assert "./reference/cross-references.md" in index
    assert (
        "Load that skill through the skill tool before relying on its guidance" in text
    )
    assert "does not satisfy this step" in text
    assert "does not load transitively" in text
    assert "heading fragment" in text
    assert (
        "Do not use relative Markdown hyperlinks into sibling skill directories" in text
    )


def test_plan_audit_routes_to_audit_directory() -> None:
    """Verify audits load task-contract guidance and use the audit directory."""
    text = " ".join(
        (SKILLS / "plan-audit/SKILL.md").read_text(encoding="utf-8").split()
    )
    assert "Load `task-contract` via the `skill` tool" in text
    assert "task-contract -> reference/slicing-and-granularity.md" in text
    assert "repository-root `.audit/`" in text
    assert "never overwriting an existing report" in text
    assert ".analysis/" not in text


def test_skill_review_reports_use_the_audit_directory() -> None:
    """Verify skill reviews publish reports under repository-root .audit/."""
    text = " ".join(
        (SKILLS / "skill-reviewer/SKILL.md").read_text(encoding="utf-8").split()
    )
    report_route = text.split("Publish one conformance report", 1)[1].split(
        "## Self-Validation", 1
    )[0]
    assert "repository-root `.audit/<epoch-ms>-<slug>.md`" in text
    assert "The conformance report is under repository-root `.audit/`" in text
    assert "Do not use this destination for ordinary analyses" in text
    assert ".analysis/" not in report_route


def test_generic_analysis_and_generic_audit_have_separate_routes() -> None:
    """Verify generic-analysis uses .analysis/ and generic-audit uses .audit."""
    analysis = (SKILLS / "generic-analysis/SKILL.md").read_text(encoding="utf-8")
    assert "$CWD/.analysis/<unix-epoch-milliseconds>-<summary-slug>.md" in analysis
    assert "generic-audit" in analysis
    assert ".audit/<" not in analysis

    audit = (SKILLS / "generic-audit/SKILL.md").read_text(encoding="utf-8")
    assert (
        "repository-root `.audit/<unix-epoch-milliseconds>-<summary-slug>.md`" in audit
    )
    assert "read-only" in audit.lower()
    assert "plan-audit" in audit
    assert "skill-reviewer" in audit


def test_audit_directory_is_ignored() -> None:
    """Verify the repository ignore rule excludes audit reports."""
    ignore_text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    ignore_rules = ignore_text.splitlines()
    assert ".audit/" in ignore_rules
    result = subprocess.run(
        [
            "git",
            "check-ignore",
            "--verbose",
            "--no-index",
            ".audit/audit-routing-regression.md",
        ],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert ".gitignore" in result.stdout
    assert ".audit/" in result.stdout


def test_offloading_audit_reports_do_not_live_in_the_repository_root() -> None:
    """Verify offloading audit reports are not loose root files."""
    assert not list(ROOT.glob("static-operation-skill-offloading-*audit*.md"))
