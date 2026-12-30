"""Unit tests for the unified lib.skill_metadata validation and file pipeline."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from lib.skill_metadata import (
    SkillMetadataError,
    collect_dto_errors,
    collect_metadata_errors,
    normalize_skill_metadata,
    validate_frontmatter,
    validate_skill_file,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _minimal_frontmatter() -> dict[str, object]:
    return {
        "name": "sample-skill",
        "description": "Use when running unit tests for sample-skill.",
        "class": "operation",
        "selection": {
            "role": "owner",
            "tags": {"actions": ["test"]},
        },
    }


def test_unified_pipeline_rejects_invalid_mappings_and_schema_errors() -> None:
    assert collect_metadata_errors(["not-a-mapping"]) == (
        "Frontmatter must be a mapping",
    )
    assert collect_metadata_errors({1: "bad"}) == ("Frontmatter keys must be strings",)

    with pytest.raises(SkillMetadataError, match="must be a mapping"):
        normalize_skill_metadata("scalar")
    with pytest.raises(SkillMetadataError, match="keys must be strings"):
        normalize_skill_metadata({1: "bad"})

    nested_bad_key = _minimal_frontmatter()
    nested_bad_key["metadata"] = {"nested": {1: "bad"}}
    errs_nested = collect_metadata_errors(nested_bad_key)
    assert errs_nested == ("Instance mapping keys must be strings, got int",)

    empty_tags_payload = _minimal_frontmatter()
    empty_tags_payload["selection"] = {"role": "owner", "tags": {}}
    errs_empty = collect_metadata_errors(empty_tags_payload)
    assert errs_empty == ("selection.tags: {} should be non-empty",)

    dup_tags_payload = _minimal_frontmatter()
    dup_tags_payload["selection"] = {
        "role": "owner",
        "tags": {"actions": ["run", "run"]},
    }
    errs_dup = collect_metadata_errors(dup_tags_payload)
    assert errs_dup == (
        "selection.tags.actions: ['run', 'run'] has non-unique elements",
    )

    extra_root_payload = _minimal_frontmatter()
    extra_root_payload["unknown"] = "x"
    errs_extra = collect_metadata_errors(extra_root_payload)
    assert errs_extra == (
        "Additional properties are not allowed ('unknown' was unexpected)",
    )


def test_unified_pipeline_enforces_dto_semantic_rules() -> None:
    self_support = _minimal_frontmatter()
    self_support["selection"] = {
        "role": "support",
        "tags": {"actions": ["assist"]},
        "supports": ["sample-skill"],
    }
    assert collect_metadata_errors(self_support) == (
        "selection.supports must not reference self ('sample-skill')",
    )
    with pytest.raises(SkillMetadataError, match="must not reference self"):
        normalize_skill_metadata(self_support)

    trailing_nl = _minimal_frontmatter()
    trailing_nl["name"] = "sample-skill\n"
    assert len(collect_metadata_errors(trailing_nl)) == 1


def test_collect_dto_errors_mirrors_strict_rules_and_rejects_nulls() -> None:
    assert collect_dto_errors(_minimal_frontmatter()) == ()
    assert collect_dto_errors(["not-a-mapping"]) == ("Frontmatter must be a mapping",)
    assert collect_dto_errors({1: "bad"}) == ("Frontmatter keys must be strings",)

    empty_tags_payload = _minimal_frontmatter()
    empty_tags_payload["selection"] = {"role": "owner", "tags": {}}
    assert any(
        "at least one tag group" in err
        for err in collect_dto_errors(empty_tags_payload)
    )

    dup_tags_payload = _minimal_frontmatter()
    dup_tags_payload["selection"] = {
        "role": "owner",
        "tags": {"actions": ["run", "run"]},
    }
    assert any("duplicate items" in err for err in collect_dto_errors(dup_tags_payload))

    null_version = _minimal_frontmatter()
    null_version["version"] = None
    assert collect_dto_errors(null_version) == ("version must not be null",)

    null_aliases = _minimal_frontmatter()
    null_aliases["selection"] = {
        "role": "owner",
        "tags": {"actions": ["test"]},
        "aliases": None,
    }
    assert collect_dto_errors(null_aliases) == ("selection: aliases must not be null",)

    null_tag_group = _minimal_frontmatter()
    null_tag_group["selection"] = {
        "role": "owner",
        "tags": {"actions": ["test"], "inputs": None},
    }
    assert collect_dto_errors(null_tag_group) == (
        "selection.tags: inputs must not be null",
    )

    unknown_null = _minimal_frontmatter()
    unknown_null["unknown"] = None
    assert any(
        "Extra inputs are not permitted" in err
        for err in collect_dto_errors(unknown_null)
    )

    self_support = _minimal_frontmatter()
    self_support["selection"] = {
        "role": "support",
        "tags": {"actions": ["assist"]},
        "supports": ["sample-skill"],
    }
    assert collect_dto_errors(self_support) == (
        "selection.supports must not reference self ('sample-skill')",
    )

    nested_non_mapping = _minimal_frontmatter()
    nested_non_mapping["selection"] = "not-a-mapping"
    assert collect_dto_errors(nested_non_mapping) != ()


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

    other_root = tmp_path / "sandbox"
    other_root.mkdir()
    escaped_res = validate_skill_file(valid_file, root=other_root)
    assert escaped_res.valid is False
    assert any("escapes root" in err for err in escaped_res.errors)

    missing_res = validate_skill_file(tmp_path / "missing" / "SKILL.md")
    assert missing_res.valid is False
    assert len(missing_res.errors) == 1

    bad_utf8 = tmp_path / "bad-utf8.md"
    bad_utf8.write_bytes(b"\xff\xfe")
    assert validate_skill_file(bad_utf8).valid is False

    bad_yaml = tmp_path / "bad-yaml.md"
    bad_yaml.write_text("---\nname: [broken\n---\n", encoding="utf-8")
    yaml_res = validate_skill_file(bad_yaml)
    assert yaml_res.valid is False
    assert any("Frontmatter YAML error" in err for err in yaml_res.errors)

    dup_yaml = tmp_path / "dup-yaml.md"
    dup_yaml.write_text(
        "---\nname: a\nname: b\n---\n# Body\n",
        encoding="utf-8",
    )
    dup_yaml_res = validate_skill_file(dup_yaml)
    assert dup_yaml_res.valid is False
    assert any("Duplicate YAML key" in err for err in dup_yaml_res.errors)

    no_fm = tmp_path / "no-fm.md"
    no_fm.write_text("# Just markdown\n", encoding="utf-8")
    no_fm_res = validate_skill_file(no_fm)
    assert no_fm_res.valid is False
    assert any("must start with '---'" in err for err in no_fm_res.errors)

    invalid_meta = tmp_path / "invalid-meta.md"
    invalid_meta.write_text("---\nname: BAD_NAME\n---\n# Body\n", encoding="utf-8")
    invalid_res = validate_skill_file(invalid_meta)
    assert invalid_res.valid is False
    assert len(invalid_res.errors) >= 1
