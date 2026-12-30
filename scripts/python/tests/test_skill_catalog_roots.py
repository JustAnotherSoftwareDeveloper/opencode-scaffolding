"""Unit tests for OpenCode V2 search-root planning and ancestor ordering."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lib.skill_catalog import (
    SourceScope,
    build_search_plan,
    default_system_config_dir,
    get_standard_search_roots,
    iter_ancestors_farthest_first,
)

pytestmark = pytest.mark.unit


def test_default_system_config_dir_and_ancestors(tmp_path: Path) -> None:
    """Resolve platform system directories and farthest-first ancestors."""
    assert default_system_config_dir("linux") == Path("/etc/opencode")
    assert default_system_config_dir("darwin") == Path(
        "/Library/Application Support/opencode"
    )
    assert default_system_config_dir("win32").name == "opencode"

    nested = tmp_path / "a" / "b" / "c"
    nested.mkdir(parents=True)
    ancestors = iter_ancestors_farthest_first(nested)
    assert ancestors[0] == nested.resolve().anchor or ancestors[0] == Path("/")
    assert ancestors[-1] == nested.resolve()
    assert ancestors[-2] == (tmp_path / "a" / "b").resolve()


def test_build_search_plan_exact_v2_order_and_home_fix(tmp_path: Path) -> None:
    """Verify ~/.claude, ~/.agents, ancestors, legacy skill/, config, extra."""
    home = tmp_path / "home"
    cfg = home / ".config" / "opencode"
    system = tmp_path / "system"
    repo = home / "projects" / "acme"
    pkg = repo / "apps" / "web"
    cfg_extra = tmp_path / "config-declared"
    cli_extra = tmp_path / "cli-extra"

    dirs = [
        cfg / "archive" / "skills",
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
        cli_extra,
    ]
    for directory in dirs:
        directory.mkdir(parents=True, exist_ok=True)

    (pkg / "opencode.json").write_text(
        json.dumps({"skills": [str(cfg_extra)]}), encoding="utf-8"
    )

    sources, diags = build_search_plan(
        project_root=pkg,
        config_dir=cfg,
        extra_paths=(cli_extra,),
        include_archive=True,
        home_dir=home,
        system_dir=system,
    )
    assert diags == ()
    assert [src.root.resolve() for src in sources] == [
        d.resolve() for d in dirs
    ]
    assert sources[1].scope is SourceScope.CLAUDE_GLOBAL
    assert sources[4].scope is SourceScope.AGENTS_GLOBAL
    assert sources[-2].scope is SourceScope.CONFIG
    assert sources[-1].scope is SourceScope.EXTRA

    # Compatibility helper omits archive and config sources.
    std = get_standard_search_roots(pkg, cfg, home_dir=home, system_dir=system)
    assert [root.resolve() for root, _ in std] == [
        d.resolve() for d in dirs[1:-2]
    ]


def test_build_search_plan_deduplicates_overlapping_roots(
    tmp_path: Path,
) -> None:
    """Elevate or deduplicate identical roots without duplicate scans."""
    home = tmp_path / "home"
    proj = tmp_path / "proj"
    shared_opencode = proj / ".opencode"
    (shared_opencode / "skills").mkdir(parents=True)
    extra_dir = tmp_path / "extra"
    extra_dir.mkdir()

    # config_dir == proj/.opencode -> single entry elevated to OPENCODE_PROJECT.
    sources, _ = build_search_plan(
        project_root=proj,
        config_dir=shared_opencode,
        extra_paths=(extra_dir, extra_dir),
        include_config_sources=False,
        home_dir=home,
        system_dir=tmp_path / "no-sys",
    )
    roots = [src.root.resolve() for src in sources]
    assert roots == [
        (shared_opencode / "skills").resolve(),
        extra_dir.resolve(),
    ]
    assert sources[0].scope is SourceScope.OPENCODE_PROJECT
    assert sources[1].scope is SourceScope.EXTRA
