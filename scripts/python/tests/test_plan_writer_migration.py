"""Release gates for the plan to plan-writer identity cutover."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "skills"
TARGET = SKILLS / "plan-writer"
SOURCE = SKILLS / "plan"


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _assert_three_stage_collection_contract(workflow: str) -> None:
    """Check distinct ordered class calls and task-specific assignment rules."""
    execution_match = re.search(
        r"(?ms)^## Execution\s*\n(?P<section>.*?)(?=^## [^\n]+|\Z)",
        workflow,
    )
    assert execution_match is not None
    execution = execution_match.group("section")

    calls: list[tuple[tuple[str, ...], int]] = []
    for block in re.finditer(
        r"```(?:bash|sh)\s*\n(.*?)```", execution, re.DOTALL
    ):
        command_block = re.sub(r"\\\s*\n\s*", " ", block.group(1))
        for invocation in re.finditer(
            r"\bcollect-skills\b([^\n]*)", command_block
        ):
            classes = tuple(
                re.findall(
                    r"--class(?:=|\s+)([a-z][\w-]*)", invocation.group(1)
                )
            )
            calls.append((classes, block.start(1) + invocation.start()))

    assert [classes for classes, _ in calls] == [
        ("planning",),
        ("operation",),
        ("documentation",),
    ]

    execution_lowered = " ".join(execution.lower().split())
    for stage in ("planning", "operation", "documentation"):
        assert f"collect {stage} skills once per request" in execution_lowered

    shared_documentation_load = re.search(
        r"\*\*Load shared documentation before authoring\.", execution
    )
    author_tasks = re.search(r"\*\*Author tasks\.", execution)
    assignment = re.search(
        r"\*\*Assign skills after boundary acceptance\.", execution
    )
    assert shared_documentation_load is not None
    assert author_tasks is not None
    assert assignment is not None
    assert (
        calls[-1][1] < shared_documentation_load.start() < author_tasks.start()
    )
    assert author_tasks.start() < assignment.start()

    assert (
        "keep this operation result distinct for later executable assignment"
        in execution_lowered
    )
    assert (
        "keep this documentation result distinct and available for the "
        "pre-authoring "
        "load and later task assignment" in execution_lowered
    )
    assert (
        "the distinct operation and documentation results to the llm only "
        "after "
        "task boundaries are accepted" in execution_lowered
    )
    assert (
        "actively consider whether a documentation profile adds distinct"
        in execution_lowered
    )
    assert "material execution value for that task beyond its context" in (
        execution_lowered
    )
    assert "listed materials" in execution_lowered
    assert "zero documentation assignments is valid" in execution_lowered
    assert "assign no more than two" in execution_lowered
    assert "do not assign pre-authoring documentation loads automatically" in (
        execution_lowered
    )
    assert "do not recollect for each task" in execution_lowered
    workflow_lowered = " ".join(workflow.lower().split())
    assert "without per-task recollection or task-semantic filtering" in (
        workflow_lowered
    )


def test_workspace_move_preserves_the_complete_relative_reference_subtree() -> (
    None
):
    """Verify the plan-writer move preserves its complete reference subtree."""
    expected = {
        "SKILL.md",
        "reference/README.md",
        "reference/boundary-review.md",
        "reference/scripts.md",
        "reference/task-authoring.md",
        "reference/workspace-contract.md",
        "reference/writing-integration.md",
    }
    actual = {
        path.relative_to(TARGET).as_posix()
        for path in TARGET.rglob("*")
        if path.is_file()
    }

    assert actual == expected
    assert TARGET.is_dir() and not TARGET.is_symlink()
    assert not SOURCE.exists()
    assert not SOURCE.is_symlink()


def test_collector_has_one_plan_writer_operation_and_no_plan_identity() -> None:
    """Verify collection exposes plan-writer, not the retired identity."""
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(ROOT / "scripts/python"),
            "collect-skills",
            "--class",
            "operation",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    records = json.loads(result.stdout)
    matches = [
        record for record in records if record.get("name") == "plan-writer"
    ]

    assert len(matches) == 1
    assert matches[0]["class"] == "operation"
    assert Path(matches[0]["path"]).resolve() == (TARGET / "SKILL.md").resolve()
    assert all(record.get("name") != "plan" for record in records)


def test_frontmatter_and_shared_contract_are_cut_over_before_authoring() -> (
    None
):
    """Verify plan-writer metadata and shared contract completed the cutover."""
    workflow = _text("skills/plan-writer/SKILL.md")
    frontmatter = workflow.split("---", 2)[1]

    assert "name: plan-writer" in frontmatter
    assert "class: operation" in frontmatter
    description = (
        "Use when creating a standalone or proposal-linked source-preserving "
        "plan workspace or making ordinary bounded corrections to an existing "
        "plan."
    )
    assert f'description: "{description}"' in frontmatter
    assert (
        "actions: [create source-preserving plan workspace, correct plan "
        "workspace in place]"
    ) in frontmatter
    assert (
        "inputs: [topic or summary, source documents, existing plan workspace, "
        "optional PROPOSAL.md, correction request]"
    ) in frontmatter
    assert (
        "outputs: [authoritative tasks.json, generated tasks.md, "
        "copied-source workspace, corrected plan workspace]"
    ) in frontmatter
    assert (
        "topics: [plan workspace authoring, breakdown-tasks++ planning, "
        "boundary review, in-place correction]"
    ) in frontmatter
    assert (
        "constraints: [source preserving, standalone or proposal-linked, "
        "no audit prerequisite]"
    ) in frontmatter
    assert "name: plan\n" not in frontmatter
    assert "# Plan Writer" in workflow
    assert "standalone or proposal-linked" in workflow
    assert (
        "A plan is standalone when the source set contains no `PROPOSAL.md`"
        in workflow
    )
    assert (
        "Continue only when the proposal records an accepted lifecycle state"
        in workflow
    )
    assert (
        "`tasks.json` as the authoritative, editable plan artifact" in workflow
    )
    assert "generates `tasks.md` from that JSON" in workflow
    assert "boundaryReview" in workflow
    assert "[Boundary review](reference/boundary-review.md)" in workflow
    assert "Load shared documentation before authoring" in workflow
    assert workflow.index("Load shared documentation before authoring") < (
        workflow.index("**Author tasks.**")
    )
    assert "passive, documentation-only, and non-transitive" in workflow
    assert "already-loaded `task-contract` documentation skill" in workflow
    assert "../task-contract/reference/README.md" not in workflow
    assert "proposal-derived" in workflow
    assert "Never modify source documents" in workflow
    assert "init-task-packet" in workflow
    assert "validate-task-structure" in workflow
    assert "--state-file tasks.json" in workflow
    assert "Require the author to select one packet slug" in workflow
    assert "Never derive," in workflow
    assert "normalize, or locally validate it" in workflow


def test_plan_writer_collection_and_assignment_contract() -> None:
    """Verify the updated producer and task-authoring handoff contract."""
    workflow = _text("skills/plan-writer/SKILL.md")
    authoring = _text("skills/plan-writer/reference/task-authoring.md")

    _assert_three_stage_collection_contract(workflow)

    normalized_authoring = " ".join(authoring.split()).lower()
    assert (
        "after task boundaries are accepted, assign skills inline from the "
        "distinct "
        "operation and documentation results" in normalized_authoring
    )
    assert "the passive `task-contract` record provides context only" in (
        normalized_authoring
    )


def test_script_reference_matches_publication_and_validation_contract() -> None:
    """Verify plan-writer script commands match publication and validation."""
    scripts = _text("skills/plan-writer/reference/scripts.md")
    workflow = _text("skills/plan-writer/SKILL.md")

    assert '--output-dir "$PLAN_DIR"' in scripts
    assert 'mv "$PUBLISHED_PATH" "$PLAN_DIR/tasks.json"' in scripts
    assert '--state-file "$PLAN_DIR/tasks.json"' in scripts
    assert '--input "$PLAN_DIR/tasks.json"' in scripts
    assert "$PLAN_DIR/.tasks" not in scripts
    assert "render-task-markdown" in workflow


def test_bounded_correction_is_in_place_with_optional_audit() -> None:
    """Keep initial creation distinct from ordinary in-place correction."""
    workflow = _text("skills/plan-writer/SKILL.md")
    scripts = _text("skills/plan-writer/reference/scripts.md")
    initial, correction = workflow.split(
        "### Ordinary Bounded Correction", maxsplit=1
    )
    correction_scripts = scripts.split(
        "For a bounded plan-owned correction", maxsplit=1
    )[1]

    assert "Initial creation always creates a new plan workspace" in initial
    assert "Create `.plans/<epoch-ms>-<workspace-slug>/`" in initial
    assert "init-task-packet" in initial
    assert "Do not use `--overwrite` for initial publication" in initial

    assert (
        "Require the existing plan-directory path and the correction request."
    ) in correction
    assert (
        "a proposal baseline, an audit report, an audit manifest, and a fresh "
        "re-audit are not preconditions"
    ) in correction
    assert (
        "Use any supplied report or finding extract as context without "
        "treating it as approval."
    ) in correction
    assert "Work in either standalone or proposal-linked mode." in correction
    assert (
        "The only writable files are that `tasks.json` and its `tasks.md`"
    ) in correction
    assert "never modify copied sources or an optional proposal" in correction
    assert (
        "Do not create `draft.json`, invoke `init-task-packet`, or create, "
        "rename, or replace a plan workspace."
    ) in correction
    assert (
        "Validate the revised `tasks.json` with the state-file command from "
        "step 15, omitting `--auto-fix`"
    ) in correction
    assert (
        "Inspect each diff and fix only request-authorized or "
        "finding-authorized violations"
    ) in correction
    assert (
        "rerender from the existing `tasks.json` with `--overwrite`"
        in correction
    )
    assert "output path must be exactly `$PLAN_DIR/tasks.md`" in correction
    assert (
        "copied sources and any proposal baseline remain unchanged"
        in correction
    )
    assert "Recheck only the affected `boundaryReview` entries" in correction
    assert (
        "A targeted `plan-audit` is optional only on an explicit audit request"
        in correction
    )
    assert (
        "it remains read-only and must not apply or self-certify corrections"
        in correction
    )
    assert "fresh independent `plan-audit`" not in correction

    assert '--state-file "$PLAN_DIR/tasks.json"' in correction_scripts
    assert "--auto-fix" not in correction_scripts
    assert "--schema" in correction_scripts
    assert '--input "$PLAN_DIR/tasks.json"' in correction_scripts
    assert '--output "$PLAN_DIR/tasks.md"' in correction_scripts
    assert "--overwrite" in correction_scripts
    assert (
        "A proposal baseline, an audit report, an audit manifest, and a fresh "
        "re-audit are not correction preconditions"
    ) in " ".join(correction_scripts.split())
    assert (
        "A targeted `plan-audit` is optional only when the caller requests it"
    ) in " ".join(correction_scripts.split())
    assert "neither mode requires a proposal baseline" in (
        " ".join(correction_scripts.split())
    )


def test_documented_state_file_validator_form_executes(tmp_path: Path) -> None:
    """Verify the documented state-file validator command succeeds."""
    packet = {
        "summary": "validator command fixture",
        "slug": "validator-command-fixture",
        "tasks": [
            {
                "taskId": "validator-command",
                "purpose": "Validate one task packet.",
                "context": (
                    "This fixture provides enough concrete context to satisfy "
                    "the shared task schema while exercising the documented "
                    "plan-writer "
                    "validator command without mutating repository files. "
                )
                * 2,
                "filesToRead": [],
                "filesToWrite": [],
                "skills": ["generic-analysis"],
                "executionInstructions": [
                    {"step": 1, "action": "Validate the packet."}
                ],
                "verification": ["The documented validator command succeeds."],
                "expectedOutput": "One validated task packet.",
                "verificationCoverage": {
                    "observable": ["The validator exits successfully."]
                },
                "dependencies": [],
                "antiPatternSignals": ["none"],
                "purposeOutputAlignment": {
                    "status": "aligned",
                    "evidence": "The validated packet is the requested result.",
                },
            }
        ],
        "boundaryReview": {
            "requestResultInventory": {
                "validated-packet": {
                    "result": "One validated task packet.",
                    "kind": "immediate",
                    "disposition": "represented-by-task",
                }
            },
            "taskReviews": {
                "validator-command": {
                    "immediateResult": "One validated task packet.",
                    "predecessorOutputs": [],
                    "preAssignmentDisposition": "single-result",
                    "acceptanceDisposition": "accepted",
                }
            },
            "warningDispositions": {},
        },
    }
    state_file = tmp_path / "tasks.json"
    state_file.write_text(json.dumps(packet), encoding="utf-8")

    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(ROOT / "scripts/python"),
            "validate-task-structure",
            "--state-file",
            str(state_file),
            "--schema",
            str(ROOT / "skills/breakdown-tasks/schema/task-packet.schema.json"),
            "--auto-fix",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_active_callers_lifecycle_mappings_and_fixtures_use_new_identity() -> (
    None
):
    """Verify callers, lifecycle references, and fixtures use plan-writer."""
    automation_command = _text("commands/leeroy-jenkins.md")
    assert "Load the `plan-writer` skill and create a new plan workspace" in (
        automation_command
    )
    assert "Stop after proposal creation unless" in automation_command
    assert "Initial automation consent is not proposal acceptance" in (
        automation_command
    )
    assert "recorded decision authority" in automation_command
    assert "For findings with plan-writer-owned remediation" in (
        automation_command
    )
    assert (
        "After each correction, perform a mandatory fresh read-only "
        "`plan-audit`" in automation_command
    )
    planner = " ".join(_text("agents/planner.md").split())
    assert (
        "`plan-writer` - Create source-preserving breakdown-tasks++ plan "
        "workspaces in standalone or proposal-linked mode, and make ordinary "
        "bounded in-place corrections to an existing plan."
    ) in planner
    assert (
        "`tasks.json` stays authoritative and `tasks.md` is generated from it."
    ) in planner
    assert (
        "to make only bounded corrections in the same existing plan workspace"
        in planner
    )
    assert (
        "Run `plan-audit` only when the caller explicitly requests a targeted "
        "review"
    ) in planner
    assert "not required for publication or for ordinary correction" in planner
    assert (
        "A follow-up audit is optional and occurs only on a new explicit "
        "request."
    ) in planner
    assert "Require a fresh independent `plan-audit`" not in planner
    index = _text("skills/README.md")
    assert (
        "[`plan-writer`][plan-writing] — create source-preserving plan "
        "workspaces with authoritative tasks.json and generated tasks.md."
    ) in index
    assert "[plan-writing]: ./plan-writer/SKILL.md" in index
    assert "supports: [breakdown-tasks, plan-writer]" in _text(
        "skills/task-contract/SKILL.md"
    )

    lifecycle_files = (
        "skills/planning-pipeline-architecture/SKILL.md",
        "skills/planning-pipeline-architecture/reference/plan-only.md",
        "skills/planning-pipeline-architecture/reference/analysis-to-plan.md",
        "skills/planning-pipeline-architecture/reference/proposal-to-plan.md",
        "skills/planning-pipeline-architecture/reference/analysis-to-proposal-to-plan.md",
        "skills/planning-pipeline-architecture/reference/proposal-derived-audit-lifecycle.md",
    )
    for relative in lifecycle_files:
        text = _text(relative)
        assert "plan-writer" in text
        assert "`plan`" not in text

    for relative in (
        "scripts/python/test-data/semantic-selection-cases.json",
        "scripts/python/test-data/task-contract-selection-cases.json",
    ):
        data = json.loads(_text(relative))
        inventory = data["inventory"]
        assert any(
            item["name"] == "plan-writer"
            and item["path"] == "skills/plan-writer/SKILL.md"
            for item in inventory
        )
        assert all(item["name"] != "plan" for item in inventory)


def test_migrated_reference_map_resolves_current_contracts() -> None:
    """Verify the migrated reference map resolves every current contract."""
    reference = TARGET / "reference"
    index = (reference / "README.md").read_text(encoding="utf-8")
    for relative in (
        "workspace-contract.md",
        "task-authoring.md",
        "boundary-review.md",
        "writing-integration.md",
        "scripts.md",
    ):
        assert f"](./{relative})" in index
        assert (reference / relative).resolve().is_file()
    assert "Load the `task-contract` documentation skill" in index
