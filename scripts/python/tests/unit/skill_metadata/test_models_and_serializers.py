"""Unit tests for lib.skill_metadata domain models, name grammar, and serializers."""

from __future__ import annotations

from types import MappingProxyType
from typing import cast

import pytest

from lib.errors import OpenCodeScriptError
from lib.skill_metadata import (
    OPTIONAL_FIELDS,
    TAG_GROUPS,
    SelectionProfile,
    SelectionTags,
    SkillClass,
    SkillMetadata,
    SkillMetadataError,
    SkillName,
    SkillRole,
    SkillValidationResult,
    is_canonical_skill_name,
    normalize_skill_metadata,
    serialize_selection_profile,
    serialize_skill_metadata,
    serialize_validation_result,
)

pytestmark = pytest.mark.unit


def _full_frontmatter() -> dict[str, object]:
    return {
        "name": "full-skill",
        "description": "Use when exercising every optional metadata field.",
        "class": "planning",
        "selection": {
            "role": "support",
            "tags": {
                "actions": ["plan"],
                "inputs": ["spec"],
                "outputs": ["tasks"],
                "topics": ["architecture"],
                "environments": ["python"],
                "constraints": ["read-only"],
            },
            "aliases": ["full-alias"],
            "use_when": ["planning a task"],
            "not_for": ["runtime execution"],
            "supports": ["other-skill"],
        },
        "version": "1.2.3",
        "license": "MIT",
        "compatibility": "Python 3.12+",
        "permission": "read-only",
        "metadata": {"owner": "platform", "tier": 1},
    }


@pytest.mark.parametrize(
    ("skill_class", "expected_active"),
    [
        (SkillClass.OPERATION, True),
        (SkillClass.DELEGATED, True),
        (SkillClass.INLINE, True),
        (SkillClass.PLANNING, False),
        (SkillClass.DOCUMENTATION, False),
    ],
)
def test_skill_class_active_and_passive_flags(
    skill_class: SkillClass,
    expected_active: bool,
) -> None:
    assert skill_class.is_active is expected_active
    assert skill_class.is_passive is (not expected_active)


def test_skill_class_is_active_rejects_unknown_member() -> None:
    with pytest.raises(AssertionError):
        _ = SkillClass.is_active.__get__(cast("SkillClass", "unknown"), SkillClass)


def test_models_immutability_defaults_and_helpers() -> None:
    assert len(TAG_GROUPS) == 6
    assert "version" in OPTIONAL_FIELDS
    assert SkillName("my-skill") == "my-skill"

    empty_tags = SelectionTags()
    assert empty_tags.non_empty_groups == ()

    populated_tags = SelectionTags(actions=("run",), topics=("python",))
    assert populated_tags.non_empty_groups == (
        ("actions", ("run",)),
        ("topics", ("python",)),
    )

    profile = SelectionProfile(role=SkillRole.OWNER, tags=populated_tags)
    default_meta = SkillMetadata(
        name="default-meta",
        description="Default metadata test.",
        selection=profile,
        skill_class=SkillClass.OPERATION,
    )
    assert isinstance(default_meta.metadata, MappingProxyType)
    assert dict(default_meta.metadata) == {}

    source_dict: dict[str, object] = {"k": "v"}
    frozen_meta = SkillMetadata(
        name="frozen-meta",
        description="Frozen metadata proxy test.",
        selection=profile,
        skill_class=SkillClass.DOCUMENTATION,
        metadata=source_dict,
    )
    source_dict["k"] = "mutated"
    assert frozen_meta.metadata["k"] == "v"
    assert isinstance(frozen_meta.metadata, MappingProxyType)

    ok_result = SkillValidationResult()
    bad_result = SkillValidationResult(errors=("boom",))
    assert ok_result.valid is True
    assert bad_result.valid is False
    assert issubclass(SkillMetadataError, OpenCodeScriptError)


def test_normalize_and_serialize_roundtrip_minimal_and_full() -> None:
    proxied = MappingProxyType(
        {
            "name": "sample-skill",
            "description": "Use when testing proxy coercion.",
            "class": "inline",
            "selection": MappingProxyType(
                {
                    "role": "reference",
                    "tags": MappingProxyType({"topics": ("testing",)}),
                }
            ),
        }
    )
    minimal_meta = normalize_skill_metadata(proxied)
    assert minimal_meta.skill_class is SkillClass.INLINE
    assert serialize_skill_metadata(minimal_meta) == {
        "name": "sample-skill",
        "description": "Use when testing proxy coercion.",
        "selection": {
            "role": "reference",
            "tags": {"topics": ["testing"]},
        },
        "class": "inline",
    }

    full_payload = _full_frontmatter()
    full_meta = normalize_skill_metadata(full_payload)
    assert serialize_selection_profile(full_meta.selection) == full_payload["selection"]
    assert serialize_skill_metadata(full_meta) == full_payload

    assert serialize_validation_result(SkillValidationResult()) == {
        "valid": True,
        "errors": [],
    }
    assert serialize_validation_result(SkillValidationResult(errors=("e1",))) == {
        "valid": False,
        "errors": ["e1"],
    }


@pytest.mark.parametrize(
    ("candidate", "expected"),
    [
        ("a", True),
        ("skill-1-name", True),
        ("a" * 128, True),
        ("", False),
        ("a" * 129, False),
        ("Uppercase", False),
        ("1starts-digit", False),
        ("under_score", False),
        ("double--dash", False),
        ("-leading", False),
        ("trailing-", False),
    ],
)
def test_is_canonical_skill_name(candidate: str, expected: bool) -> None:
    assert is_canonical_skill_name(candidate) is expected
