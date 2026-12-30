"""Offline OpenCode V2 skill catalog discovery, parsing, and precedence resolution.

Exports the CatalogDiscoveryError exception hierarchy for fail-closed handling;
SourceTier, SourceScope, SkillFormat, PrecedenceKey, SkillSource, DiscoveredSkillFile,
Skill, CollectionOutput, and re-exported SkillClass as immutable domain models;
single-pass JSONC parsing and config-source discovery utilities; search-root planning,
symlink-safe filesystem scanning, frontmatter parsing, SkillIndex resolution, and the
top-level collect_skills orchestration entry point.
"""

from __future__ import annotations

from lib.skill_metadata import SkillClass as SkillClass

from .config_sources import ConfigSkillRoot as ConfigSkillRoot
from .config_sources import ConfigSourceDiscovery as ConfigSourceDiscovery
from .config_sources import (
    discover_config_skill_sources as discover_config_skill_sources,
)
from .config_sources import extract_skill_entries as extract_skill_entries
from .discovery import collect_skills as collect_skills
from .discovery import discover_all_skills as discover_all_skills
from .discovery import discover_skills_from_root as discover_skills_from_root
from .errors import CatalogDiscoveryError as CatalogDiscoveryError
from .errors import ConfigSourceError as ConfigSourceError
from .errors import MalformedSkillError as MalformedSkillError
from .errors import SearchRootError as SearchRootError
from .errors import SkillCollisionError as SkillCollisionError
from .errors import UnresolvedSupportError as UnresolvedSupportError
from .index import SkillIndex as SkillIndex
from .jsonc import parse_jsonc as parse_jsonc
from .jsonc import strip_jsonc as strip_jsonc
from .models import CollectionOutput as CollectionOutput
from .models import DiscoveredSkillFile as DiscoveredSkillFile
from .models import PrecedenceKey as PrecedenceKey
from .models import Skill as Skill
from .models import SkillFormat as SkillFormat
from .models import SkillSource as SkillSource
from .models import SourceScope as SourceScope
from .models import SourceTier as SourceTier
from .models import default_precedence_for_scope as default_precedence_for_scope
from .models import scope_for_source_label as scope_for_source_label
from .parser import extract_frontmatter as extract_frontmatter
from .parser import parse_discovered_skill as parse_discovered_skill
from .parser import parse_skill_md as parse_skill_md
from .parser import parse_skill_text as parse_skill_text
from .plan_builder import SearchPlan as SearchPlan
from .roots import build_search_plan as build_search_plan
from .roots import default_system_config_dir as default_system_config_dir
from .roots import get_standard_search_roots as get_standard_search_roots
from .roots import iter_ancestors_farthest_first as iter_ancestors_farthest_first
from .scanner import MAX_NESTING_DEPTH as MAX_NESTING_DEPTH
from .scanner import ScanResult as ScanResult
from .scanner import scan_skill_root as scan_skill_root
from .serializers import serialize_skill as serialize_skill

__all__ = [
    "MAX_NESTING_DEPTH",
    "CatalogDiscoveryError",
    "CollectionOutput",
    "ConfigSkillRoot",
    "ConfigSourceDiscovery",
    "ConfigSourceError",
    "DiscoveredSkillFile",
    "MalformedSkillError",
    "PrecedenceKey",
    "ScanResult",
    "SearchPlan",
    "SearchRootError",
    "Skill",
    "SkillClass",
    "SkillCollisionError",
    "SkillFormat",
    "SkillIndex",
    "SkillSource",
    "SourceScope",
    "SourceTier",
    "UnresolvedSupportError",
    "build_search_plan",
    "collect_skills",
    "default_precedence_for_scope",
    "default_system_config_dir",
    "discover_all_skills",
    "discover_config_skill_sources",
    "discover_skills_from_root",
    "extract_frontmatter",
    "extract_skill_entries",
    "get_standard_search_roots",
    "iter_ancestors_farthest_first",
    "parse_discovered_skill",
    "parse_jsonc",
    "parse_skill_md",
    "parse_skill_text",
    "scan_skill_root",
    "scope_for_source_label",
    "serialize_skill",
    "strip_jsonc",
]
