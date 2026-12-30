"""Unit tests for lib.skill_validator ROUTE-001, SCRIPT-001, and rule engine."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from lib.skill_validator import (
    EXTERNAL_RULES,
    IMPLEMENTED_RULES,
    REVIEW_ONLY_RULES,
    LoadedDocument,
    RuleId,
    Severity,
    SkillWorkspace,
    analyze_routes,
    check_disclosure_routes,
    check_no_stray_scripts,
    discover_workspace,
    validate_skill_workspace,
    validate_workspace,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.unit


def _write_skill(
    root: Path,
    *,
    body: str = "\n1. Execute the documented check.\n",
    files: dict[str, str] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    meta: dict[str, object] = {
        "name": root.name,
        "description": "Use when testing skill validation rules.",
        "class": "operation",
        "selection": {"role": "owner", "tags": {"actions": ["validate"]}},
    }
    (root / "SKILL.md").write_text(
        "---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n" + body,
        encoding="utf-8",
    )
    for rel, content in (files or {}).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


class TestRoutesScriptsAndEngine:
    def test_routes_analysis_and_check_disclosure_routes(self, tmp_path: Path) -> None:
        root = _write_skill(
            tmp_path / "skills" / "route-demo",
            body=(
                "\n1. Follow [index](reference/index.md), [self](SKILL.md), "
                "[web](https://example.com), [missing](reference/gone.md), "
                "[txt](reference/data.txt), [excl](templates/t.md), "
                "[badidx](reference/bad_index.md).\n"
                "Soft: `reference/soft_only.md`, ` `, `not-a-file`, "
                "`passive-doc -> reference/x.md`.\n"
            ),
            files={
                "reference/index.md": (
                    "# Index\nBack to [entry](../SKILL.md) and [detail](detail.md).\n"
                ),
                "reference/detail.md": "# Detail\n",
                "reference/soft_only.md": "# Soft only\n",
                "reference/candidate.md": "# Candidate\n",
                "reference/data.txt": "plain\n",
                "templates/t.md": "# Template\n",
            },
        )
        (root / "reference" / "bad_index.md").write_bytes(b"\xff\xfe")
        loop_src = root / "reference" / "loop_src.md"
        loop_src.symlink_to(loop_src)

        ws = discover_workspace(root)
        # Exercise symlink-loop source resolution failure via public analyze_routes.
        loop_ws = SkillWorkspace(
            root=ws.root,
            entrypoint=loop_src,
            documents=(loop_src, (root / "reference" / "detail.md").resolve()),
            loaded_documents={
                loop_src: LoadedDocument(path=loop_src, text="[d](detail.md)")
            },
        )
        assert analyze_routes(loop_ws).direct == ()

        evidence = analyze_routes(ws)
        assert (root / "reference" / "index.md").resolve() in evidence.direct
        assert (root / "reference" / "detail.md").resolve() in evidence.indexed
        assert (root / "reference" / "soft_only.md").resolve() in evidence.soft_direct
        assert (root / "reference" / "soft_only.md").resolve() in evidence.candidates
        assert (root / "reference" / "candidate.md").resolve() in evidence.candidates
        assert evidence.soft_references == ("reference/x.md",)

        unreadable_root = tmp_path / "skills" / "route-unreadable"
        unreadable_root.mkdir(parents=True)
        (unreadable_root / "SKILL.md").write_bytes(b"\xff\xfe")
        unreadable_ev = analyze_routes(discover_workspace(unreadable_root))
        assert unreadable_ev.direct == ()
        assert unreadable_ev.indexed == ()

        diags = check_disclosure_routes(
            ws,
            required_details=(
                "reference/index.md#top",
                (root / "reference" / "detail.md").resolve(),
                "reference/soft_only.md",
                "reference/missing.md",
                "templates/t.md",
                "reference/loop_src.md",
            ),
        )
        errors = [d for d in diags if d.severity is Severity.ERROR]
        warnings = [d for d in diags if d.severity is Severity.WARNING]
        assert any(
            d.path == "reference/soft_only.md" and "no route witness" in d.message
            for d in errors
        )
        assert sum("not a permitted document" in d.message for d in errors) == 3
        assert all(d.path != "reference/soft_only.md" for d in warnings)
        assert any(d.path == "reference/candidate.md" for d in warnings)

    def test_script_001_pruning_templates_and_engine_orchestration(
        self,
        tmp_path: Path,
    ) -> None:
        assert check_no_stray_scripts(discover_workspace(tmp_path / "missing")) == []

        root = _write_skill(
            tmp_path / "skills" / "script-demo",
            files={
                "helper.py": "print('bad')\n",
                "sub/run.sh": "echo bad\n",
                "templates/starter.sh.tmpl": "echo allowed\n",
                ".git/hook.py": "print('pruned')\n",
                "node_modules/pkg/index.js": "console.log('pruned')\n",
                "__pycache__/cached.py": "print('pruned')\n",
            },
        )
        (root / "dir_named.py").mkdir()
        (root / "broken.py").symlink_to(root / "does_not_exist.py")

        ws = discover_workspace(root)
        script_diags = check_no_stray_scripts(ws)
        assert [d.path for d in script_diags] == ["helper.py", "sub/run.sh"]
        assert all(d.rule is RuleId.SCRIPT_001 for d in script_diags)

        assert len(IMPLEMENTED_RULES) == 8
        assert "PLACE-001" in EXTERNAL_RULES
        assert "H1-001" in REVIEW_ONLY_RULES

        all_diags = validate_skill_workspace(root)
        assert all_diags == validate_workspace(ws)
        assert [d.rule for d in all_diags] == [RuleId.SCRIPT_001, RuleId.SCRIPT_001]
