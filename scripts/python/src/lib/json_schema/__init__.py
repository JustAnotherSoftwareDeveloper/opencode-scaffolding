"""JSON Schema loading and cached Draft-07 / Draft-2020-12 validation engine.

Exports SchemaError for invalid or unreadable schemas; SchemaDraft and SchemaIssue as
immutable validation models; and load_schema, validate_schema, validate_draft7,
validate_draft202012, and format_issues as validation entry points.
"""

from __future__ import annotations

from .errors import SchemaError as SchemaError
from .models import SchemaDraft as SchemaDraft
from .models import SchemaIssue as SchemaIssue
from .validator import format_issues as format_issues
from .validator import load_schema as load_schema
from .validator import validate_draft7 as validate_draft7
from .validator import validate_draft202012 as validate_draft202012
from .validator import validate_schema as validate_schema

__all__ = [
    "SchemaDraft",
    "SchemaError",
    "SchemaIssue",
    "format_issues",
    "load_schema",
    "validate_draft7",
    "validate_draft202012",
    "validate_schema",
]
