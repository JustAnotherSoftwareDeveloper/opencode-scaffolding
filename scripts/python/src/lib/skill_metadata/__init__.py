"""Canonical skill metadata contract, Draft-2020-12 schema loader, and file validator.

Exports SkillMetadataError for contract violations; SkillRole, SkillClass, SkillName,
SelectionTags, SelectionProfile, SkillMetadata, and SkillValidationResult as immutable
domain models; load_skill_metadata_schema and validate_selection_schema for packaged
schema checks; normalize_skill_metadata, collect_metadata_errors, collect_dto_errors,
validate_frontmatter, and validate_skill_file for parsing and validation; and wire
serializers for CLI and catalog boundaries.
"""

from __future__ import annotations

from lib.json_schema import SchemaIssue as SchemaIssue

from .dto import is_canonical_skill_name as is_canonical_skill_name
from .errors import SkillMetadataError as SkillMetadataError
from .models import OPTIONAL_FIELDS as OPTIONAL_FIELDS
from .models import TAG_GROUPS as TAG_GROUPS
from .models import SelectionProfile as SelectionProfile
from .models import SelectionTags as SelectionTags
from .models import SkillClass as SkillClass
from .models import SkillMetadata as SkillMetadata
from .models import SkillName as SkillName
from .models import SkillRole as SkillRole
from .models import SkillValidationResult as SkillValidationResult
from .parser import collect_dto_errors as collect_dto_errors
from .parser import collect_metadata_errors as collect_metadata_errors
from .parser import normalize_skill_metadata as normalize_skill_metadata
from .schema import SCHEMA_FILENAME as SCHEMA_FILENAME
from .schema import load_skill_metadata_schema as load_skill_metadata_schema
from .schema import validate_selection_schema as validate_selection_schema
from .serializers import serialize_selection_profile as serialize_selection_profile
from .serializers import serialize_skill_metadata as serialize_skill_metadata
from .serializers import serialize_validation_result as serialize_validation_result
from .validate import validate_frontmatter as validate_frontmatter
from .validate import validate_skill_file as validate_skill_file

__all__ = [
    "OPTIONAL_FIELDS",
    "SCHEMA_FILENAME",
    "TAG_GROUPS",
    "SchemaIssue",
    "SelectionProfile",
    "SelectionTags",
    "SkillClass",
    "SkillMetadata",
    "SkillMetadataError",
    "SkillName",
    "SkillRole",
    "SkillValidationResult",
    "collect_dto_errors",
    "collect_metadata_errors",
    "is_canonical_skill_name",
    "load_skill_metadata_schema",
    "normalize_skill_metadata",
    "serialize_selection_profile",
    "serialize_skill_metadata",
    "serialize_validation_result",
    "validate_frontmatter",
    "validate_selection_schema",
    "validate_skill_file",
]
