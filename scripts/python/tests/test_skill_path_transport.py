"""Unit tests for the canonical selected-path transport."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from lib.skill_validator.canonical import (
    transport,
    validate_skill_workspace,
    validate_workspace,
)
from lib.skill_validator.canonical.scope import (
    SkillWorkspace,
    discover_workspace,
)
from lib.skill_validator.canonical.transport import (
    InvalidInputError,
    SelectionError,
    ValidationFailureError,
    encode_selected_paths,
    parse_require_list,
    resolve_effective_root,
    resolve_reference_inventory,
    resolve_skill_path,
    run_adapter,
    select_documents,
    select_workspace,
    write_selected_paths,
)

pytestmark = pytest.mark.unit


def profile_data(
    name: str,
    *,
    class_name: str = "operation",
    role: str = "owner",
) -> dict[str, Any]:
    """Build one valid skill profile for transport fixtures."""
    return {
        "name": name,
        "description": "Use when validating a transport skill",
        "class": class_name,
        "selection": {"role": role, "tags": {"actions": ["validate"]}},
    }


def write_skill(
    repo: Path,
    name: str = "demo",
    *,
    class_name: str = "operation",
    role: str = "owner",
    body: str | None = None,
    files: dict[str, str] | None = None,
) -> Path:
    """Write one skill workspace under *repo* and return its root."""
    root = repo / "skills" / name
    root.mkdir(parents=True)
    if body is None:
        body = (
            "\n1. Apply the rule.\n"
            if class_name in {"operation", "delegated", "inline"}
            else "\nReference material.\n"
        )
    (root / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(
            profile_data(name, class_name=class_name, role=role),
            sort_keys=False,
        )
        + "---"
        + body,
        encoding="utf-8",
    )
    for relative, content in (files or {}).items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def make_repo(tmp_path: Path) -> Path:
    """Create an empty effective repository root."""
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo


# ---------------------------------------------------------------------------
# Root, skill, and workspace validation
# ---------------------------------------------------------------------------


def test_resolve_effective_root_accepts_a_directory(tmp_path: Path) -> None:
    """An existing directory resolves to its real path."""
    assert resolve_effective_root(tmp_path) == tmp_path.resolve()


def test_resolve_effective_root_rejects_empty_missing_and_files(
    tmp_path: Path,
) -> None:
    """Empty values, non-directories, and resolution failures fail closed."""
    with pytest.raises(InvalidInputError):
        resolve_effective_root("")
    file_path = tmp_path / "file.txt"
    file_path.write_text("x", encoding="utf-8")
    with pytest.raises(InvalidInputError):
        resolve_effective_root(file_path)
    with pytest.raises(InvalidInputError):
        resolve_effective_root(tmp_path / "missing")


def test_resolve_effective_root_reports_a_resolution_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An operating-system resolution error is invalid input."""
    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == tmp_path:
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    with pytest.raises(InvalidInputError):
        resolve_effective_root(tmp_path)


def test_resolve_skill_path_handles_relative_and_absolute(
    tmp_path: Path,
) -> None:
    """Relative paths resolve from the root and absolute paths stay inside."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    assert resolve_skill_path(repo, "skills/demo") == skill.resolve()
    assert resolve_skill_path(repo, skill) == skill.resolve()


def test_resolve_skill_path_rejects_invalid_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Empty, outside, missing, and unresolvable paths are invalid input."""
    repo = make_repo(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(InvalidInputError):
        resolve_skill_path(repo, "")
    with pytest.raises(InvalidInputError):
        resolve_skill_path(repo, outside)
    with pytest.raises(InvalidInputError):
        resolve_skill_path(repo, "../outside")
    with pytest.raises(InvalidInputError):
        resolve_skill_path(repo, "skills/missing")

    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == repo / "broken":
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    with pytest.raises(InvalidInputError):
        resolve_skill_path(repo, "broken")


def test_select_workspace_rejects_generic_directories(
    tmp_path: Path,
) -> None:
    """A directory without a contained SKILL.md is not a skill workspace."""
    repo = make_repo(tmp_path)
    generic = repo / "skills" / "generic"
    generic.mkdir(parents=True)
    with pytest.raises(InvalidInputError):
        select_workspace(repo, resolve_skill_path(repo, "skills/generic"))


def test_select_workspace_rejects_a_loose_file(tmp_path: Path) -> None:
    """A file with no skill ancestor does not select a workspace."""
    repo = make_repo(tmp_path)
    loose = repo / "loose.md"
    loose.write_text("# Loose\n", encoding="utf-8")
    with pytest.raises(InvalidInputError):
        select_workspace(repo, loose.resolve())


def test_select_workspace_accepts_directory_and_nested_file(
    tmp_path: Path,
) -> None:
    """A workspace directory and a file inside it select the same workspace."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo, files={"reference/detail.md": "# Detail\n"})
    from_directory = select_workspace(repo, skill.resolve())
    from_file = select_workspace(
        repo, (skill / "reference" / "detail.md").resolve()
    )
    assert from_directory.root == skill.resolve()
    assert from_file.root == skill.resolve()
    assert from_file.entrypoint == (skill / "SKILL.md").resolve()


def test_select_workspace_rejects_a_workspace_outside_the_root(
    tmp_path: Path,
) -> None:
    """A nested effective root cannot pull in an ancestor workspace."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo, files={"reference/a.md": "# A\n"})
    nested_root = skill / "reference"
    selected = (nested_root / "a.md").resolve()
    with pytest.raises(InvalidInputError):
        select_workspace(nested_root.resolve(), selected)


def test_select_workspace_rejects_an_escaping_entrypoint_symlink(
    tmp_path: Path,
) -> None:
    """An entrypoint symlink that leaves its workspace is rejected."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n", encoding="utf-8")
    entrypoint = skill / "SKILL.md"
    entrypoint.unlink()
    entrypoint.symlink_to(outside)
    with pytest.raises(InvalidInputError):
        select_workspace(repo, skill.resolve())


def test_select_workspace_reports_an_unresolvable_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An operating-system entrypoint resolution failure is invalid input."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    entrypoint = skill / "SKILL.md"
    workspace = SkillWorkspace(skill.resolve(), entrypoint, ())
    monkeypatch.setattr(
        transport, "discover_workspace", lambda _path: workspace
    )
    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == entrypoint:
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    with pytest.raises(InvalidInputError):
        select_workspace(repo, skill.resolve())


# ---------------------------------------------------------------------------
# REF inventory containment
# ---------------------------------------------------------------------------


def test_resolve_reference_inventory_prefers_contained_skills(
    tmp_path: Path,
) -> None:
    """A conventional contained skills directory is the inventory."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    assert resolve_reference_inventory(repo) == (repo / "skills").resolve()


def test_resolve_reference_inventory_accepts_a_contained_symlink(
    tmp_path: Path,
) -> None:
    """A skills symlink whose real path stays inside the root is accepted."""
    repo = make_repo(tmp_path)
    (repo / "actual-skills").mkdir()
    (repo / "skills").symlink_to(
        repo / "actual-skills", target_is_directory=True
    )
    assert (
        resolve_reference_inventory(repo) == (repo / "actual-skills").resolve()
    )


def test_resolve_reference_inventory_rejects_an_escaping_symlink(
    tmp_path: Path,
) -> None:
    """A skills symlink that leaves the effective root is not used."""
    repo = make_repo(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (repo / "skills").symlink_to(outside, target_is_directory=True)
    assert resolve_reference_inventory(repo) == repo.resolve()


def test_resolve_reference_inventory_falls_back_to_the_effective_root(
    tmp_path: Path,
) -> None:
    """Absent skills directories fall back to a contained root."""
    repo = make_repo(tmp_path)
    assert resolve_reference_inventory(repo) == repo.resolve()


def test_resolve_reference_inventory_fails_closed_on_resolution_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unresolvable skills directory falls back to the contained root."""
    repo = make_repo(tmp_path)
    candidate = repo / "skills"
    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == candidate:
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    assert resolve_reference_inventory(repo) == repo


# ---------------------------------------------------------------------------
# Document selection
# ---------------------------------------------------------------------------


def test_select_documents_returns_sorted_contained_markdown(
    tmp_path: Path,
) -> None:
    """The selected set is the workspace's nonexcluded Markdown documents."""
    repo = make_repo(tmp_path)
    skill = write_skill(
        repo,
        files={
            "reference/b.md": "# B\n",
            "reference/nested/a.md": "# A\n",
            "templates/skip.md": "# Skip\n",
        },
    )
    workspace = select_workspace(repo, skill.resolve())
    selected = select_documents(workspace)
    names = {path.relative_to(workspace.root).as_posix() for path in selected}
    assert names == {
        "SKILL.md",
        "reference/b.md",
        "reference/nested/a.md",
    }
    assert list(selected) == sorted(selected, key=lambda item: item.as_posix())


def test_select_documents_rejects_empty_and_incomplete_sets(
    tmp_path: Path,
) -> None:
    """Empty, entrypoint-less, and non-file selections fail closed."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    entrypoint = (skill / "SKILL.md").resolve()

    with pytest.raises(SelectionError):
        select_documents(SkillWorkspace(skill.resolve(), entrypoint, ()))

    other = (skill / "other.md").resolve()
    with pytest.raises(SelectionError):
        select_documents(SkillWorkspace(skill.resolve(), entrypoint, (other,)))

    with pytest.raises(SelectionError):
        select_documents(
            SkillWorkspace(
                skill.resolve(),
                entrypoint,
                (entrypoint, (skill / "missing.md").resolve()),
            )
        )


# ---------------------------------------------------------------------------
# Require list and stream encoding
# ---------------------------------------------------------------------------


def test_parse_require_list_resolves_and_deduplicates(
    tmp_path: Path,
) -> None:
    """Resolve skill-relative entries, drop fragments, and deduplicate."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    workspace = select_workspace(repo, skill.resolve())
    detail = (skill / "reference" / "a.md").resolve()
    result = parse_require_list(
        workspace,
        "reference/a.md:reference/a.md#section::",
    )
    assert result == (detail,)
    assert parse_require_list(workspace, None) == ()
    assert parse_require_list(workspace, "") == ()


def test_parse_require_list_rejects_invalid_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Absolute, fragment-only, escaping, and unresolvable entries fail."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    workspace = select_workspace(repo, skill.resolve())
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n", encoding="utf-8")

    with pytest.raises(InvalidInputError):
        parse_require_list(workspace, "#fragment")
    with pytest.raises(InvalidInputError):
        parse_require_list(workspace, str(outside))
    with pytest.raises(InvalidInputError):
        parse_require_list(workspace, "../outside.md")

    original = Path.resolve

    def reject(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self == skill / "broken.md":
            raise OSError("loop")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", reject)
    with pytest.raises(InvalidInputError):
        parse_require_list(workspace, "broken.md")


def test_encode_selected_paths_is_a_complete_nul_stream(
    tmp_path: Path,
) -> None:
    """Every path, including the last, is NUL terminated."""
    first = tmp_path / "a.md"
    second = tmp_path / "b.md"
    payload = encode_selected_paths([first, second])
    assert payload.endswith(b"\x00")
    assert payload.split(b"\x00")[-1] == b""
    assert payload[:-1].split(b"\x00") == [
        str(first).encode(),
        str(second).encode(),
    ]
    with pytest.raises(SelectionError):
        encode_selected_paths([])
    with pytest.raises(SelectionError):
        encode_selected_paths([Path("bad\x00path")])


# ---------------------------------------------------------------------------
# Stream writing and cleanup
# ---------------------------------------------------------------------------


def test_write_selected_paths_replaces_atomically(tmp_path: Path) -> None:
    """A successful write leaves only the requested stream file."""
    output = tmp_path / "out"
    output.mkdir()
    destination = output / "selected.bin"
    written = write_selected_paths(
        [tmp_path / "a.md", tmp_path / "b.md"], destination
    )
    assert written == destination
    assert destination.read_bytes().endswith(b"\x00")
    assert [path.name for path in output.iterdir()] == ["selected.bin"]


def test_write_selected_paths_cleans_up_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed replace removes the temporary file and leaves no output."""
    output = tmp_path / "out"
    output.mkdir()
    destination = output / "selected.bin"

    def reject(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("denied")

    monkeypatch.setattr(transport.os, "replace", reject)
    with pytest.raises(transport.ProducerError):
        write_selected_paths([tmp_path / "a.md"], destination)
    assert list(output.iterdir()) == []


def test_write_selected_paths_reports_missing_parent(
    tmp_path: Path,
) -> None:
    """A missing output directory is a producer error."""
    with pytest.raises(transport.ProducerError):
        write_selected_paths(
            [tmp_path / "a.md"], tmp_path / "missing" / "selected.bin"
        )


# ---------------------------------------------------------------------------
# Adapter orchestration
# ---------------------------------------------------------------------------


def test_run_adapter_emits_selected_paths(tmp_path: Path) -> None:
    """A clean workspace produces a complete stream and no diagnostics."""
    repo = make_repo(tmp_path)
    skill = write_skill(
        repo,
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.md)\n",
    )
    destination = tmp_path / "selected.bin"
    result = run_adapter(repo, "skills/demo", None, destination)
    assert result.diagnostics == ()
    assert result.selection.workspace.root == skill.resolve()
    payload = destination.read_bytes()
    assert payload.endswith(b"\x00")
    decoded = payload[:-1].split(b"\x00")
    assert b"SKILL.md" in b" ".join(decoded)
    assert result.selection.selected_paths == select_documents(
        result.selection.workspace
    )


def test_validate_workspace_uses_the_supplied_selection(
    tmp_path: Path,
) -> None:
    """Rule execution can bind to one already selected workspace."""
    repo = make_repo(tmp_path)
    skill = write_skill(repo)
    workspace = discover_workspace(skill)
    partial = SkillWorkspace(
        workspace.root, workspace.entrypoint, (workspace.entrypoint,)
    )
    broken = skill / "reference" / "broken.md"
    broken.parent.mkdir()
    broken.write_text("[missing](missing.md)\n", encoding="utf-8")

    assert validate_workspace(partial) == ()
    rediscovered = validate_skill_workspace(skill)
    assert "LINK-001" in [item.rule for item in rediscovered]


def test_run_adapter_binds_rules_and_stream_to_one_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The emitted selection and canonical rules share one workspace object."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    seen: dict[str, Any] = {}

    def spy(
        workspace: SkillWorkspace,
        *,
        skills_root: Path | None = None,
        required_details: tuple[Path, ...] = (),
    ) -> tuple[Any, ...]:
        seen["workspace"] = workspace
        seen["skills_root"] = skills_root
        seen["required_details"] = required_details
        return ()

    monkeypatch.setattr(transport, "validate_workspace", spy)
    destination = tmp_path / "selected.bin"
    result = run_adapter(repo, "skills/demo", None, destination)
    assert seen["workspace"] is result.selection.workspace
    assert seen["skills_root"] == (repo / "skills").resolve()
    assert seen["required_details"] == ()


def test_run_adapter_treats_unrouted_documents_as_advisory(
    tmp_path: Path,
) -> None:
    """An unrouted candidate warns but still writes the stream and succeeds."""
    repo = make_repo(tmp_path)
    write_skill(repo, files={"reference/extra.md": "# Extra\n"})
    destination = tmp_path / "selected.bin"
    result = run_adapter(repo, "skills/demo", None, destination)
    assert destination.read_bytes().endswith(b"\x00")
    assert [item.rule for item in result.warnings] == ["ROUTE-001"]


def test_run_adapter_fails_on_canonical_errors_without_writing(
    tmp_path: Path,
) -> None:
    """A canonical error fails before any selected-path stream exists."""
    repo = make_repo(tmp_path)
    write_skill(repo, body="\n1. Apply.\n\n[missing](missing.md)\n")
    destination = tmp_path / "selected.bin"
    with pytest.raises(ValidationFailureError) as captured:
        run_adapter(repo, "skills/demo", None, destination)
    assert [item.rule for item in captured.value.diagnostics] == ["LINK-001"]
    assert not destination.exists()


def test_run_adapter_keeps_ref_targets_inside_the_effective_root(
    tmp_path: Path,
) -> None:
    """An escaping skills symlink is ignored in favor of a contained root."""
    outside_inventory = tmp_path / "outside"
    passive = outside_inventory / "outside-doc"
    passive.mkdir(parents=True)
    passive_metadata = {
        "name": "outside-doc",
        "description": "Use when testing an outside reference",
        "class": "documentation",
        "selection": {"role": "reference", "tags": {"topics": ["docs"]}},
    }
    (passive / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(passive_metadata, sort_keys=False)
        + "---\nReference material.\n",
        encoding="utf-8",
    )
    (passive / "reference").mkdir()
    (passive / "reference" / "details.md").write_text(
        "# Details\n", encoding="utf-8"
    )

    repo = make_repo(tmp_path)
    (repo / "SKILL.md").write_text(
        "---\n"
        + yaml.safe_dump(profile_data("repo"), sort_keys=False)
        + "---\n1. Apply.\n\n"
        "Read `outside-doc -> reference/details.md`.\n",
        encoding="utf-8",
    )
    (repo / "skills").symlink_to(outside_inventory, target_is_directory=True)
    destination = tmp_path / "selected.bin"
    with pytest.raises(ValidationFailureError) as captured:
        run_adapter(repo, ".", None, destination)
    assert [item.rule for item in captured.value.diagnostics] == ["REF-001"]
    assert "does not exist" in captured.value.diagnostics[0].message
    assert not destination.exists()


def test_run_adapter_fails_when_selection_is_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An empty selection cannot produce a stream."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    destination = tmp_path / "selected.bin"
    monkeypatch.setattr(transport, "select_documents", lambda _workspace: ())
    with pytest.raises(SelectionError):
        run_adapter(repo, "skills/demo", None, destination)
    assert not destination.exists()


def test_run_adapter_requires_declared_details(tmp_path: Path) -> None:
    """A require-list entry needs a route witness; a live link satisfies it."""
    repo = make_repo(tmp_path)
    write_skill(repo, files={"reference/detail.md": "# Detail\n"})
    destination = tmp_path / "selected.bin"
    with pytest.raises(ValidationFailureError) as captured:
        run_adapter(repo, "skills/demo", "reference/detail.md", destination)
    assert [item.rule for item in captured.value.diagnostics] == ["ROUTE-001"]
    assert not destination.exists()

    linked = write_skill(
        repo,
        name="linked",
        files={"reference/detail.md": "# Detail\n"},
        body="\n1. Apply.\n\n[detail](reference/detail.md)\n",
    )
    assert linked.is_dir()
    result = run_adapter(
        repo, "skills/linked", "reference/detail.md", destination
    )
    assert result.selection.required_details == (
        (linked / "reference" / "detail.md").resolve(),
    )
    assert destination.read_bytes().endswith(b"\x00")


def test_run_adapter_does_not_prevalidate_an_existing_stream(
    tmp_path: Path,
) -> None:
    """A malformed nonempty stream is a Bun concern; the adapter replaces it."""
    repo = make_repo(tmp_path)
    write_skill(repo)
    destination = tmp_path / "selected.bin"
    destination.write_bytes(b"partial-stream-without-terminator")
    run_adapter(repo, "skills/demo", None, destination)
    payload = destination.read_bytes()
    assert payload.endswith(b"\x00")
    assert b"partial-stream" not in payload
    assert not hasattr(transport, "validate_selected_paths")


def test_transport_is_proposal_independent(tmp_path: Path) -> None:
    """The adapter neither reads proposals nor writes an authored manifest."""
    source = Path(transport.__file__).read_text(encoding="utf-8")
    assert "proposal" not in source.casefold()
    repo = make_repo(tmp_path)
    write_skill(repo)
    output = tmp_path / "out"
    output.mkdir()
    result = run_adapter(repo, "skills/demo", None, output / "selected.bin")
    assert result.selected_paths_file.exists()
    assert [path.name for path in output.iterdir()] == ["selected.bin"]
