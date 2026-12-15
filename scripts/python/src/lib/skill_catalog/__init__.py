"""OpenCode skill catalog discovery, parsing, and precedence resolution."""

from __future__ import annotations

from .discovery import (
    CatalogDiscoveryError,
    CollectionOutput,
    collect_skills,
    discover_all_skills,
    discover_skills_from_root,
    get_standard_search_roots,
)
from .models import SOURCE_PRIORITY, Skill, SkillIndex
from .parser import extract_frontmatter, parse_skill_md
from .skill_class import SkillClass

__all__ = [
    "SOURCE_PRIORITY",
    "CatalogDiscoveryError",
    "CollectionOutput",
    "Skill",
    "SkillClass",
    "SkillIndex",
    "collect_skills",
    "discover_all_skills",
    "discover_skills_from_root",
    "extract_frontmatter",
    "get_standard_search_roots",
    "parse_skill_md",
]
