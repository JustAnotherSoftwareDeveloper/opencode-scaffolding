"""Unit tests for OpenCode V2 search-root planning and symlink-safe scanning."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, cast

import pytest

from lib.skill_catalog import (
    MAX_NESTING_DEPTH,
    PrecedenceKey,
    SearchRootError,
    SkillFormat,
    SkillSource,
    SourceScope,
    SourceTier,
    build_search_plan,
    default_system_config_dir,
    get_standard_search_roots,
    iter_ancestors_farthest_first,
    scan_skill_root,
)
from lib.skill_catalog import roots as roots_module
from lib.skill_catalog import scanner as scanner_module

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.unit


class _PlanBuilderLike(Protocol):
    def add(
        self,
        root: Path,
        *,
        scope: SourceScope,
        label: str,
        precedence: PrecedenceKey,
        origin: str,
        require_dir: bool = True,
    ) -> None: ...

    def build(self) -> tuple[SkillSource, ...]: ...


def _make_source(
    root: Path,
    *,
    label: str = "project",
    scope: SourceScope = SourceScope.OPENCODE_PROJECT,
    precedence: PrecedenceKey | None = None,
) -> SkillSource:
    return SkillSource(
        root=root,
        scope=scope,
        source_label=label,
        precedence=precedence or PrecedenceKey(SourceTier.PROJECT_OPENCODE, 1, 0),
    )


def test_default_system_config_dir_platforms_and_ancestors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert default_system_config_dir("linux") == Path("/etc/opencode")
    assert default_system_config_dir("darwin") == Path(
        "/Library/Application Support/opencode"
    )

    monkeypatch.setenv("PROGRAMDATA", "/custom/programdata")
    assert default_system_config_dir("win32") == Path("/custom/programdata/opencode")
    monkeypatch.delenv("PROGRAMDATA", raising=False)
    assert default_system_config_dir("win32") == Path(r"C:\ProgramData") / "opencode"

    # Default platform=None delegates to sys.platform.
    assert default_system_config_dir().name == "opencode"

    nested = tmp_path / "a" / "b" / "c"
    nested.mkdir(parents=True)
    ancestors = iter_ancestors_farthest_first(nested)
    assert ancestors[0] == Path(nested.resolve().anchor)
    assert ancestors[-1] == nested.resolve()
    assert ancestors[-2] == (tmp_path / "a" / "b").resolve()


def test_build_search_plan_full_v2_precedence_and_extra_paths_ordering(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    system = tmp_path / "system"
    repo = home / "projects" / "acme"
    pkg = repo / "apps" / "web"
    cfg_extra = tmp_path / "config-declared"
    extra_1 = tmp_path / "extra-1"
    extra_2 = tmp_path / "extra-2"
    extra_missing = tmp_path / "extra-missing"

    existing_dirs = [
        home / ".claude" / "archive" / "skills",
        cfg / "archive" / "skills",
        pkg / ".opencode" / "archive" / "skills",
        home / ".claude" / "skills",
        repo / ".claude" / "skills",
        pkg / ".claude" / "skills",
        home / ".agents" / "skills",
        repo / ".agents" / "skills",
        pkg / ".agents" / "skills",
        system / "skill",
        system / "skills",
        cfg / "skill",
        cfg / "skills",
        repo / ".opencode" / "skill",
        repo / ".opencode" / "skills",
        pkg / ".opencode" / "skill",
        pkg / ".opencode" / "skills",
        cfg_extra,
        extra_1,
        extra_2,
    ]
    for directory in existing_dirs:
        directory.mkdir(parents=True, exist_ok=True)

    (pkg / "opencode.json").write_text(
        json.dumps({"skills": [str(cfg_extra), "https://example.com/remote"]}),
        encoding="utf-8",
    )

    plan = build_search_plan(
        project_root=pkg,
        config_dir=cfg,
        extra_paths=(extra_1, extra_2, extra_missing),
        include_archive=True,
        include_config_sources=True,
        home_dir=home,
        system_dir=system,
    )
    assert any("https://example.com/remote" in d for d in plan.diagnostics)
    assert [src.root.resolve() for src in plan.sources[:-1]] == [
        d.resolve() for d in existing_dirs
    ]
    assert plan.sources[-1].root == extra_missing

    # Verify sequential order=idx for --extra-paths.
    extra_sources = [src for src in plan.sources if src.scope is SourceScope.EXTRA]
    assert [src.precedence for src in extra_sources] == [
        PrecedenceKey(SourceTier.EXTRA, 0, 0),
        PrecedenceKey(SourceTier.EXTRA, 0, 1),
        PrecedenceKey(SourceTier.EXTRA, 0, 2),
    ]

    # Verify archive omitted by default and config sources skipped when disabled.
    no_archive_or_cfg = build_search_plan(
        project_root=pkg,
        config_dir=cfg,
        include_archive=False,
        include_config_sources=False,
        home_dir=home,
        system_dir=system,
    )
    assert all(
        src.scope is not SourceScope.ARCHIVE for src in no_archive_or_cfg.sources
    )
    assert all(src.scope is not SourceScope.CONFIG for src in no_archive_or_cfg.sources)

    # get_standard_search_roots matches build_search_plan without archive/config/extra.
    standard = get_standard_search_roots(pkg, cfg, home_dir=home, system_dir=system)
    assert standard == [
        (src.root, src.source_label) for src in no_archive_or_cfg.sources
    ]

    # Default home_dir=None and system_dir=None paths.
    monkeypatch.setenv("HOME", str(home))
    default_plan = build_search_plan(
        project_root=pkg,
        config_dir=cfg,
        include_config_sources=False,
    )
    assert any(
        src.scope is SourceScope.OPENCODE_PROJECT for src in default_plan.sources
    )


def test_build_search_plan_promotes_duplicate_roots_to_highest_precedence(
    tmp_path: Path,
) -> None:
    home = tmp_path / "home"
    proj = tmp_path / "proj"
    shared_opencode = proj / ".opencode"
    (shared_opencode / "skills").mkdir(parents=True)

    real_extra = tmp_path / "real-extra"
    real_extra.mkdir()
    symlink_extra = tmp_path / "link-extra"
    symlink_extra.symlink_to(real_extra)

    plan = build_search_plan(
        project_root=proj,
        config_dir=shared_opencode,
        extra_paths=(real_extra, symlink_extra),
        include_config_sources=False,
        home_dir=home,
        system_dir=tmp_path / "no-system",
    )
    assert len(plan.sources) == 2
    assert plan.sources[0].scope is SourceScope.OPENCODE_PROJECT
    assert plan.sources[1].scope is SourceScope.EXTRA
    assert plan.sources[1].precedence == PrecedenceKey(SourceTier.EXTRA, 0, 1)


def test_scan_skill_root_layouts_nesting_and_max_depth_truncation(
    tmp_path: Path,
) -> None:
    root = tmp_path / "skills"
    root.mkdir()

    # Depth 0 standalone .md discovered; SKILL.md and .txt ignored.
    (root / "review.md").write_text("# Review\n", encoding="utf-8")
    (root / "SKILL.md").write_text("# Ignored root SKILL\n", encoding="utf-8")
    (root / "notes.txt").write_text("ignored\n", encoding="utf-8")

    # Hidden dirs and excluded dirs skipped.
    (root / ".hidden").mkdir()
    (root / ".hidden" / "SKILL.md").write_text("# Hidden\n", encoding="utf-8")
    (root / "node_modules" / "pkg").mkdir(parents=True)
    (root / "node_modules" / "pkg" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )
    (root / "__pycache__" / "mod").mkdir(parents=True)
    (root / "__pycache__" / "mod" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    # Non-file/non-dir entry (real FIFO) silently skipped.
    os.mkfifo(root / "event-pipe")

    # Skill directory stops recursion (nested child SKILL.md ignored).
    top_skill = root / "git-release"
    (top_skill / "nested-child").mkdir(parents=True)
    (top_skill / "SKILL.md").write_text("# Top\n", encoding="utf-8")
    (top_skill / "nested-child" / "SKILL.md").write_text(
        "# Ignored\n", encoding="utf-8"
    )

    # Grouping directory: nested standalone .md ignored, nested skill discovered.
    nested_skill = root / "teams" / "release"
    nested_skill.mkdir(parents=True)
    (root / "teams" / "not-standalone.md").write_text("# Ignored\n", encoding="utf-8")
    (nested_skill / "SKILL.md").write_text("# Release\n", encoding="utf-8")

    # Depth 6 skill discovered; depth 6 grouping dir truncated with diagnostic.
    assert MAX_NESTING_DEPTH == 6
    depth6_skill = root / "d1" / "d2" / "d3" / "d4" / "d5" / "at-six"
    depth6_skill.mkdir(parents=True)
    (depth6_skill / "SKILL.md").write_text("# Depth 6\n", encoding="utf-8")

    depth7_skill = root / "e1" / "e2" / "e3" / "e4" / "e5" / "e6" / "at-seven"
    depth7_skill.mkdir(parents=True)
    (depth7_skill / "SKILL.md").write_text("# Depth 7\n", encoding="utf-8")

    result = scan_skill_root(_make_source(root))
    assert result.errors == ()
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert set(by_id) == {"review", "git-release", "release", "at-six"}
    assert by_id["review"].skill_format is SkillFormat.STANDALONE
    assert by_id["git-release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["release"].skill_format is SkillFormat.DIRECTORY
    assert by_id["at-six"].skill_format is SkillFormat.DIRECTORY
    assert len(result.diagnostics) == 1
    assert f"max depth ({MAX_NESTING_DEPTH})" in result.diagnostics[0]


def test_scan_skill_root_bug9_symlinked_root_preserves_logical_path(
    tmp_path: Path,
) -> None:
    real_root = tmp_path / "real-skills"
    (real_root / "deploy").mkdir(parents=True)
    (real_root / "deploy" / "SKILL.md").write_text("# Deploy\n", encoding="utf-8")
    (real_root / "quick.md").write_text("# Quick\n", encoding="utf-8")

    link_root = tmp_path / "linked-skills"
    link_root.symlink_to(real_root)

    result = scan_skill_root(_make_source(link_root))
    assert result.errors == ()
    assert result.diagnostics == ()
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert by_id["deploy"].logical_path == link_root / "deploy" / "SKILL.md"
    assert by_id["deploy"].path == (real_root / "deploy" / "SKILL.md").resolve()
    assert by_id["quick"].logical_path == link_root / "quick.md"
    assert by_id["quick"].path == (real_root / "quick.md").resolve()


def test_scan_skill_root_symlinks_cycles_and_broken_entries(tmp_path: Path) -> None:
    external = tmp_path / "external"
    ext_dir = external / "real-skill"
    ext_dir.mkdir(parents=True)
    (ext_dir / "SKILL.md").write_text("# External\n", encoding="utf-8")
    ext_md = external / "standalone.md"
    ext_md.write_text("# Standalone\n", encoding="utf-8")

    root = tmp_path / "skills"
    root.mkdir()

    # Valid external symlinks (shared target is allowed, not a cycle).
    (root / "linked-a").symlink_to(ext_dir)
    (root / "linked-b").symlink_to(ext_dir)
    (root / "linked-doc.md").symlink_to(ext_md)

    # Broken child symlink fails closed.
    (root / "broken-child").symlink_to(tmp_path / "missing-target")

    # Mutual symlink loop fails closed via RuntimeError in resolve(strict=True).
    loop_a = root / "loop-a"
    loop_b = root / "loop-b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)

    # Directory symlink cycle pointing back to root.
    group = root / "group"
    group.mkdir()
    (group / "back-to-root").symlink_to(root)

    # Broken SKILL.md symlink inside skill dir must fail closed (is_symlink() check).
    broken_md_dir = root / "broken-skill-md"
    broken_md_dir.mkdir()
    (broken_md_dir / "SKILL.md").symlink_to(tmp_path / "missing-skill-md")

    # SKILL.md as a directory must fail closed.
    dir_as_md = root / "dir-as-skill-md"
    (dir_as_md / "SKILL.md").mkdir(parents=True)

    result = scan_skill_root(_make_source(root))
    by_id = {entry.skill_id: entry for entry in result.entries}
    assert set(by_id) == {"linked-a", "linked-b", "linked-doc"}

    reasons = [str(err) for err in result.errors]
    assert any("broken-child" in r for r in reasons)
    assert any("loop-a" in r for r in reasons)
    assert any("symlink cycle detected" in r for r in reasons)
    assert any("broken-skill-md" in r for r in reasons)
    assert any("SKILL.md is not a regular file" in r for r in reasons)


def test_scan_skill_root_root_level_errors_and_unreadable_directory(
    tmp_path: Path,
) -> None:
    # Built-in source rejected.
    builtin = scan_skill_root(_make_source(tmp_path, label="builtin"))
    assert len(builtin.errors) == 1
    assert isinstance(builtin.errors[0], SearchRootError)
    assert "built-in" in builtin.errors[0].reason

    # Broken root symlink rejected.
    broken_root = tmp_path / "broken-root"
    broken_root.symlink_to(tmp_path / "nowhere")
    broken_res = scan_skill_root(_make_source(broken_root))
    assert len(broken_res.errors) == 1
    assert "broken symlink" in str(broken_res.errors[0])

    # Non-existent root yields warning diagnostic, no error.
    missing = scan_skill_root(_make_source(tmp_path / "absent"))
    assert missing.entries == ()
    assert missing.errors == ()
    assert len(missing.diagnostics) == 1
    assert "does not exist" in missing.diagnostics[0]

    # Regular file as root rejected.
    reg_file = tmp_path / "not-a-dir.txt"
    reg_file.write_text("hello\n", encoding="utf-8")
    file_res = scan_skill_root(_make_source(reg_file))
    assert len(file_res.errors) == 1
    assert "not a directory" in str(file_res.errors[0])

    # Unreadable directory triggers SearchRootError on iterdir().
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o000)
    try:
        locked_res = scan_skill_root(_make_source(locked))
    finally:
        locked.chmod(0o755)
    assert len(locked_res.errors) == 1
    assert "cannot read search root" in str(locked_res.errors[0])


def test_plan_builder_preserves_higher_precedence_on_duplicate_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / "shared-root"
    root.mkdir()
    builder_cls = cast(
        "Callable[[], _PlanBuilderLike]",
        vars(roots_module)["_PlanBuilder"],
    )
    builder = builder_cls()
    builder.add(
        root,
        scope=SourceScope.EXTRA,
        label="extra",
        precedence=PrecedenceKey(SourceTier.EXTRA, 0, 1),
        origin="cli:--extra-paths",
    )
    builder.add(
        root,
        scope=SourceScope.OPENCODE_GLOBAL,
        label="global",
        precedence=PrecedenceKey(SourceTier.SYSTEM_AND_GLOBAL, 0, 2),
        origin="global:opencode",
    )
    built = builder.build()
    assert len(built) == 1
    assert built[0].scope is SourceScope.EXTRA
    assert built[0].precedence == PrecedenceKey(SourceTier.EXTRA, 0, 1)


def test_scan_skill_root_defensive_none_target_guards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "skills"
    skill_dir = root / "alpha"
    skill_dir.mkdir(parents=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text("# Alpha\n", encoding="utf-8")
    sibling = root / "ghost.md"
    sibling.write_text("# Ghost\n", encoding="utf-8")

    # Root fails to resolve after is_dir() succeeds (e.g. TOCTOU race).
    def _fail_root(entry: Path) -> tuple[Path | None, SearchRootError | None]:
        return None, SearchRootError(entry, "vanished during resolve")

    monkeypatch.setattr(scanner_module, "_resolve_entry_target", _fail_root)
    root_err = scan_skill_root(_make_source(root))
    assert len(root_err.errors) == 1
    assert "vanished during resolve" in str(root_err.errors[0])

    # Defensive (None, None) returns for child entry and SKILL.md skip without crash.
    def _none_for_child_and_md(
        entry: Path,
    ) -> tuple[Path | None, SearchRootError | None]:
        if entry in (sibling, skill_md):
            return None, None
        return entry.resolve(strict=True), None

    monkeypatch.setattr(scanner_module, "_resolve_entry_target", _none_for_child_and_md)
    skipped = scan_skill_root(_make_source(root))
    assert skipped.entries == ()
    assert skipped.errors == ()
