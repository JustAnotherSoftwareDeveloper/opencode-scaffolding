"""Contract tests verifying parity between skill-selection.schema.json and DTO."""

from __future__ import annotations

from typing import cast

import pytest

from lib.json_schema import SchemaError
from lib.skill_metadata import (
    SkillClass,
    SkillRole,
    collect_dto_errors,
    load_skill_metadata_schema,
    validate_frontmatter,
    validate_selection_schema,
)

pytestmark = pytest.mark.contract


def _base_payload() -> dict[str, object]:
    return {
        "name": "sample-skill",
        "description": "Use when verifying schema and DTO parity.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["verify"]},
        },
    }


def _with_selection(overrides: dict[str, object]) -> dict[str, object]:
    payload = _base_payload()
    selection = {
        "role": "owner",
        "tags": {"actions": ["verify"]},
        **overrides,
    }
    payload["selection"] = selection
    return payload


@pytest.mark.parametrize(
    "skill_class",
    [member.value for member in SkillClass],
)
@pytest.mark.parametrize(
    "skill_role",
    [member.value for member in SkillRole],
)
def test_accept_parity_across_all_classes_and_roles(
    skill_class: str,
    skill_role: str,
) -> None:
    schema = load_skill_metadata_schema()
    payload = _with_selection({"role": skill_role})
    payload["class"] = skill_class

    assert validate_selection_schema(payload, schema=schema) == ()
    assert collect_dto_errors(payload) == ()
    assert validate_frontmatter(payload) == ()


def test_accept_parity_full_boundary_payload() -> None:
    schema = load_skill_metadata_schema()
    payload: dict[str, object] = {
        "name": "a" * 128,
        "description": "d" * 1024,
        "class": "planning",
        "selection": {
            "role": "reference",
            "tags": {
                "actions": [f"action-{i}" for i in range(32)],
                "inputs": ["i" * 128],
                "outputs": ["out"],
                "topics": ["topic"],
                "environments": ["linux"],
                "constraints": ["read-only"],
            },
            "aliases": ["alias-one"],
            "use_when": ["planning work"],
            "not_for": ["runtime execution"],
            "supports": ["other-skill"],
        },
        "version": "v" * 64,
        "license": "l" * 128,
        "compatibility": "c" * 256,
        "permission": "p" * 256,
        "metadata": {
            "flag": True,
            "count": 1,
            "ratio": 0.5,
            "note": None,
            "nested": {"items": [1, "two", False]},
        },
    }

    assert validate_selection_schema(payload, schema=schema) == ()
    assert collect_dto_errors(payload) == ()
    assert validate_frontmatter(payload) == ()


def _adversarial_reject_cases() -> list[object]:
    def _without(key: str) -> dict[str, object]:
        payload = _base_payload()
        del payload[key]
        return payload

    def _with(**kwargs: object) -> dict[str, object]:
        payload = _base_payload()
        payload.update(kwargs)
        return payload

    return [
        pytest.param(_without("name"), id="missing-name"),
        pytest.param(_without("description"), id="missing-description"),
        pytest.param(_without("class"), id="missing-class"),
        pytest.param(_without("selection"), id="missing-selection"),
        pytest.param(
            {
                "name": "sample-skill",
                "description": "Use when verifying schema and DTO parity.",
                "skill_class": "operation",
                "selection": {
                    "role": "owner",
                    "tags": {"actions": ["verify"]},
                },
            },
            id="python-alias-instead-of-class",
        ),
        pytest.param(_with(extra_field="nope"), id="unknown-top-level-key"),
        pytest.param(
            _with_selection({"extra_sel": True}),
            id="unknown-selection-key",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": ["ok"], "unknown_group": ["x"]}}),
            id="unknown-tag-group",
        ),
        pytest.param(_with(version=None), id="null-version"),
        pytest.param(_with(license=None), id="null-license"),
        pytest.param(_with(compatibility=None), id="null-compatibility"),
        pytest.param(_with(permission=None), id="null-permission"),
        pytest.param(_with(metadata=None), id="null-metadata"),
        pytest.param(_with_selection({"aliases": None}), id="null-aliases"),
        pytest.param(_with_selection({"use_when": None}), id="null-use-when"),
        pytest.param(_with_selection({"not_for": None}), id="null-not-for"),
        pytest.param(_with_selection({"supports": None}), id="null-supports"),
        pytest.param(
            _with_selection({"tags": {"actions": ["ok"], "inputs": None}}),
            id="null-tag-group",
        ),
        pytest.param(_with(**{"class": True}), id="bool-as-class"),
        pytest.param(_with_selection({"role": True}), id="bool-as-role"),
        pytest.param(_with(description=123), id="int-as-description"),
        pytest.param(_with(description=True), id="bool-as-description"),
        pytest.param(_with(version=1), id="int-as-version"),
        pytest.param(_with(version=False), id="bool-as-version"),
        pytest.param(
            _with_selection({"tags": {"actions": [True]}}),
            id="bool-in-tags",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": [42]}}),
            id="int-in-tags",
        ),
        pytest.param(
            _with_selection({"supports": [123]}),
            id="int-in-supports",
        ),
        pytest.param(_with(**{"class": "workflow"}), id="invalid-class-enum"),
        pytest.param(_with_selection({"role": "lead"}), id="invalid-role-enum"),
        pytest.param(_with(name="BadName"), id="uppercase-name"),
        pytest.param(_with(name="1digit"), id="digit-leading-name"),
        pytest.param(_with(name="a_b"), id="underscore-name"),
        pytest.param(_with(name="a--b"), id="double-dash-name"),
        pytest.param(_with(name="a" * 129), id="name-too-long"),
        pytest.param(_with(description="d" * 1025), id="description-too-long"),
        pytest.param(_with(description=" leading"), id="description-leading-space"),
        pytest.param(_with(description="trailing "), id="description-trailing-space"),
        pytest.param(_with(description="line1\r\nline2"), id="description-crlf"),
        pytest.param(_with(version="v" * 65), id="version-too-long"),
        pytest.param(_with(license="l" * 129), id="license-too-long"),
        pytest.param(_with(compatibility="c" * 257), id="compatibility-too-long"),
        pytest.param(_with(permission="p" * 257), id="permission-too-long"),
        pytest.param(
            _with_selection({"tags": {}}),
            id="empty-tags-object",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": []}}),
            id="empty-tag-list",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": ["a" * 129]}}),
            id="tag-item-too-long",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": [f"t-{i}" for i in range(33)]}}),
            id="tag-list-too-long",
        ),
        pytest.param(
            _with_selection({"tags": {"actions": ["dup", "dup"]}}),
            id="duplicate-tags",
        ),
        pytest.param(
            _with_selection({"aliases": ["dup", "dup"]}),
            id="duplicate-aliases",
        ),
        pytest.param(
            _with_selection({"use_when": ["dup", "dup"]}),
            id="duplicate-use-when",
        ),
        pytest.param(
            _with_selection({"not_for": ["dup", "dup"]}),
            id="duplicate-not-for",
        ),
        pytest.param(
            _with_selection({"supports": ["other-skill", "other-skill"]}),
            id="duplicate-supports",
        ),
        pytest.param(_with(metadata=["not-a-dict"]), id="list-as-metadata"),
    ]


@pytest.mark.parametrize("payload", _adversarial_reject_cases())
def test_reject_parity_across_adversarial_inputs(payload: dict[str, object]) -> None:
    schema = load_skill_metadata_schema()
    assert validate_selection_schema(payload, schema=schema) != ()
    assert collect_dto_errors(payload) != ()
    assert validate_frontmatter(payload) != ()


def test_top_level_non_string_key_rejected_across_all_validators() -> None:
    schema = load_skill_metadata_schema()
    bad_payload: dict[object, object] = {1: "bad"}

    with pytest.raises(SchemaError, match="must be strings"):
        validate_selection_schema(cast("dict[str, object]", bad_payload), schema=schema)
    assert collect_dto_errors(bad_payload) == ("Frontmatter keys must be strings",)
    assert validate_frontmatter(bad_payload) == ("Frontmatter keys must be strings",)


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            _with_selection({"supports": ["sample-skill"]}),
            id="supports-self-reference",
        ),
        pytest.param(
            {**_base_payload(), "name": "sample-skill\n"},
            id="trailing-newline-name",
        ),
        pytest.param(
            {**_base_payload(), "description": "Use when testing.\n"},
            id="trailing-newline-description",
        ),
    ],
)
def test_documented_dto_stricter_rules_are_enforced_by_unified_pipeline(
    payload: dict[str, object],
) -> None:
    # JSON Schema Draft-2020-12 cannot forbid self-reference and Python `re` `$`
    # matches before a trailing `\n`; the unified pipeline must still reject these.
    schema = load_skill_metadata_schema()
    assert validate_selection_schema(payload, schema=schema) == ()
    assert collect_dto_errors(payload) != ()
    assert validate_frontmatter(payload) != ()


def test_nested_non_string_metadata_key_fails_closed_in_unified_pipeline() -> None:
    schema = load_skill_metadata_schema()
    payload = _base_payload()
    payload["metadata"] = {"nested": {1: "bad"}}

    with pytest.raises(SchemaError, match="must be strings"):
        validate_selection_schema(payload, schema=schema)
    assert validate_frontmatter(payload) == (
        "Instance mapping keys must be strings, got int",
    )
