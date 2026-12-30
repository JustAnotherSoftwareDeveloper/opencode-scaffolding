"""Unit tests for JSONC stripping/parsing and OpenCode config-source discovery."""

from __future__ import annotations

from pathlib import Path

import pytest

from lib.skill_catalog import (
    ConfigSourceError,
    discover_config_skill_sources,
    extract_skill_entries,
    parse_jsonc,
    strip_jsonc,
)

pytestmark = pytest.mark.unit


def test_strip_jsonc_handles_empty_comments_strings_and_trailing_commas() -> None:
    assert strip_jsonc("") == ""

    raw = (
        "{\n"
        "  // line comment before key\n"
        '  "url": "https://example.com//path/*not-comment*/",\r\n'
        '  "escaped": "quote \\" and slash \\\\", // inline comment with CRLF\r\n'
        '  "inline_block": /* sep */123,\n'
        "  /* multi\n"
        "     line\n"
        "     comment */\n"
        '  "items": [\n'
        '    "a",\n'
        '    "b", /* trailing block */ // trailing line\n'
        "  ],\n"
        '  "nested": {"ok": true,},\n'
        "}\n"
        "// comment at eof without newline"
    )
    stripped = strip_jsonc(raw)
    # Multi-line block comment preserved exact newline count (2 newlines inside).
    assert "\n\n" in stripped
    assert "/* sep */" not in stripped
    assert " 123" in stripped
    assert "https://example.com//path/*not-comment*/" in stripped
    assert 'quote \\" and slash \\\\' in stripped

    parsed = parse_jsonc(raw, config_path=Path("opencode.jsonc"))
    assert parsed["url"] == "https://example.com//path/*not-comment*/"
    assert parsed["escaped"] == 'quote " and slash \\'
    assert parsed["inline_block"] == 123
    assert parsed["items"] == ["a", "b"]
    assert parsed["nested"] == {"ok": True}


def test_strip_jsonc_preserves_invalid_tokens_and_rejects_unterminated_block() -> None:
    # Unterminated block comment raises ValueError directly.
    with pytest.raises(ValueError, match="unterminated block comment"):
        strip_jsonc('{"a": 1} /* never closed')

    # Single slash not followed by / or * and trailing slash at EOF stay intact.
    assert strip_jsonc("/x") == "/x"
    assert strip_jsonc("/") == "/"

    # Trailing backslash at EOF inside an unterminated string does not crash.
    assert strip_jsonc('"abc\\') == '"abc\\'

    # Leading commas and consecutive commas remain intact so json.loads rejects them.
    assert strip_jsonc('{, "a": 1}') == '{, "a": 1}'
    assert strip_jsonc("[, 1]") == "[, 1]"
    assert strip_jsonc("[1,, 2]") == "[1,, 2]"

    # Objects and arrays without trailing commas remain valid and untouched.
    assert strip_jsonc('{"a": [1, 2]}') == '{"a": [1, 2]}'


def test_parse_jsonc_errors(tmp_path: Path) -> None:
    cfg = tmp_path / "opencode.jsonc"

    with pytest.raises(ConfigSourceError) as exc_info:
        parse_jsonc('{"a": 1} /* unterminated', config_path=cfg)
    assert exc_info.value.config_path == cfg
    assert "malformed JSONC" in exc_info.value.reason

    for invalid_json in ('{, "a": 1}', "[1,, 2]", '{"a": /x}'):
        with pytest.raises(ConfigSourceError, match="malformed JSONC"):
            parse_jsonc(invalid_json, config_path=cfg)

    for non_object in ('["a", "b"]', '"just-a-string"', "42", "true"):
        with pytest.raises(ConfigSourceError, match="root must be a JSON object"):
            parse_jsonc(non_object, config_path=cfg)


def test_extract_skill_entries_v2_v1_and_validation_errors(tmp_path: Path) -> None:
    cfg = tmp_path / "opencode.json"

    assert extract_skill_entries({}, config_path=cfg) == ()
    assert extract_skill_entries({"skills": None}, config_path=cfg) == ()
    assert extract_skill_entries({"skills": []}, config_path=cfg) == ()
    assert extract_skill_entries(
        {"skills": ["./local", "https://example.com/skills.json"]},
        config_path=cfg,
    ) == ("./local", "https://example.com/skills.json")

    # V1 object shapes: both, partial, None values, and empty mapping.
    assert extract_skill_entries(
        {
            "skills": {
                "paths": ["./p1", "./p2"],
                "urls": ["http://example.com/u1"],
            }
        },
        config_path=cfg,
    ) == ("./p1", "./p2", "http://example.com/u1")
    assert extract_skill_entries(
        {"skills": {"paths": ["./only-paths"], "urls": None}},
        config_path=cfg,
    ) == ("./only-paths",)
    assert extract_skill_entries({"skills": {}}, config_path=cfg) == ()

    # Invalid top-level skills shape.
    with pytest.raises(ConfigSourceError, match="must be a list of paths/URLs"):
        extract_skill_entries({"skills": 123}, config_path=cfg)

    # Invalid list items in V2 array.
    for bad_list in ([123], [""], ["   "]):
        with pytest.raises(ConfigSourceError, match="list of non-empty strings"):
            extract_skill_entries({"skills": bad_list}, config_path=cfg)

    # Invalid V1 paths/urls types and entries.
    with pytest.raises(ConfigSourceError, match=r"'skills\.paths' must be a list"):
        extract_skill_entries({"skills": {"paths": "./not-a-list"}}, config_path=cfg)
    with pytest.raises(ConfigSourceError, match=r"'skills\.urls' must be a list"):
        extract_skill_entries({"skills": {"urls": [42]}}, config_path=cfg)


def test_discover_config_skill_sources_merges_resolves_and_deduplicates(
    tmp_path: Path,
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    home_sub = home / "my-skills"
    home_sub.mkdir()

    system_dir = tmp_path / "system"
    system_dir.mkdir()
    sys_skills = tmp_path / "sys-skills"
    sys_skills.mkdir()

    config_dir = tmp_path / "global-config"
    config_dir.mkdir()
    global_skills = tmp_path / "global-skills"
    global_skills.mkdir()

    ancestor = tmp_path / "workspace"
    project = ancestor / "app"
    (project / ".opencode").mkdir(parents=True)

    rel_skills = project / "local-skills"
    rel_skills.mkdir()
    abs_skills = tmp_path / "abs-skills"
    abs_skills.mkdir()

    broken_link = project / "broken-skills-link"
    broken_link.symlink_to(tmp_path / "does-not-exist")

    # opencode.json in config_dir (uses absolute path + remote HTTP/HTTPS URLs).
    (config_dir / "opencode.json").write_text(
        '{"skills": ["'
        + str(global_skills)
        + '", "http://example.com/a", "https://example.com/b"]}',
        encoding="utf-8",
    )
    # Symlink opencode.jsonc in ancestor to config_dir/opencode.json -> deduplicated!
    (ancestor / "opencode.jsonc").symlink_to(config_dir / "opencode.json")

    # opencode.jsonc in project with V1 format, ~, ~/sub, relative, missing, broken.
    (project / "opencode.jsonc").write_text(
        "{\n"
        "  // V1 style skills config\n"
        '  "skills": {\n'
        '    "paths": [\n'
        '      "~",\n'
        '      "~/my-skills",\n'
        '      "local-skills",\n'
        '      "missing-dir",\n'
        '      "broken-skills-link",\n'
        "    ],\n"
        '    "urls": ["https://example.com/v1-remote"],\n'
        "  },\n"
        "}\n",
        encoding="utf-8",
    )

    # opencode.json inside project/.opencode with absolute path.
    (project / ".opencode" / "opencode.json").write_text(
        '{"skills": ["' + str(abs_skills) + '"]}',
        encoding="utf-8",
    )

    # opencode.jsonc in system_dir.
    (system_dir / "opencode.jsonc").write_text(
        '{"skills": ["' + str(sys_skills) + '",]}',
        encoding="utf-8",
    )

    result = discover_config_skill_sources(
        project_root=project,
        config_dir=config_dir,
        ancestors=(ancestor, project),
        system_dir=system_dir,
        home_dir=home,
    )

    source_paths = [entry.path for entry in result.sources]
    assert source_paths == [
        global_skills,
        home,
        home_sub,
        rel_skills,
        broken_link,
        abs_skills,
        sys_skills,
    ]
    assert all(entry.origin.startswith("config:") for entry in result.sources)
    assert any("http://example.com/a" in d for d in result.diagnostics)
    assert any("https://example.com/b" in d for d in result.diagnostics)
    assert any("https://example.com/v1-remote" in d for d in result.diagnostics)
    assert any("missing-dir" in d for d in result.diagnostics)

    # Also exercise system_dir=None branch.
    without_system = discover_config_skill_sources(
        project_root=project,
        config_dir=config_dir,
        ancestors=(ancestor, project),
        system_dir=None,
        home_dir=home,
    )
    assert sys_skills not in [entry.path for entry in without_system.sources]


def test_discover_config_skill_sources_fails_closed_on_unreadable_file(
    tmp_path: Path,
) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    config_dir = tmp_path / "cfg"
    config_dir.mkdir()

    # Invalid UTF-8 bytes trigger FileReadError cleanly without permission tricks.
    bad_cfg = project / "opencode.json"
    bad_cfg.write_bytes(b"\xff\xfe\x00invalid-utf8")

    with pytest.raises(ConfigSourceError, match="cannot read config file"):
        discover_config_skill_sources(
            project_root=project,
            config_dir=config_dir,
            ancestors=(project,),
            system_dir=None,
            home_dir=tmp_path,
        )
