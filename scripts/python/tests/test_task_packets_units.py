"""Unit tests for lib.task_packets and all three task CLI callbacks."""

from __future__ import annotations

import io
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import click
import pytest

from cli import init_task_packet as init_cli
from cli import render_task_markdown as render_cli
from cli import validate_task_structure as validate_cli
from lib.shared import load_task_packet_schema
from lib.task_packets import (
    InvalidTaskPacketError,
    TaskPacketSchemaError,
    auto_fix,
    auto_fix_task_structure,
    initialize_task_packet,
    validate,
)
from lib.task_packets import initialize as init_mod

pytestmark = pytest.mark.unit


def _packet(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "summary": "Build cache module cleanly.",
        "slug": "build-cache",
        "planningContext": {
            "planningSkills": ["python-domain-planning"],
            "assumptions": [],
            "sharedContracts": ["Cache.get(k) -> str | None"],
        },
        "tasks": [
            {
                "taskId": "task-1",
                "purpose": "Implement cache module.",
                "context": "x" * 60,
                "contracts": ["Cache.get(k)"],
                "filesToRead": ["README.md"],
                "filesToWrite": ["src/cache.py"],
                "skills": ["generic-executor"],
                "executionInstructions": [
                    {"step": 1, "action": "Create src/cache.py."}
                ],
                "verification": ["pytest -q passes"],
                "expectedOutput": "Summary of changes.",
                "dependencies": [],
            }
        ],
    }
    data.update(overrides)
    return data


def test_initialize_task_packet_default_dir_file_and_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Publish to default .tasks/, explicit file, and reject invalid input."""
    monkeypatch.chdir(tmp_path)
    default_dest = initialize_task_packet(_packet())
    assert default_dest.parent == Path(".tasks")
    assert default_dest.is_file()

    exact_dest = tmp_path / "custom" / "tasks.json"
    assert (
        initialize_task_packet(_packet(), output_file=exact_dest) == exact_dest
    )
    with pytest.raises(FileExistsError):
        initialize_task_packet(_packet(), output_file=exact_dest)

    with pytest.raises(ValueError, match="not both"):
        initialize_task_packet(_packet(), tmp_path, output_file=exact_dest)

    with pytest.raises(InvalidTaskPacketError, match="canonical task-packet"):
        initialize_task_packet({"bad": True}, output_file=tmp_path / "x.json")

    monkeypatch.setattr(
        init_mod,
        "load_task_packet_schema",
        lambda **_kw: (_ for _ in ()).throw(OSError("no schema")),
    )
    with pytest.raises(TaskPacketSchemaError, match="failed to load"):
        initialize_task_packet(_packet(), output_file=tmp_path / "y.json")


def test_validate_and_autofix_edge_paths(tmp_path: Path) -> None:
    """Cover DAG cycles, write conflicts, autofix bounds, and bad files."""
    schema = load_task_packet_schema()
    pkt = _packet()
    assert validate(pkt, schema) == (True, [])

    # Self-dependency + unknown dependency + duplicate taskId + write conflict
    t2 = deepcopy(pkt["tasks"][0])
    t2["taskId"] = "task-2"
    t2["dependencies"] = [
        {"taskId": "task-2", "handoff": "self"},
        {"taskId": "ghost", "handoff": "missing"},
    ]
    pkt["tasks"].append(t2)
    valid, errors = validate(pkt, schema)
    assert valid is False
    joined = "\n".join(errors)
    assert "self-reference" in joined
    assert "unknown taskId" in joined
    assert "write-target-conflict" in joined

    # Serialized write via dependency clears write conflict; 2-node cycle fails
    t2["dependencies"] = [{"taskId": "task-1", "handoff": "ordered"}]
    assert validate(pkt, schema) == (True, [])
    pkt["tasks"][0]["dependencies"] = [{"taskId": "task-2", "handoff": "loop"}]
    valid_cyc, err_cyc = validate(pkt, schema)
    assert valid_cyc is False
    assert any("cycle" in e for e in err_cyc)

    # Duplicate taskId
    dup = _packet()
    dup["tasks"].append(deepcopy(dup["tasks"][0]))
    valid_dup, err_dup = validate(dup, schema)
    assert valid_dup is False
    assert any("duplicated" in e for e in err_dup)

    # auto_fix unit paths including non-list skills & unrepairable files
    assert auto_fix([{"skills": "not-a-list"}]) is False

    bad_root = tmp_path / "bad-root.json"
    bad_root.write_text('{"bad": 1}', encoding="utf-8")
    assert auto_fix_task_structure(bad_root, schema)["valid"] is False

    # State file with non-dict root accepted by loose schema triggers guard
    loose_schema = {"type": "object"}
    not_dict = tmp_path / "not-dict.json"
    not_dict.write_text('{"tasks": "nope"}', encoding="utf-8")
    assert auto_fix_task_structure(not_dict, loose_schema)["valid"] is False

    bad_task_item = tmp_path / "bad-task-item.json"
    bad_task_item.write_text('{"tasks": [1]}', encoding="utf-8")
    assert (
        auto_fix_task_structure(bad_task_item, loose_schema)["valid"] is False
    )

    # Repairable skills (>4, dup, empty) fixed cleanly & written atomically
    repairable = _packet()
    repairable["tasks"][0]["skills"] = ["a", "", "a", "b", "c", "d", "e"]
    rep_file = tmp_path / "repair.json"
    rep_file.write_text(json.dumps(repairable), encoding="utf-8")
    res = auto_fix_task_structure(rep_file, schema)
    assert res == {"valid": True, "fixed": True}
    assert json.loads(rep_file.read_text())["tasks"][0]["skills"] == [
        "a",
        "b",
        "c",
        "d",
    ]

    # Repairable skills becomes empty -> schema error after auto_fix
    empty_skills = _packet()
    empty_skills["tasks"][0]["skills"] = ["", ""]
    empty_file = tmp_path / "empty-skills.json"
    empty_file.write_text(json.dumps(empty_skills), encoding="utf-8")
    assert auto_fix_task_structure(empty_file, schema)["valid"] is False

    # Valid schema but custom structural failure (placeholder path) -> False
    custom_fail = _packet()
    custom_fail["tasks"][0]["filesToWrite"] = ["src/<placeholder>.py"]
    cf_file = tmp_path / "custom-fail.json"
    cf_file.write_text(json.dumps(custom_fail), encoding="utf-8")
    assert auto_fix_task_structure(cf_file, schema)["valid"] is False


def test_task_cli_callbacks_cover_all_exit_codes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise init, validate, and render CLI callbacks directly."""
    assert init_cli.main.callback is not None
    assert validate_cli.main.callback is not None
    assert render_cli.main.callback is not None
    monkeypatch.chdir(tmp_path)

    # --- init-task-packet callback ---
    with pytest.raises(SystemExit) as exc:
        init_cli.main.callback(
            output_dir=tmp_path, output_file=tmp_path / "a.json"
        )
    assert exc.value.code == 2

    class _BadStdin:
        def read(self) -> str:
            raise OSError("stdin failed")

    monkeypatch.setattr(click, "get_text_stream", lambda _n: _BadStdin())
    with pytest.raises(SystemExit) as exc:
        init_cli.main.callback(output_dir=tmp_path, output_file=None)
    assert exc.value.code == 3

    for payload, code in (
        ("{bad", 2),
        ("[1, 2]", 2),
        ('{"invalid": true}', 2),
    ):
        monkeypatch.setattr(
            click, "get_text_stream", lambda _n, p=payload: io.StringIO(p)
        )
        with pytest.raises(SystemExit) as exc:
            init_cli.main.callback(output_dir=tmp_path, output_file=None)
        assert exc.value.code == code

    good_json = json.dumps(_packet())
    monkeypatch.setattr(
        click, "get_text_stream", lambda _n: io.StringIO(good_json)
    )
    out_packet = tmp_path / "pkt.json"
    init_cli.main.callback(output_dir=None, output_file=out_packet)
    assert str(out_packet) in capsys.readouterr().out

    # FileExistsError -> exit 3
    monkeypatch.setattr(
        click, "get_text_stream", lambda _n: io.StringIO(good_json)
    )
    with pytest.raises(SystemExit) as exc:
        init_cli.main.callback(output_dir=None, output_file=out_packet)
    assert exc.value.code == 3

    # --- validate-task-structure callback ---
    schema_file = tmp_path / "schema.json"
    schema_file.write_text(
        json.dumps(load_task_packet_schema()), encoding="utf-8"
    )
    bad_schema = tmp_path / "bad-schema.json"
    bad_schema.write_text("not json", encoding="utf-8")

    # Mutual exclusivity & missing args
    for kwargs in (
        {
            "file_path": str(out_packet),
            "stdin": False,
            "state_file": str(out_packet),
            "auto_fix": False,
        },
        {
            "file_path": str(out_packet),
            "stdin": True,
            "state_file": None,
            "auto_fix": False,
        },
        {
            "file_path": None,
            "stdin": False,
            "state_file": None,
            "auto_fix": False,
        },
        {
            "file_path": str(out_packet),
            "stdin": False,
            "state_file": None,
            "auto_fix": True,
        },
    ):
        with pytest.raises(SystemExit) as exc:
            validate_cli.main.callback(schema=str(schema_file), **kwargs)
        assert exc.value.code == 2

    # Schema load error -> 3
    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=str(out_packet),
            stdin=False,
            state_file=None,
            auto_fix=False,
            schema=str(bad_schema),
        )
    assert exc.value.code == 3

    # Auto-fix success (0), failure (1), and exception (2)
    validate_cli.main.callback(
        file_path=None,
        stdin=False,
        state_file=str(out_packet),
        auto_fix=True,
        schema=str(schema_file),
    )
    assert json.loads(capsys.readouterr().out)["valid"] is True

    bad_pkt = tmp_path / "bad-pkt.json"
    bad_pkt.write_text('{"bad": true}', encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=None,
            stdin=False,
            state_file=str(bad_pkt),
            auto_fix=True,
            schema=str(schema_file),
        )
    assert exc.value.code == 1

    not_json = tmp_path / "not-json.txt"
    not_json.write_text("{broken", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=None,
            stdin=False,
            state_file=str(not_json),
            auto_fix=True,
            schema=str(schema_file),
        )
    assert exc.value.code == 2

    # Validate file_path, --state-file, --stdin, read error, bad JSON, invalid
    validate_cli.main.callback(
        file_path=str(out_packet),
        stdin=False,
        state_file=None,
        auto_fix=False,
        schema=str(schema_file),
    )
    validate_cli.main.callback(
        file_path=None,
        stdin=False,
        state_file=str(out_packet),
        auto_fix=False,
        schema=str(schema_file),
    )
    monkeypatch.setattr(
        click, "get_text_stream", lambda _n: io.StringIO(good_json)
    )
    validate_cli.main.callback(
        file_path=None,
        stdin=True,
        state_file=None,
        auto_fix=False,
        schema=str(schema_file),
    )
    monkeypatch.setattr(click, "get_text_stream", lambda _n: _BadStdin())
    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=None,
            stdin=True,
            state_file=None,
            auto_fix=False,
            schema=str(schema_file),
        )
    assert exc.value.code == 3

    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=str(not_json),
            stdin=False,
            state_file=None,
            auto_fix=False,
            schema=str(schema_file),
        )
    assert exc.value.code == 2

    with pytest.raises(SystemExit) as exc:
        validate_cli.main.callback(
            file_path=str(bad_pkt),
            stdin=False,
            state_file=None,
            auto_fix=False,
            schema=str(schema_file),
        )
    assert exc.value.code == 1

    # --- render-task-markdown callback ---
    out_md = tmp_path / "tasks.md"
    render_cli.main.callback(
        input_file=out_packet, output_file=out_md, overwrite=False
    )
    assert out_md.is_file()

    # Existing output without --overwrite -> OSError -> exit 3
    with pytest.raises(SystemExit) as exc:
        render_cli.main.callback(
            input_file=out_packet, output_file=out_md, overwrite=False
        )
    assert exc.value.code == 3

    # Output outside cwd -> ValueError -> exit 2
    with pytest.raises(SystemExit) as exc:
        render_cli.main.callback(
            input_file=out_packet,
            output_file=tmp_path.parent / "outside.md",
            overwrite=False,
        )
    assert exc.value.code == 2

    # Non-object JSON -> ValueError -> exit 2
    list_json = tmp_path / "list.json"
    list_json.write_text("[]", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        render_cli.main.callback(
            input_file=list_json,
            output_file=tmp_path / "other.md",
            overwrite=False,
        )
    assert exc.value.code == 2
