"""Unit tests for OpenCode V2 search-root planning and ancestor enumeration."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lib.skill_catalog import (
    PrecedenceKey,
    SearchRootError,
    SourceScope,
    SourceTier,
    build_search_plan,
    default_system_config_dir,
    get_standard_search_roots,
    iter_ancestors_farthest_first,
)

pytestmark = pytest.mark.unit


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

    extra_sources = [src for src in plan.sources if src.scope is SourceScope.EXTRA]
    assert [src.precedence for src in extra_sources] == [
        PrecedenceKey(SourceTier.EXTRA, 0, 0),
        PrecedenceKey(SourceTier.EXTRA, 0, 1),
        PrecedenceKey(SourceTier.EXTRA, 0, 2),
    ]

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

    standard = get_standard_search_roots(pkg, cfg, home_dir=home, system_dir=system)
    assert standard == [
        (src.root, src.source_label) for src in no_archive_or_cfg.sources
    ]

    monkeypatch.setenv("HOME", str(home))
    default_plan = build_search_plan(
        project_root=pkg,
        config_dir=cfg,
        include_config_sources=False,
    )
    assert any(
        src.scope is SourceScope.OPENCODE_PROJECT for src in default_plan.sources
    )


def test_build_search_plan_promotes_duplicate_roots_and_handles_symlink_loops(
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

    # Symlink loop passed as --extra-paths keeps its raw path for scanner fail-closed.
    loop_a = tmp_path / "extra-loop-a"
    loop_b = tmp_path / "extra-loop-b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)

    plan = build_search_plan(
        project_root=proj,
        config_dir=shared_opencode,
        extra_paths=(real_extra, symlink_extra, loop_a),
        include_config_sources=False,
        home_dir=home,
        system_dir=tmp_path / "no-system",
    )
    assert len(plan.sources) == 3
    assert plan.sources[0].scope is SourceScope.OPENCODE_PROJECT
    assert plan.sources[1].scope is SourceScope.EXTRA
    assert plan.sources[1].precedence == PrecedenceKey(SourceTier.EXTRA, 0, 1)
    assert plan.sources[2].root == loop_a

    # Symlink loops as project_root, config_dir, or home_dir fail closed.
    with pytest.raises(SearchRootError, match="cannot resolve project root"):
        iter_ancestors_farthest_first(loop_a)
    with pytest.raises(SearchRootError, match="cannot resolve project root"):
        build_search_plan(
            project_root=loop_a,
            config_dir=shared_opencode,
            include_config_sources=False,
            home_dir=home,
            system_dir=tmp_path / "no-system",
        )
    with pytest.raises(SearchRootError, match="cannot resolve config directory"):
        build_search_plan(
            project_root=proj,
            config_dir=loop_a,
            include_config_sources=False,
            home_dir=home,
            system_dir=tmp_path / "no-system",
        )
    with pytest.raises(SearchRootError, match="cannot resolve home directory"):
        build_search_plan(
            project_root=proj,
            config_dir=shared_opencode,
            include_config_sources=False,
            home_dir=loop_a,
            system_dir=tmp_path / "no-system",
        )
