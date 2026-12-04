"""Validation check functions for skill directories."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from lib.collect_skills.parser import SKILL_NAME_RE
from lib.skill_metadata import SkillMetadataError, normalize_skill_metadata

from .helpers import (
    CONDITIONAL_CLAUSE_PATTERN,
    CONDITIONAL_END_PATTERN,
    CONDITIONAL_START_PATTERN,
    DEFAULT_DESCRIPTION_PREFIX,
    DESCRIPTIVE_COPULA_PATTERN,
    NONFINITE_PASSIVE_PATTERN,
    PASSIVE_VOICE_PATTERNS,
    PLACEHOLDER_PATTERN,
    PLANNING_DESCRIPTION_PREFIX,
    RELATIVE_LINK_PATTERN,
    VALID_CLASSES,
    _is_in_skip_directory,
    _parse_frontmatter,
    _read_skill_md,
)


@dataclass
class CheckResult:
    """Result of a single validation check."""

    name: str
    passed: bool
    detail: str


# ---------------------------------------------------------------------------
# Individual checks (1-10)
# ---------------------------------------------------------------------------


def check_frontmatter_valid(skill_dir: Path) -> CheckResult:
    """Check 1: Frontmatter YAML is valid and contains required tag metadata."""
    content = _read_skill_md(skill_dir)
    if content is None:
        return CheckResult("frontmatter-valid", False, "SKILL.md not found")

    fm = _parse_frontmatter(content)
    if fm is None:
        return CheckResult(
            "frontmatter-valid", False, "Frontmatter YAML is missing or invalid"
        )

    try:
        normalize_skill_metadata(fm)
    except SkillMetadataError as exc:
        return CheckResult(
            "frontmatter-valid",
            False,
            f"Selection metadata is invalid: {exc}",
        )

    # Verify scalar required values.
    for key in {"name", "description", "class"}:
        val = fm.get(key)
        if not isinstance(val, str) or not val.strip():
            return CheckResult(
                "frontmatter-valid",
                False,
                f"Field '{key}' is missing or empty",
            )
    name = fm.get("name")
    if isinstance(name, str) and not SKILL_NAME_RE.fullmatch(name):
        return CheckResult(
            "frontmatter-valid", False, "Field 'name' has invalid syntax"
        )

    return CheckResult(
        "frontmatter-valid",
        True,
        "Valid frontmatter with name, description, selection profile, class",
    )


def check_name_matches_dir(skill_dir: Path) -> CheckResult:
    """Check 2: name matches the parent directory name."""
    content = _read_skill_md(skill_dir)
    if content is None:
        return CheckResult("name-matches-dir", False, "SKILL.md not found")

    fm = _parse_frontmatter(content)
    if fm is None:
        return CheckResult(
            "name-matches-dir", False, "Cannot check name: frontmatter invalid"
        )

    skill_name = fm.get("name", "")
    dir_name = skill_dir.name

    if skill_name == dir_name:
        return CheckResult(
            "name-matches-dir",
            True,
            f"name '{skill_name}' matches directory '{dir_name}'",
        )
    return CheckResult(
        "name-matches-dir",
        False,
        f"name '{skill_name}' does not match directory '{dir_name}'",
    )


def check_description_prefix(skill_dir: Path) -> CheckResult:
    """Check that description uses the prefix required by its class."""
    content = _read_skill_md(skill_dir)
    if content is None:
        return CheckResult("description-prefix", False, "SKILL.md not found")

    fm = _parse_frontmatter(content)
    if fm is None:
        return CheckResult(
            "description-prefix",
            False,
            "Cannot check description: frontmatter invalid",
        )

    desc = fm.get("description", "")
    skill_class = fm.get("class", "")

    if skill_class == "planning":
        if desc.startswith(PLANNING_DESCRIPTION_PREFIX):
            return CheckResult(
                "description-prefix",
                True,
                "Description starts with "
                f"'{PLANNING_DESCRIPTION_PREFIX}' as required for "
                "planning class",
            )
        return CheckResult(
            "description-prefix",
            False,
            "Planning skill description must start with "
            f"'{PLANNING_DESCRIPTION_PREFIX}', got: '{desc[:80]}...'",
        )

    if desc.startswith(DEFAULT_DESCRIPTION_PREFIX):
        return CheckResult(
            "description-prefix",
            True,
            f"Description starts with '{DEFAULT_DESCRIPTION_PREFIX}'",
        )
    return CheckResult(
        "description-prefix",
        False,
        f"Description must start with '{DEFAULT_DESCRIPTION_PREFIX}', "
        f"got: '{desc[:80]}...'",
    )


def check_class_valid(skill_dir: Path) -> CheckResult:
    """Check 4: class is one of the six valid values."""
    content = _read_skill_md(skill_dir)
    if content is None:
        return CheckResult("class-valid", False, "SKILL.md not found")

    fm = _parse_frontmatter(content)
    if fm is None:
        return CheckResult(
            "class-valid", False, "Cannot check class: frontmatter invalid"
        )

    skill_class = fm.get("class", "")
    if skill_class in VALID_CLASSES:
        return CheckResult(
            "class-valid", True, f"Class '{skill_class}' is valid"
        )
    valid_list = ", ".join(sorted(VALID_CLASSES))
    return CheckResult(
        "class-valid",
        False,
        f"Class '{skill_class}' is not valid. Must be one of: {valid_list}",
    )


_FENCED_CODE_PATTERN = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
_HTML_COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)
_MARKDOWN_DESTINATION_PATTERN = re.compile(
    r"(!?)\[[^\]]*\]\(([^)\s]+\.md(?:#[^)]*)?)\)"
)
_INLINE_CODE_PATH_PATTERN = re.compile(r"`([^`\s]+\.md(?:#[^`\s]*)?)`")


def _named_md_targets(text: str) -> list[str]:
    """Return relative .md destinations named by links or inline code.

    Fenced code blocks and HTML comments are not live prose, so their
    example links do not count as routes.
    """
    live = _FENCED_CODE_PATTERN.sub("", text)
    live = _HTML_COMMENT_PATTERN.sub("", live)
    targets = [
        match.group(2)
        for match in _MARKDOWN_DESTINATION_PATTERN.finditer(live)
        if not match.group(1)
    ]
    targets.extend(
        match.group(1) for match in _INLINE_CODE_PATH_PATTERN.finditer(live)
    )
    return targets


def _relative_md_path(raw: str) -> str | None:
    """Return a cleaned local relative path, or None for external targets."""
    target = raw.strip()
    if not target or target.startswith(("http://", "https://", "mailto:", "/")):
        return None
    target = target.split("#", 1)[0].split("?", 1)[0]
    while target.startswith("./"):
        target = target[2:]
    if not target:
        return None
    return target


def _resolve_within(base: Path, target: str) -> Path | None:
    """Resolve target under base, or None when it escapes base."""
    resolved = (base / target).resolve()
    try:
        resolved.relative_to(base.resolve())
    except ValueError:
        return None
    return resolved


def _is_named_reference_path(target: str) -> bool:
    return target == "reference" or target.startswith("reference/")


def check_reference_route(skill_dir: Path) -> CheckResult:
    """Check 6: SKILL.md routes local reference files without an index."""
    reference_dir = skill_dir / "reference"
    has_reference_files = reference_dir.is_dir() and any(
        candidate.is_file() for candidate in reference_dir.rglob("*")
    )

    content = _read_skill_md(skill_dir)
    if content is None:
        if has_reference_files:
            return CheckResult("reference-route", False, "SKILL.md not found")
        return CheckResult(
            "reference-route", True, "No local reference files to route"
        )

    reference_root = reference_dir.resolve()
    readme_path = (reference_dir / "README.md").resolve()
    missing: list[str] = []
    direct_route: str | None = None
    readme_named = False

    for raw in _named_md_targets(content):
        target = _relative_md_path(raw)
        if target is None or not _is_named_reference_path(target):
            continue
        resolved = _resolve_within(skill_dir, target)
        if resolved is None or not resolved.is_file():
            missing.append(target)
            continue
        if resolved == readme_path:
            readme_named = True
        else:
            try:
                resolved.relative_to(reference_root)
            except ValueError:
                continue
            if direct_route is None:
                direct_route = target

    index_route = False
    if readme_named:
        readme_text = (reference_dir / "README.md").read_text(encoding="utf-8")
        for raw in _named_md_targets(readme_text):
            target = _relative_md_path(raw)
            if target is None:
                continue
            resolved = _resolve_within(reference_dir, target)
            if resolved is None:
                continue
            if not resolved.is_file():
                missing.append(f"reference/{target}")
                continue
            if resolved != readme_path:
                index_route = True

    missing = list(dict.fromkeys(missing))
    if missing:
        detail_lines = missing[:5]
        if len(missing) > 5:
            detail_lines.append(f"... and {len(missing) - 5} more")
        return CheckResult(
            "reference-route",
            False,
            "Named local reference path does not resolve: "
            + "; ".join(detail_lines),
        )
    if not has_reference_files:
        return CheckResult(
            "reference-route", True, "No local reference files to route"
        )
    if direct_route is not None:
        return CheckResult(
            "reference-route",
            True,
            f"Entrypoint routes local reference detail: {direct_route}",
        )
    if index_route:
        return CheckResult(
            "reference-route",
            True,
            "Entrypoint routes reference/README.md with resolvable files",
        )
    return CheckResult(
        "reference-route",
        False,
        "Local reference files exist but SKILL.md names no route to a detail "
        "file or a non-empty reference/README.md",
    )


def check_no_examples_section(skill_dir: Path) -> CheckResult:
    """Check 7: No examples section present in SKILL.md."""
    content = _read_skill_md(skill_dir)
    if content is None:
        return CheckResult("no-examples-section", False, "SKILL.md not found")

    if re.search(r"^##\s+Examples\b", content, re.MULTILINE):
        return CheckResult(
            "no-examples-section",
            False,
            "SKILL.md contains an '## Examples' section",
        )
    return CheckResult("no-examples-section", True, "No examples section found")


def check_no_declarative_voice(skill_dir: Path) -> CheckResult:
    """Check 8: No procedural sentence uses declarative voice."""
    violations: list[str] = []
    md_files = list(skill_dir.rglob("*.md"))

    if not md_files:
        return CheckResult("no-declarative-voice", False, "No .md files found")

    skill_text = _read_skill_md(skill_dir)
    metadata = _parse_frontmatter(skill_text) if skill_text else None
    # Documentation-class skills are passive data stores and, by contract, have
    # no execution steps whose voice this procedural check can assess.
    if metadata and metadata.get("class") == "documentation":
        return CheckResult(
            "no-declarative-voice",
            True,
            "No procedural prose to check in documentation-class skill",
        )

    for md_file in md_files:
        # Skip schemas/, templates/, and reference/ per style guide exceptions
        # Reference facts have an explicit declarative-voice exception.
        if _is_in_skip_directory(
            md_file, skill_dir, frozenset({"schemas", "templates", "reference"})
        ):
            continue

        text = md_file.read_text(encoding="utf-8")
        # Selection metadata describes fit and is not procedural prose.
        if md_file.name == "SKILL.md":
            frontmatter = re.match(r"^---\s*\n.*?\n---\s*\n", text, re.DOTALL)
            if frontmatter:
                text = text[frontmatter.end() :]
        lines = text.split("\n")
        conditional_continuation = False
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            # Skip headings, empty, code fences, list markers, frontmatter
            if not stripped or stripped.startswith(
                ("#", "- ", "* ", "```", "---", ">")
            ):
                continue
            if re.match(r"^\d+\.", stripped):
                continue

            # Check for passive voice or hedging in procedural prose lines.
            prose = stripped
            if conditional_continuation:
                comma = prose.find(",")
                if comma >= 0:
                    prose = prose[comma + 1 :]
                    conditional_continuation = False
                elif re.search(r"[.!?]\s*$", prose):
                    prose = ""
                    conditional_continuation = False
                else:
                    prose = ""
                    continue
            elif CONDITIONAL_START_PATTERN.search(prose):
                comma = prose.find(",")
                if comma >= 0:
                    prose = prose[comma + 1 :]
                elif re.search(r"[.!?]\s*$", prose):
                    prose = ""
                else:
                    conditional_continuation = True
                    prose = ""
            elif CONDITIONAL_END_PATTERN.search(prose):
                conditional_continuation = True
                prose = ""
            else:
                conditional_clause = CONDITIONAL_CLAUSE_PATTERN.search(prose)
                if conditional_clause:
                    prose = prose[: conditional_clause.start()]
                    conditional_continuation = not bool(
                        re.search(r"[.!?:]\s*$", stripped)
                    )
            if prose and not conditional_continuation:
                following_condition = CONDITIONAL_CLAUSE_PATTERN.search(prose)
                if following_condition:
                    condition_start = following_condition.start()
                    condition_text = prose[condition_start:]
                    prose = prose[:condition_start]
                    conditional_continuation = not bool(
                        re.search(r"[.!?:]\s*$", condition_text)
                    )
            prose = NONFINITE_PASSIVE_PATTERN.sub("", prose)
            prose = DESCRIPTIVE_COPULA_PATTERN.sub("", prose)
            if PASSIVE_VOICE_PATTERNS.search(prose):
                violations.append(f"{md_file.name}:{i}: '{stripped[:80]}'")

    if violations:
        detail_lines = violations[:5]
        if len(violations) > 5:
            detail_lines.append(f"... and {len(violations) - 5} more")
        return CheckResult(
            "no-declarative-voice", False, "; ".join(detail_lines)
        )
    return CheckResult(
        "no-declarative-voice",
        True,
        "No declarative voice or passive constructions detected",
    )


def check_no_placeholders(skill_dir: Path) -> CheckResult:
    """Check 9: No un-replaced <<placeholders>> remain."""
    violations: list[str] = []
    md_files = list(skill_dir.rglob("*.md"))

    if not md_files:
        return CheckResult("no-placeholders", False, "No .md files found")

    for md_file in md_files:
        # Skip templates/ — they intentionally contain <<placeholders>>.
        # Reference code blocks can contain intentional placeholders.
        if _is_in_skip_directory(
            md_file, skill_dir, frozenset({"templates", "reference"})
        ):
            continue
        text = md_file.read_text(encoding="utf-8")
        for i, line in enumerate(text.split("\n"), 1):
            if PLACEHOLDER_PATTERN.search(line):
                violations.append(f"{md_file.name}:{i}: '{line.strip()[:60]}'")

    if violations:
        detail_lines = violations[:5]
        if len(violations) > 5:
            detail_lines.append(f"... and {len(violations) - 5} more")
        return CheckResult("no-placeholders", False, "; ".join(detail_lines))
    return CheckResult(
        "no-placeholders", True, "No unreplaced <<placeholders>> found"
    )


def check_cross_references_exist(skill_dir: Path) -> CheckResult:
    """Check 10: Relative cross-references point to existing skill files."""
    md_files = list(skill_dir.rglob("*.md"))
    broken_refs: list[str] = []

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        # Find all relative markdown links: ](./path/to/file.md)
        for match in RELATIVE_LINK_PATTERN.finditer(text):
            link = match.group(0)
            # Extract path between ]( and )
            path_str = link[2:-1]  # strip "](" and ")"
            # Remove anchor if present
            if "#" in path_str:
                path_str = path_str.split("#")[0]

            # Resolve relative to the skill directory root
            # Links starting with ./ are relative to the skill dir
            ref_path = (skill_dir / path_str).resolve()
            if not ref_path.is_file():
                # Also try relative to the file containing the link
                alt_path = (md_file.parent / path_str).resolve()
                if not alt_path.is_file():
                    broken_refs.append(
                        f"in {md_file.name}: '{link}' -> {ref_path.name} "
                        "(not found)"
                    )

    if broken_refs:
        detail_lines = broken_refs[:5]
        if len(broken_refs) > 5:
            detail_lines.append(f"... and {len(broken_refs) - 5} more")
        return CheckResult(
            "cross-references-exist", False, "; ".join(detail_lines)
        )
    return CheckResult(
        "cross-references-exist",
        True,
        "All relative cross-references resolve to existing files",
    )
