"""REF-001: canonical cross-skill reference grammar and target checks.

The grammar is one inline code span: a canonical skill name, ``->``, and a
Markdown document path relative to the loaded skill's base directory or a
heading fragment in the loaded entrypoint. Targets must be existing passive
planning or documentation skills. Anchors and runtime loading are not tested.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from .diagnostics import Diagnostic
from .frontmatter import ParsedEntrypoint, parse_entrypoint
from .markdown import iter_inline_code
from .scope import SkillWorkspace, read_text

_PASSIVE_CLASSES = frozenset({"planning", "documentation"})
_ARROW_REFERENCE = re.compile(
    r"^(?P<name>[a-z][a-z0-9]*(?:-[a-z0-9]+)*)[ \t]+->[ \t]+"
    r"(?P<destination>\S+)$"
)


@dataclass(frozen=True)
class CanonicalReference:
    """One inline-code cross-skill reference."""

    line: int
    skill: str
    destination: str


def iter_canonical_references(text: str) -> list[CanonicalReference]:
    """Return unambiguous canonical cross-skill references in *text*.

    Unrecognized inline code and arbitrary inline mentions are ignored.
    """
    references: list[CanonicalReference] = []
    for span in iter_inline_code(text):
        content = span.text.strip()
        if content.count("->") != 1:
            continue
        match = _ARROW_REFERENCE.fullmatch(content)
        if match is None:
            continue
        destination = match.group("destination")
        if destination == "#":
            continue
        path_part = destination.split("#", 1)[0]
        if not destination.startswith("#") and not path_part.endswith(".md"):
            continue
        references.append(
            CanonicalReference(span.line, match.group("name"), destination)
        )
    return references


def default_skills_root(workspace: SkillWorkspace) -> Path:
    """Return the most likely skills inventory root for a workspace."""
    parent = workspace.root.parent
    if parent.name == "skills":
        return parent
    nested = parent / "skills"
    if nested.is_dir():
        return nested
    return parent


def _reference_diagnostic(
    workspace: SkillWorkspace,
    document: Path,
    line: int,
    message: str,
) -> Diagnostic:
    """Build a REF-001 diagnostic for one source document."""
    return Diagnostic(
        "REF-001",
        "error",
        message,
        workspace.display(document),
        line,
    )


def _target_entrypoint(
    skills_root: Path, name: str
) -> tuple[Path, ParsedEntrypoint] | None:
    """Return the target skill root and parsed entrypoint when present.

    The resolved target root must stay inside the resolved skills inventory,
    and the entrypoint must stay inside that target root before it is read.
    """
    inventory = skills_root.resolve()
    target_root = (inventory / name).resolve()
    if not target_root.is_relative_to(inventory):
        return None
    entrypoint = target_root / "SKILL.md"
    if not entrypoint.is_file():
        return None
    parsed = parse_entrypoint(entrypoint, root=target_root)
    if parsed is None:
        return None
    return target_root, parsed


def _check_target_skill(
    workspace: SkillWorkspace,
    document: Path,
    reference: CanonicalReference,
    skills_root: Path,
) -> list[Diagnostic]:
    """Validate one reference target and return its diagnostics."""
    target = _target_entrypoint(skills_root, reference.skill)
    if target is None:
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                f"referenced skill does not exist: {reference.skill}",
            )
        ]
    target_root, parsed = target
    profile = parsed.profile
    if profile is None:
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                f"referenced skill metadata is invalid: {reference.skill}",
            )
        ]
    if profile.name != reference.skill:
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                f"referenced skill name does not match its directory: "
                f"{reference.skill}",
            )
        ]
    if profile.skill_class not in _PASSIVE_CLASSES:
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                "referenced skill is not passive planning or documentation: "
                f"{reference.skill}",
            )
        ]
    if reference.destination.startswith("#"):
        return []
    path_part = unquote(reference.destination.split("#", 1)[0])
    candidate = (target_root / path_part).resolve()
    if not candidate.is_relative_to(target_root):
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                "referenced document escapes the target skill workspace: "
                f"{reference.destination}",
            )
        ]
    if not candidate.is_file():
        return [
            _reference_diagnostic(
                workspace,
                document,
                reference.line,
                f"referenced document does not exist: {reference.destination}",
            )
        ]
    return []


def check_cross_references(
    workspace: SkillWorkspace,
    *,
    skills_root: Path | None = None,
) -> list[Diagnostic]:
    """Apply REF-001 to every scoped document.

    The rule validates the canonical grammar and the passive target skill. It
    does not test heading anchors or prove runtime loading.
    """
    inventory = skills_root or default_skills_root(workspace)
    diagnostics: list[Diagnostic] = []
    for document in workspace.documents:
        text = read_text(document, root=workspace.root)
        if text is None:
            diagnostics.append(
                _reference_diagnostic(
                    workspace,
                    document,
                    0,
                    "document could not be read",
                )
            )
            continue
        for reference in iter_canonical_references(text):
            diagnostics.extend(
                _check_target_skill(workspace, document, reference, inventory)
            )
    return diagnostics
