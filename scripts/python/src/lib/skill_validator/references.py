"""REF-001: canonical cross-skill reference grammar and passive target checks.

The canonical grammar is one inline code span containing a canonical skill name,
`->`, and either a Markdown document path relative to the target skill's root or a
heading fragment on the target entrypoint. Targets must resolve to existing passive
(`planning` or `documentation`) skills inside the skills inventory.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote

from lib.fs import FileBoundaryError, contain_path
from lib.markdown import iter_inline_code

from .diagnostics import Diagnostic, RuleId, Severity
from .frontmatter import parse_entrypoint

if TYPE_CHECKING:
    from .frontmatter import ParsedEntrypoint
    from .scope import SkillWorkspace

_ARROW_REFERENCE = re.compile(
    r"^(?P<name>[a-z][a-z0-9]*(?:-[a-z0-9]+)*)[ \t]+->[ \t]+"
    r"(?P<destination>\S+)$"
)


@dataclass(frozen=True, slots=True, kw_only=True)
class CanonicalReference:
    """Single canonical inline-code cross-skill reference.

    Attributes:
        line: One-based line number of the inline code span in the source document.
        skill: Target canonical skill identifier before `->`.
        destination: Target skill-relative Markdown path or `#fragment` after `->`.
    """

    line: int
    skill: str
    destination: str


def iter_canonical_references(text: str) -> list[CanonicalReference]:
    """Extract unambiguous canonical cross-skill references from Markdown prose.

    Unrecognized inline code spans, non-Markdown relative destinations, empty `#`
    fragments, and chained arrows are ignored.

    Args:
        text: Source Markdown document text.

    Returns:
        List of CanonicalReference records in document order.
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
            CanonicalReference(
                line=span.line,
                skill=match.group("name"),
                destination=destination,
            )
        )
    return references


def default_skills_root(workspace: SkillWorkspace) -> Path:
    """Infer the most likely skills inventory root for a workspace.

    Args:
        workspace: Selected skill workspace whose parent hierarchy is inspected.

    Returns:
        Parent directory when named `skills`, a sibling `skills` directory if present,
        or the workspace's parent directory as fallback.
    """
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
    line: int | None,
    message: str,
) -> Diagnostic:
    return Diagnostic(
        rule=RuleId.REF_001,
        severity=Severity.ERROR,
        message=message,
        path=workspace.display(document),
        line=line,
    )


def _load_target_entrypoint(
    inventory: Path,
    name: str,
) -> tuple[Path, ParsedEntrypoint] | None:
    try:
        target_root = contain_path(inventory, Path(name))
    except FileBoundaryError:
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
    target: tuple[Path, ParsedEntrypoint] | None,
) -> list[Diagnostic]:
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
                "referenced skill name does not match its directory: "
                f"{reference.skill}",
            )
        ]
    if not profile.skill_class.is_passive:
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
    try:
        candidate = contain_path(target_root, Path(path_part))
    except FileBoundaryError:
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
    """Apply `REF-001` to every scoped document in a skill workspace.

    Target skill metadata lookups are memoized for the duration of this check run so
    repeated references to the same passive skill parse its `SKILL.md` only once.

    Args:
        workspace: Selected skill workspace to validate.
        skills_root: Optional skills inventory directory; inferred when omitted.

    Returns:
        List of `REF-001` error diagnostics.
    """
    inventory = (
        skills_root if skills_root is not None else default_skills_root(workspace)
    )
    target_cache: dict[str, tuple[Path, ParsedEntrypoint] | None] = {}
    diagnostics: list[Diagnostic] = []
    for document in workspace.documents:
        loaded = workspace.read_document(document)
        if loaded.text is None:
            diagnostics.append(
                _reference_diagnostic(
                    workspace,
                    document,
                    None,
                    "document could not be read",
                )
            )
            continue
        for reference in iter_canonical_references(loaded.text):
            if reference.skill not in target_cache:
                target_cache[reference.skill] = _load_target_entrypoint(
                    inventory,
                    reference.skill,
                )
            diagnostics.extend(
                _check_target_skill(
                    workspace,
                    document,
                    reference,
                    target_cache[reference.skill],
                )
            )
    return diagnostics
