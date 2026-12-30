"""Unit tests for lib.skill_metadata models, schema, parser, DTOs, and validation."""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING, cast

import pytest

from lib.errors import OpenCodeScriptError
from lib.json_schema import SchemaError
from lib.skill_metadata import (
    OPTIONAL_FIELDS,
    SCHEMA_FILENAME,
    TAG_GROUPS,
    SelectionProfile,
    SelectionTags,
    SkillClass,
    SkillMetadata,
    SkillMetadataError,
    SkillName,
    SkillRole,
    SkillValidationResult,
    collect_metadata_errors,
    is_canonical_skill_name,
    load_skill_metadata_schema,
    normalize_skill_metadata,
    serialize_selection_profile,
    serialize_skill_metadata,
    serialize_validation_result,
    validate_frontmatter,
    validate_selection_schema,
    validate_skill_file,
)
from lib.skill_metadata import schema as skill_schema_module

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

pytestmark = pytest.mark.unit


def _minimal_frontmatter() -> dict[str, object]:
    return {
        "name": "sample-skill",
        "description": "Use when running unit tests for sample-skill.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {
                "actions": ["test"],
            },
        },
    }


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


def test_load_skill_metadata_schema_packaged_explicit_and_error_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    packaged = load_skill_metadata_schema()
    assert packaged["type"] == "object"
    assert SCHEMA_FILENAME == "skill-selection.schema.json"

    custom_path = tmp_path / "custom.schema.json"
    custom_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
    assert load_skill_metadata_schema(path=custom_path) == {"type": "object"}

    class _FakeTraversable:
        def __init__(self, *, text: str | None = None, error: Exception | None = None):
            self._text = text
            self._error = error

        def joinpath(self, _name: str) -> _FakeTraversable:
            return self

        def read_text(self, *, encoding: str = "utf-8") -> str:
            _ = encoding
            if self._error is not None:
                raise self._error
            assert self._text is not None
            return self._text

    def _make_files_stub(
        traversable: _FakeTraversable,
    ) -> Callable[[str], _FakeTraversable]:
        def _files(_pkg: str) -> _FakeTraversable:
            return traversable

        return _files

    monkeypatch.setattr(
        skill_schema_module.resources,
        "files",
        _make_files_stub(_FakeTraversable(error=OSError("disk error"))),
    )
    with pytest.raises(SchemaError, match="Failed to read packaged"):
        load_skill_metadata_schema()

    monkeypatch.setattr(
        skill_schema_module.resources,
        "files",
        _make_files_stub(_FakeTraversable(text="{broken")),
    )
    with pytest.raises(SchemaError, match="Invalid JSON in packaged"):
        load_skill_metadata_schema()

    monkeypatch.setattr(
        skill_schema_module.resources,
        "files",
        _make_files_stub(_FakeTraversable(text="[]")),
    )
    with pytest.raises(SchemaError, match="must be a JSON object"):
        load_skill_metadata_schema()


def test_validate_selection_schema_default_and_explicit() -> None:
    valid = _minimal_frontmatter()
    assert validate_selection_schema(valid) == ()

    invalid: dict[str, object] = {"name": "BAD_NAME"}
    issues = validate_selection_schema(invalid)
    assert len(issues) > 0

    custom_schema: dict[str, object] = {
        "type": "object",
        "required": ["custom"],
    }
    assert validate_selection_schema({"custom": 1}, schema=custom_schema) == ()
    assert len(validate_selection_schema({}, schema=custom_schema)) == 1


def test_bug1_regression_version_64_and_license_128_caps() -> None:
    ok_payload = _minimal_frontmatter()
    ok_payload["version"] = "v" * 64
    ok_payload["license"] = "L" * 128
    assert collect_metadata_errors(ok_payload) == ()
    assert validate_selection_schema(ok_payload) == ()
    meta = normalize_skill_metadata(ok_payload)
    assert meta.version == "v" * 64
    assert meta.license == "L" * 128

    long_version = _minimal_frontmatter()
    long_version["version"] = "v" * 65
    assert collect_metadata_errors(long_version) != ()
    assert validate_selection_schema(long_version) != ()

    long_license = _minimal_frontmatter()
    long_license["license"] = "L" * 129
    assert collect_metadata_errors(long_license) != ()
    assert validate_selection_schema(long_license) != ()


def test_parser_rejects_invalid_mappings_duplicates_and_self_support() -> None:
    assert collect_metadata_errors(["not-a-mapping"]) == (
        "Frontmatter must be a mapping",
    )
    assert collect_metadata_errors({1: "bad"}) == ("Frontmatter keys must be strings",)

    with pytest.raises(SkillMetadataError, match="must be a mapping"):
        normalize_skill_metadata("scalar")
    with pytest.raises(SkillMetadataError, match="keys must be strings"):
        normalize_skill_metadata({1: "bad"})

    # Empty tags object.
    empty_tags_payload = _minimal_frontmatter()
    empty_tags_payload["selection"] = {"role": "owner", "tags": {}}
    errs_empty = collect_metadata_errors(empty_tags_payload)
    assert any("at least one tag group" in err for err in errs_empty)

    # Duplicate tag items.
    dup_tags_payload = _minimal_frontmatter()
    dup_tags_payload["selection"] = {
        "role": "owner",
        "tags": {"actions": ["run", "run"]},
    }
    errs_dup = collect_metadata_errors(dup_tags_payload)
    assert any("duplicate items" in err for err in errs_dup)

    # Duplicate aliases / supports.
    dup_aliases_payload = _minimal_frontmatter()
    dup_aliases_payload["selection"] = {
        "role": "owner",
        "tags": {"actions": ["run"]},
        "aliases": ["a", "a"],
    }
    alias_errors = collect_metadata_errors(dup_aliases_payload)
    assert any("duplicate items" in err for err in alias_errors)

    # Self-support rejection (empty loc + stripped 'Value error, ' prefix).
    self_support = _minimal_frontmatter()
    self_support["selection"] = {
        "role": "support",
        "tags": {"actions": ["assist"]},
        "supports": ["sample-skill"],
    }
    errs_self = collect_metadata_errors(self_support)
    assert errs_self == ("selection.supports must not reference self ('sample-skill')",)
    with pytest.raises(SkillMetadataError, match="must not reference self"):
        normalize_skill_metadata(self_support)


def test_normalize_and_serialize_roundtrip_minimal_and_full() -> None:
    # Passing MappingProxyType and tuple values exercises _coerce_enum_strings.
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


def test_validate_frontmatter_and_validate_skill_file_paths(tmp_path: Path) -> None:
    assert validate_frontmatter(_minimal_frontmatter()) == ()
    assert validate_frontmatter({"name": "only-name"}) != ()

    valid_file = tmp_path / "valid" / "SKILL.md"
    valid_file.parent.mkdir()
    valid_file.write_text(
        "---\n"
        "name: valid-skill\n"
        "description: Valid skill for testing.\n"
        "class: operation\n"
        "selection:\n"
        "  role: owner\n"
        "  tags:\n"
        "    actions: [run]\n"
        "---\n\n# Body\n",
        encoding="utf-8",
    )
    assert validate_skill_file(valid_file).valid is True
    assert validate_skill_file(valid_file, root=tmp_path).valid is True

    # Root escape captured as invalid result.
    other_root = tmp_path / "sandbox"
    other_root.mkdir()
    escaped_res = validate_skill_file(valid_file, root=other_root)
    assert escaped_res.valid is False
    assert any("escapes root" in err for err in escaped_res.errors)

    # Missing file and invalid UTF-8 captured as invalid result.
    missing_res = validate_skill_file(tmp_path / "missing" / "SKILL.md")
    assert missing_res.valid is False
    assert len(missing_res.errors) == 1

    bad_utf8 = tmp_path / "bad-utf8.md"
    bad_utf8.write_bytes(b"\xff\xfe")
    assert validate_skill_file(bad_utf8).valid is False

    # Malformed YAML frontmatter.
    bad_yaml = tmp_path / "bad-yaml.md"
    bad_yaml.write_text("---\nname: [broken\n---\n", encoding="utf-8")
    yaml_res = validate_skill_file(bad_yaml)
    assert yaml_res.valid is False
    assert any("Frontmatter YAML error" in err for err in yaml_res.errors)

    # No frontmatter delimiters.
    no_fm = tmp_path / "no-fm.md"
    no_fm.write_text("# Just markdown\n", encoding="utf-8")
    no_fm_res = validate_skill_file(no_fm)
    assert no_fm_res.valid is False
    assert any("must start with '---'" in err for err in no_fm_res.errors)

    # Valid YAML but invalid skill metadata.
    invalid_meta = tmp_path / "invalid-meta.md"
    invalid_meta.write_text("---\nname: BAD_NAME\n---\n# Body\n", encoding="utf-8")
    invalid_res = validate_skill_file(invalid_meta)
    assert invalid_res.valid is False
    assert len(invalid_res.errors) >= 1
