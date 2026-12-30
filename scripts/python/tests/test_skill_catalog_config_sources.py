"""Unit tests for offline JSONC parsing and opencode.json(c) skill sources."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from lib.skill_catalog import (
    ConfigSourceError,
    discover_config_skill_sources,
    extract_skill_entries,
    iter_ancestors_farthest_first,
    parse_jsonc,
    strip_jsonc,
)

pytestmark = pytest.mark.unit


def test_strip_jsonc_handles_comments_strings_and_trailing_commas() -> None:
    """Strip comments and trailing commas without corrupting string literals."""
    raw = """
    {
      // Line comment with "quotes"
      "url": "https://example.com/a//b/*not-comment*/",
      "escaped": "value with \\"quote\\" and ,}",
      /* Multi-line
         block comment */
      "skills": [
        "./team-skills", /* inline block */
      ],
    }
    """
    parsed = json.loads(strip_jsonc(raw))
    assert parsed["url"] == "https://example.com/a//b/*not-comment*/"
    assert parsed["escaped"] == 'value with "quote" and ,}'
    assert parsed["skills"] == ["./team-skills"]

    with pytest.raises(ValueError, match="unterminated block comment"):
        strip_jsonc('{"a": 1 /* never closed')


def test_parse_jsonc_and_extract_skill_entries_validation() -> None:
    """Validate JSONC roots, V2 array, V1 paths/urls object, and errors."""
    cfg = Path("/proj/opencode.jsonc")
    assert parse_jsonc('{"skills": ["./a",],}', config_path=cfg) == {
        "skills": ["./a"]
    }

    with pytest.raises(ConfigSourceError, match="malformed JSONC"):
        parse_jsonc("{bad", config_path=cfg)

    with pytest.raises(ConfigSourceError, match="root must be a JSON object"):
        parse_jsonc('["not-object"]', config_path=cfg)

    assert extract_skill_entries({}, config_path=cfg) == []
    assert extract_skill_entries(
        {"skills": ["./a", "~/b"]}, config_path=cfg
    ) == [
        "./a",
        "~/b",
    ]
    assert extract_skill_entries(
        {"skills": {"paths": ["./p"], "urls": ["https://x.test/"]}},
        config_path=cfg,
    ) == ["./p", "https://x.test/"]

    with pytest.raises(ConfigSourceError, match="'skills' must be a list"):
        extract_skill_entries({"skills": [123]}, config_path=cfg)

    with pytest.raises(ConfigSourceError, match="'skills.paths' must be"):
        extract_skill_entries({"skills": {"paths": "bad"}}, config_path=cfg)

    with pytest.raises(ConfigSourceError, match="list of paths/URLs"):
        extract_skill_entries({"skills": 42}, config_path=cfg)


def test_discover_config_skill_sources_merge_order_and_resolution(
    tmp_path: Path,
) -> None:
    """Resolve global, ancestor, .opencode, and system configs in V2 order."""
    home = tmp_path / "home"
    cfg_dir = home / ".config" / "opencode"
    system_dir = tmp_path / "etc" / "opencode"
    repo = tmp_path / "work" / "repo"
    pkg = repo / "packages" / "web"

    d_global = tmp_path / "s_global"
    d_repo_direct = tmp_path / "s_repo_direct"
    d_pkg_rel = pkg / "local-skills"
    d_repo_dot = tmp_path / "s_repo_dot"
    d_home_tilde = home / "shared-skills"
    d_system = tmp_path / "s_system"
    for directory in (
        cfg_dir,
        system_dir,
        pkg,
        repo / ".opencode",
        d_global,
        d_repo_direct,
        d_pkg_rel,
        d_repo_dot,
        d_home_tilde,
        d_system,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    (cfg_dir / "opencode.json").write_text(
        json.dumps({"skills": [str(d_global), "https://example.com/skills/"]}),
        encoding="utf-8",
    )
    (repo / "opencode.jsonc").write_text(
        f'{{\n  // repo config\n  "skills": [\n'
        f'    "{d_repo_direct}",\n    "~/shared-skills",\n  ],\n}}\n',
        encoding="utf-8",
    )
    (pkg / "opencode.json").write_text(
        json.dumps(
            {
                "skills": {
                    "paths": ["./local-skills", "~", "./missing-dir"],
                    "urls": ["http://example.com/catalog/"],
                }
            }
        ),
        encoding="utf-8",
    )
    (repo / ".opencode" / "opencode.jsonc").write_text(
        json.dumps({"skills": [str(d_repo_dot)]}), encoding="utf-8"
    )
    (system_dir / "opencode.json").write_text(
        json.dumps({"skills": [str(d_system)]}), encoding="utf-8"
    )

    entries, diags = discover_config_skill_sources(
        project_root=pkg,
        config_dir=cfg_dir,
        ancestors=iter_ancestors_farthest_first(pkg),
        system_dir=system_dir,
        home_dir=home,
    )
    paths = [path.resolve() for path, _ in entries]
    assert paths == [
        d_global.resolve(),
        d_repo_direct.resolve(),
        d_home_tilde.resolve(),
        d_pkg_rel.resolve(),
        home.resolve(),
        d_repo_dot.resolve(),
        d_system.resolve(),
    ]
    assert any("https://example.com/skills/" in d for d in diags)
    assert any("http://example.com/catalog/" in d for d in diags)
    assert any("missing-dir" in d for d in diags)

    # Deduplicate when config_dir == project_root and surface read OSError.
    same_entries, _ = discover_config_skill_sources(
        project_root=cfg_dir,
        config_dir=cfg_dir,
        ancestors=iter_ancestors_farthest_first(cfg_dir),
        system_dir=None,
        home_dir=home,
    )
    assert [path.resolve() for path, _ in same_entries] == [d_global.resolve()]

    with (
        patch.object(Path, "read_text", side_effect=OSError("denied")),
        pytest.raises(ConfigSourceError, match="cannot read config file"),
    ):
        discover_config_skill_sources(
            project_root=cfg_dir,
            config_dir=cfg_dir,
            ancestors=iter_ancestors_farthest_first(cfg_dir),
            system_dir=None,
            home_dir=home,
        )
