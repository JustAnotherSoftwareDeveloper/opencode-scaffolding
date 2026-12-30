"""Unit tests for lib.skill_validator entrypoint parsing and FM/BODY/STEP/ROLE rules."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from lib.skill_validator import (
    RuleId,
    check_body_nonempty,
    check_frontmatter,
    check_passive_role,
    check_step_shape,
    discover_workspace,
    parse_entrypoint,
    parse_entrypoint_text,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _metadata(
    name: str = "demo",
    *,
    class_name: str = "operation",
    role: str = "owner",
    supports: list[str] | None = None,
) -> dict[str, object]:
    selection: dict[str, object] = {
        "role": role,
        "tags": {"actions": ["validate"]},
    }
    if supports is not None:
        selection["supports"] = supports
    return {
        "name": name,
        "description": "Use when testing skill validation rules.",
        "class": class_name,
        "selection": selection,
    }


def _write_skill(
    root: Path,
    *,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    raw_entrypoint: str | None = None,
    metadata: dict[str, object] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    if raw_entrypoint is not None:
        (root / "SKILL.md").write_text(raw_entrypoint, encoding="utf-8")
    else:
        meta = (
            metadata
            if metadata is not None
            else _metadata(root.name, class_name=class_name, role=role)
        )
        default_body = (
            "\n1. Execute the documented check.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference documentation.\n"
        )
        (root / "SKILL.md").write_text(
            "---\n"
            + yaml.safe_dump(meta, sort_keys=False)
            + "---\n"
            + (default_body if body is None else body),
            encoding="utf-8",
        )
    return root


class TestFrontmatterStepAndRoleRules:
    def test_crlf_and_non_closing_dash_line(self, tmp_path: Path) -> None:
        raw_crlf = (
            "---\r\n"
            "name: crlf-skill\r\n"
            'description: "Use when parsing CRLF frontmatter."\r\n'
            "class: operation\r\n"
            "selection:\r\n"
            "  role: owner\r\n"
            "  tags:\r\n"
            "    actions:\r\n"
            "      - validate\r\n"
            "metadata:\r\n"
            '  note: "first\r\n---not-a-fence\r\nsecond"\r\n'
            "---\r\n"
            "\r\n"
            "1. Execute step.\r\n"
        )
        parsed = parse_entrypoint_text(raw_crlf)
        assert parsed.error is None
        assert parsed.profile is not None
        assert parsed.profile.name == "crlf-skill"
        assert parsed.data is not None
        assert parsed.data["metadata"] == {"note": "first ---not-a-fence second"}

        ws = discover_workspace(
            _write_skill(tmp_path / "skills" / "crlf-skill", raw_entrypoint=raw_crlf)
        )
        assert check_frontmatter(ws) == []
        assert check_body_nonempty(ws) == []
        assert check_step_shape(ws) == []
        assert check_passive_role(ws) == []

    def test_parse_entrypoint_and_non_utf8_fm001(self, tmp_path: Path) -> None:
        unclosed = parse_entrypoint_text("---\nname: demo\n")
        assert unclosed.error is not None
        assert unclosed.body is None

        no_fence = parse_entrypoint_text("# Just markdown\n")
        assert no_fence.error == "frontmatter must start with '---'"
        assert no_fence.data is None
        assert no_fence.body == "# Just markdown\n"

        root = _write_skill(tmp_path / "skills" / "demo")
        assert parse_entrypoint(root / "SKILL.md") is not None
        assert parse_entrypoint(root / "SKILL.md", root=root) is not None
        assert parse_entrypoint(root / "MISSING.md", root=root) is None

        bad_root = tmp_path / "skills" / "bad-bytes"
        bad_root.mkdir(parents=True)
        (bad_root / "SKILL.md").write_bytes(b"\xff\xfe\xfd")
        bad_ws = discover_workspace(bad_root)
        fm_diags = check_frontmatter(bad_ws)
        assert len(fm_diags) == 1
        assert fm_diags[0].rule is RuleId.FM_001
        assert fm_diags[0].line is None
        assert "could not be read" in fm_diags[0].message
        assert check_body_nonempty(bad_ws) == []
        assert check_step_shape(bad_ws) == []
        assert check_passive_role(bad_ws) == []

        err_root = _write_skill(
            tmp_path / "skills" / "no-fm",
            raw_entrypoint="# Missing frontmatter\n",
        )
        err_diags = check_frontmatter(discover_workspace(err_root))
        assert len(err_diags) == 1
        assert err_diags[0].rule is RuleId.FM_001
        assert err_diags[0].message == "frontmatter must start with '---'"

    def test_unified_metadata_errors_and_name_mismatch(self, tmp_path: Path) -> None:
        bad_meta: dict[str, object] = {
            "name": "wrong-name",
            "class": "operation",
            "selection": {"role": "invalid-role", "tags": {"actions": ["run"]}},
        }
        r1 = _write_skill(tmp_path / "skills" / "actual-name", metadata=bad_meta)
        d1 = check_frontmatter(discover_workspace(r1))
        assert any("description" in d.message for d in d1)
        assert any("selection.role:" in d.message for d in d1)
        assert any("does not match directory 'actual-name'" in d.message for d in d1)

        # Passes Draft-2020-12 selection schema, fails unified DTO self-support check.
        self_support = _metadata("self-sup", supports=["self-sup"])
        r2 = _write_skill(tmp_path / "skills" / "self-sup", metadata=self_support)
        d2 = check_frontmatter(discover_workspace(r2))
        assert len(d2) == 1
        assert d2[0].rule is RuleId.FM_001
        assert "selection.supports" in d2[0].message

        # Also recorded on ParsedEntrypoint.profile_error.
        parsed_self = parse_entrypoint(r2 / "SKILL.md")
        assert parsed_self is not None
        assert parsed_self.profile is None
        assert parsed_self.profile_error is not None
        assert "selection.supports" in parsed_self.profile_error

    def test_body_step_shape_and_passive_role_rules(self, tmp_path: Path) -> None:
        empty_ws = discover_workspace(
            _write_skill(tmp_path / "skills" / "empty-body", body="\n   \n")
        )
        assert [d.rule for d in check_body_nonempty(empty_ws)] == [RuleId.BODY_001]

        masked_body = (
            "\n```markdown\n1. Code fence step\n```\n"
            "<!-- 2. Comment step -->\n"
            "Inline `3. Inline step` only.\n"
        )
        active_no_steps = _write_skill(
            tmp_path / "skills" / "active-no-steps",
            body=masked_body,
        )
        assert [
            d.rule for d in check_step_shape(discover_workspace(active_no_steps))
        ] == [RuleId.STEP_001]

        passive_with_step = _write_skill(
            tmp_path / "skills" / "passive-step",
            class_name="documentation",
            role="reference",
            body="\nIntro paragraph.\n\n1. Forbidden step.\n",
        )
        s_passive = check_step_shape(discover_workspace(passive_with_step))
        assert len(s_passive) == 1
        assert s_passive[0].rule is RuleId.STEP_001
        assert s_passive[0].line is not None
        assert s_passive[0].line > 1

        no_fm = _write_skill(
            tmp_path / "skills" / "step-no-fm",
            raw_entrypoint="1. Step without frontmatter\n",
        )
        assert check_step_shape(discover_workspace(no_fm)) == []

        non_str_cls = _write_skill(
            tmp_path / "skills" / "step-int-cls",
            metadata={"name": "step-int-cls", "class": 123},
        )
        assert check_step_shape(discover_workspace(non_str_cls)) == []

        unknown_cls = _write_skill(
            tmp_path / "skills" / "step-bad-cls",
            metadata={"name": "step-bad-cls", "class": "unknown-class"},
        )
        assert check_step_shape(discover_workspace(unknown_cls)) == []

        fallback_cls = _write_skill(
            tmp_path / "skills" / "step-fallback",
            metadata={"name": "step-fallback", "class": "operation"},
            body="\nNo numbered steps here.\n",
        )
        assert [d.rule for d in check_step_shape(discover_workspace(fallback_cls))] == [
            RuleId.STEP_001
        ]

        bad_role = _write_skill(
            tmp_path / "skills" / "bad-role",
            class_name="planning",
            role="owner",
            body="\nPlanning reference.\n",
        )
        assert [d.rule for d in check_passive_role(discover_workspace(bad_role))] == [
            RuleId.ROLE_001
        ]
