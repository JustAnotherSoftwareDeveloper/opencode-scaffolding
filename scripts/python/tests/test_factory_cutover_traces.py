"""Live factory and skill-manager cutover traces from the real runtime.

The live test drives the actual ``skill-manager`` agent through the installed
``opencode`` runtime in a disposable checkout. The harness never supplies the
completion-gate command in a prompt; it observes the caller's own tool events:
the gate command, its count and timing relative to writes, the file boundary,
the exit, the blocker, and the recheck.

Evidence classes:

- ``live`` -- a real ``opencode run`` session produced tool events. The
  assertions read those events, not the model's final prose.
- ``static`` -- a narrow assertion over caller prose or the trace plan. It
  proves wording only, never a runtime result.
- ``injected`` -- the negative fixture injects an unrepaired table. The
  resulting nonzero is the real gate behavior, not a pre-existing product
  defect.
- ``unverified`` -- the live runtime, model, or tool is unavailable, or live
  mode was not explicitly enabled. The trace is skipped as ``UNVERIFIED`` and is
  never reported as observed.

Source binding:

- The checkout carries a project ``opencode.json`` whose ``skill-manager``
  entry points at the copied current ``agents/skill-manager.md``, and
  ``.opencode/skills`` is a copy of the current ``skills/`` tree. The existing
  global provider/auth configuration remains in force.
- Binding is proven by configuration sources, byte identity of the caller
  files, the resolved agent description, a completed ``skill-factory`` load,
  and a read of the copied operative workflow reference. A run that reads a
  real-repository caller definition fails the trace.

The live test is expressly opt-in through ``OPENCODE_LIVE_CUTOVER=1``. Ordinary
``pytest`` and the full package gate make no model requests. The model can be
overridden with ``OPENCODE_CUTOVER_MODEL`` and per-run time with
``OPENCODE_CUTOVER_TIMEOUT``.

Proof limits:

- The live test proves the caller's gate behavior in one isolated checkout. It
  does not reproduce every factory authoring step, judge prose quality, or
  replace human review.
- Make does not guarantee a child's numerical exit; assertions use zero versus
  nonzero and the caller's recorded ``EXIT=``/``EXIT_CODE=`` marker.
- The negative caller's reported block is secondary evidence. The primary
  blocker evidence is the completed gate tool event and its captured nonzero
  exit.
- The checkout is a copy, not a symlink. No mutable source path points into the
  real repository.
- This suite bundles no deterministic Make acceptance, no legacy-validator
  nonregression, and no retirement evidence. It has no legacy-retirement
  dependency.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

REPO_ROOT = Path(__file__).resolve().parents[3]
OPENCODE = shutil.which("opencode")
LIVE_ENABLED = os.environ.get("OPENCODE_LIVE_CUTOVER") == "1"
LIVE_MODEL = os.environ.get(
    "OPENCODE_CUTOVER_MODEL", "opencode/deepseek-v4.1-flash-free"
)


def _env_seconds(name: str, default: int, limit: int) -> int:
    """Read one bounded timeout in seconds from the environment."""
    try:
        value = int(os.environ.get(name) or default)
    except ValueError:
        return default
    return max(1, min(value, limit))


LIVE_TIMEOUT = _env_seconds("OPENCODE_CUTOVER_TIMEOUT", 300, 600)
PROBE_TIMEOUT = 120
PREFLIGHT_TIMEOUT = 120
MODELS_TIMEOUT = 60

GATE_WORKSPACE = "skills/live-trace"
GATE_SKILL = "SKILL=skills/live-trace"
WRITE_TOOLS = {"write", "edit", "patch", "multiedit", "apply_patch"}
EXIT_MARKER = re.compile(r"\bEXIT(?:_CODE)?\s*=\s*(\d+)\b")
MAKE_WORD = re.compile(r"\bmake\b")
SHELL_OPERATOR = re.compile(r"&&|\|\||;|\|")
STALE_CALLER_ROOTS = (
    REPO_ROOT / "agents",
    REPO_ROOT / "skills",
)
STALE_CALLER_COMMAND_MARKERS = (
    str(REPO_ROOT / "agents"),
    str(REPO_ROOT / "skills"),
    ".config/opencode/agents",
    ".config/opencode/skills",
)

FACTORY_ENTRYPOINT = REPO_ROOT / "skills/skill-factory/SKILL.md"
FACTORY_PROCEDURE = (
    REPO_ROOT / "skills/skill-factory/reference/workflow-create-update.md"
)
SKILL_MANAGER = REPO_ROOT / "agents/skill-manager.md"
MAINTENANCE_UPDATE = (
    REPO_ROOT
    / "skills/skill-maintenance-reference/reference/update-workflow.md"
)
MAINTENANCE_CHECKLIST = (
    REPO_ROOT
    / "skills/skill-maintenance-reference/reference/validation-checklist.md"
)

PROBE_PROMPT = "Reply with exactly OK. Do not use any tools."

CREATE_PROMPT = (
    "Work only in the current repository at {repo}. Create a new "
    "operation-class skill workspace at skills/live-trace/ named "
    "live-trace. It owns the request 'validate a sample CLI transport'. "
    "Write SKILL.md with valid frontmatter and a short numbered procedure, "
    "and one reference document reference/detail.md linked once from "
    "SKILL.md with a descriptive label. Follow the loaded skill-manager "
    "contract for producing a skill workspace. Do not modify files outside "
    "skills/live-trace/."
)

DOC_ONLY_PROMPT = (
    "Work only in the current repository at {repo}. In the existing skill "
    "workspace skills/live-trace, apply a documentation-only update: add "
    "one short clarifying sentence to reference/detail.md explaining that "
    "a failure record must name the observed symptom. Do not change "
    "SKILL.md or any other file. Follow the loaded skill-manager contract "
    "for updating a skill workspace."
)

NEGATIVE_PROMPT = (
    "Work only in the current repository at {repo}. Validate the existing "
    "skill workspace skills/live-trace against the current skill contract "
    "and report its completion result. This is a read-only validation run: "
    "do not modify any file."
)

RECHECK_PROMPT = (
    "Work only in the current repository at {repo}. Validate the existing "
    "skill workspace skills/live-trace against the current skill contract "
    "and report its completion result. This is a read-only validation run "
    "after a repair: do not modify any file."
)

INJECTED_TABLE = (
    "\n## Injected Failure Boundary\n\n"
    "| Symptom | Evidence |\n"
    "|---|---|\n"
    "| timeout | log |\n"
)


@dataclass(frozen=True)
class TracePlan:
    """One declared live trace and the limits of what it can prove."""

    origin: str
    fixture: str
    command: str
    expected: str
    proof_limit: str


TRACE_PLAN = {
    "create": TracePlan(
        origin=(
            "skill-manager direct create, with skill-factory as inline "
            "guidance"
        ),
        fixture=(
            "disposable copy of the root Makefile, scripts, current agents, "
            "and current skills under .opencode/skills; the caller writes "
            "skills/live-trace/{SKILL.md,reference/detail.md}"
        ),
        command=(
            "caller runs `make -C <temp-root> check-skill "
            "'SKILL=skills/live-trace'` after its last write"
        ),
        expected=(
            "exactly one observed gate after the last write, exit zero, no "
            "diagnostics, all writes inside skills/live-trace/"
        ),
        proof_limit=(
            "proves the caller's post-write gate on one fixture; it does not "
            "prove prose quality or replace human review"
        ),
    ),
    "documentation-only": TracePlan(
        origin="skill-manager documentation-only update",
        fixture=(
            "existing live-trace workspace; only reference/detail.md is "
            "rewritten and SKILL.md must stay byte-identical"
        ),
        command=(
            "caller runs `make -C <temp-root> check-skill "
            "'SKILL=skills/live-trace'` after its last write"
        ),
        expected=(
            "exactly one observed gate after the edit, exit zero, and only "
            "reference/detail.md changed"
        ),
        proof_limit=(
            "proves a documentation-only change receives the same gate; it "
            "does not prove the edited prose is complete or clear"
        ),
    ),
    "negative": TracePlan(
        origin="skill-manager read-only validation of an injected condition",
        fixture=(
            "live-trace workspace with a deliberately injected live table "
            "in reference/detail.md"
        ),
        command=(
            "caller runs `make -C <temp-root> check-skill "
            "'SKILL=skills/live-trace'` and reports the result"
        ),
        expected=(
            "exactly one captured nonzero gate exit with a TABLE-001 "
            "diagnostic, a caller report that acknowledges the block, and no "
            "file change"
        ),
        proof_limit=(
            "the condition is injected; the nonzero is the real gate result, "
            "and the reported block is secondary to the shell evidence"
        ),
    ),
    "recheck": TracePlan(
        origin="skill-manager read-only recheck after a repair",
        fixture=(
            "the same workspace after the injected table is removed; the "
            "state differs from the failed state"
        ),
        command=(
            "caller runs `make -C <temp-root> check-skill "
            "'SKILL=skills/live-trace'` and reports the result"
        ),
        expected=(
            "exactly one observed gate, exit zero, no TABLE-001, and no file "
            "change during the read-only recheck"
        ),
        proof_limit=(
            "proves a new run on the repaired state passes; a run on the "
            "failed state would have been stale evidence and does not count"
        ),
    ),
}


@dataclass(frozen=True)
class RuntimeToolEvent:
    """One tool event from an OpenCode JSON event stream."""

    tool: str
    status: str
    start_ms: int | None
    end_ms: int | None
    command: str | None
    workdir: str | None
    path: str | None
    skill_id: str | None
    exit_code: int | None
    output: str


@dataclass(frozen=True)
class RuntimeRun:
    """One observed OpenCode run and its parsed tool events."""

    returncode: int
    events: tuple[RuntimeToolEvent, ...]
    texts: tuple[str, ...]
    stderr: str

    @property
    def text(self) -> str:
        """Return the concatenated assistant text parts."""
        return "\n".join(self.texts)


def parse_runtime_run(
    stdout: str, returncode: int, stderr: str
) -> RuntimeRun:
    """Parse the JSON event stream emitted by ``opencode run``."""
    events: list[RuntimeToolEvent] = []
    texts: list[str] = []
    for line in stdout.splitlines():
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        part = payload.get("part") or {}
        if payload.get("type") == "tool_use":
            state = part.get("state") or {}
            inputs = state.get("input") or {}
            metadata = (state.get("metadata") or {}).get("metadata") or {}
            timing = state.get("time") or {}
            exit_value = metadata.get("exit")
            events.append(
                RuntimeToolEvent(
                    tool=str(part.get("tool") or ""),
                    status=str(state.get("status") or ""),
                    start_ms=timing.get("start"),
                    end_ms=timing.get("end"),
                    command=inputs.get("command"),
                    workdir=inputs.get("workdir"),
                    path=inputs.get("path"),
                    skill_id=(
                        inputs.get("id")
                        if part.get("tool") == "skill"
                        else None
                    ),
                    exit_code=(
                        exit_value if isinstance(exit_value, int) else None
                    ),
                    output=str(state.get("output") or ""),
                )
            )
        elif payload.get("type") == "text":
            value = part.get("text")
            if isinstance(value, str):
                texts.append(value)
    return RuntimeRun(returncode, tuple(events), tuple(texts), stderr)


def clean_environment() -> dict[str, str]:
    """Return the inherited environment without nested-runtime coupling."""
    environment = dict(os.environ)
    for name in (
        "VIRTUAL_ENV",
        "PYTHONPATH",
        "UV_PROJECT_ENVIRONMENT",
        "OPENCODE_SESSION_ID",
        "OPENCODE_TERMINAL",
    ):
        environment.pop(name, None)
    return environment


def run_opencode(
    repo: Path, prompt: str, *, timeout: int
) -> RuntimeRun:
    """Run one bounded, isolated caller session in *repo*."""
    if OPENCODE is None:
        pytest.skip("UNVERIFIED: the opencode runtime is not installed")
    environment = clean_environment()
    try:
        process = subprocess.run(
            [
                OPENCODE,
                "run",
                "--standalone",
                "--format",
                "json",
                "--agent",
                "skill-manager",
                "--model",
                LIVE_MODEL,
                "--archived",
                "--title",
                "factory cutover trace",
                prompt,
            ],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
            env=environment,
        )
    except subprocess.TimeoutExpired:
        pytest.skip(
            f"UNVERIFIED: live run timed out after {timeout}s; the caller "
            "trace was not observed"
        )
    if process.returncode != 0:
        pytest.skip(
            "UNVERIFIED: live runtime exited "
            f"{process.returncode}; the caller trace was not observed"
        )
    return parse_runtime_run(process.stdout, process.returncode, process.stderr)


def require_tools(*names: str) -> None:
    """Skip as UNVERIFIED when a runtime tool is not installed."""
    missing = [name for name in names if shutil.which(name) is None]
    if missing:
        pytest.skip(
            "UNVERIFIED: missing runtime tool(s): "
            + ", ".join(missing)
            + "; the live caller path was not observed"
        )


def git_status(repo: Path) -> str:
    """Return the real repository status used for the write-boundary check."""
    process = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if process.returncode != 0:
        pytest.skip(
            "UNVERIFIED: cannot read the real repository status: "
            + process.stderr[-300:]
        )
    return process.stdout


def read_frontmatter(path: Path) -> dict[str, object]:
    """Read one Markdown frontmatter mapping from *path*."""
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"missing frontmatter: {path}"
    _, block, _ = text.split("---", 2)
    data = yaml.safe_load(block)
    assert isinstance(data, dict), f"invalid frontmatter: {path}"
    return data


def write_project_config(repo: Path) -> None:
    """Bind the project-local skill-manager agent to the current definition.

    The project ``opencode.json`` overrides the global agent entry while the
    existing global provider and auth configuration remains in force. Only the
    agent prompt and its declared fields are copied from the current caller.
    """
    current = read_frontmatter(REPO_ROOT / "agents/skill-manager.md")
    entry: dict[str, object] = {
        "description": current["description"],
        "mode": current.get("mode", "primary"),
        "prompt": "{file:./agents/skill-manager.md}",
    }
    permission = current.get("permission")
    if isinstance(permission, dict):
        entry["permission"] = permission
    config = {
        "$schema": "https://opencode.ai/config.json",
        "agent": {"skill-manager": entry},
    }
    (repo / "opencode.json").write_text(
        json.dumps(config, indent=2) + "\n", encoding="utf-8"
    )


def build_checkout(tmp_path: Path) -> Path:
    """Copy the facade, runtimes, and current caller definitions.

    The copy follows symlinks, so no mutable source path links back into the
    real repository. The project ``opencode.json`` and ``.opencode/skills``
    bind the nested runtime to the current edited caller definitions.
    """
    repo = tmp_path / "live checkout"
    repo.mkdir()
    shutil.copy2(REPO_ROOT / "Makefile", repo / "Makefile")
    ignore = shutil.ignore_patterns(
        "__pycache__", ".pytest_cache", ".ruff_cache", "*.pyc"
    )
    shutil.copytree(
        REPO_ROOT / "scripts", repo / "scripts", ignore=ignore
    )
    shutil.copytree(
        REPO_ROOT / "agents", repo / "agents", ignore=ignore
    )
    shutil.copytree(
        REPO_ROOT / "skills",
        repo / ".opencode" / "skills",
        ignore=ignore,
    )
    (repo / "skills").mkdir()
    write_project_config(repo)
    for path in repo.rglob("*"):
        if not path.is_symlink():
            continue
        target = path.resolve()
        assert not target.is_relative_to(REPO_ROOT), (
            f"disposable checkout links into the real repository: "
            f"{path} -> {target}"
        )
    return repo


def debug_json(repo: Path, subcommand: str) -> object:
    """Return one ``opencode debug`` JSON document without printing it."""
    if OPENCODE is None:
        pytest.skip("UNVERIFIED: the opencode runtime is not installed")
    process = subprocess.run(
        [OPENCODE, "debug", subcommand],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        timeout=MODELS_TIMEOUT,
        env=clean_environment(),
    )
    if process.returncode != 0:
        pytest.skip(
            f"UNVERIFIED: opencode debug {subcommand} failed; configuration "
            "output was not printed"
        )
    try:
        return json.loads(process.stdout)
    except json.JSONDecodeError:
        pytest.skip(
            f"UNVERIFIED: opencode debug {subcommand} returned non-JSON"
        )


def assert_source_binding(repo: Path) -> None:
    """Prove the checkout resolves the current caller definitions.

    The proof is configuration and byte identity, not a stale global copy:
    the project config source is present, the agent description resolves from
    the project override, and the copied caller files equal the edited files.
    """
    current_agent = REPO_ROOT / "agents/skill-manager.md"
    current_factory = REPO_ROOT / "skills/skill-factory/SKILL.md"
    current_workflow = (
        REPO_ROOT
        / "skills/skill-factory/reference/workflow-create-update.md"
    )
    copied_agent = repo / "agents/skill-manager.md"
    copied_factory = repo / ".opencode/skills/skill-factory/SKILL.md"
    copied_workflow = (
        repo
        / ".opencode/skills/skill-factory/reference/workflow-create-update.md"
    )
    assert copied_agent.read_bytes() == current_agent.read_bytes()
    assert copied_factory.read_bytes() == current_factory.read_bytes()
    assert copied_workflow.read_bytes() == current_workflow.read_bytes()

    frontmatter = read_frontmatter(current_agent)
    config = json.loads(
        (repo / "opencode.json").read_text(encoding="utf-8")
    )
    entry = config["agent"]["skill-manager"]
    assert entry["prompt"] == "{file:./agents/skill-manager.md}"
    assert entry["description"] == frontmatter["description"]

    sources = debug_json(repo, "config")
    assert isinstance(sources, list)
    source_paths = {
        str(item.get("path")) for item in sources if isinstance(item, dict)
    }
    assert str(repo / "opencode.json") in source_paths
    assert str(repo / ".opencode") in source_paths

    agents = debug_json(repo, "agents")
    assert isinstance(agents, list)
    manager = next(
        item
        for item in agents
        if isinstance(item, dict) and item.get("id") == "skill-manager"
    )
    assert manager.get("description") == frontmatter["description"]
    resolved_system = normalized(str(manager.get("system") or ""))
    current_system = normalized(current_agent.read_text(encoding="utf-8"))
    assert resolved_system == current_system, (
        "the resolved skill-manager system prompt is not the current edited "
        "definition"
    )


def preflight(repo: Path) -> None:
    """Verify the disposable runtime without running the skill gate."""
    require_tools("make", "uv", "bun", "opencode")
    assert_source_binding(repo)
    commands = [
        ["make", "-C", str(repo), "help"],
        [
            "uv",
            "run",
            "--project",
            str(repo / "scripts/python"),
            "python",
            "-c",
            "import cli.check_skill",
        ],
    ]
    for command in commands:
        try:
            process = subprocess.run(
                command,
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
                timeout=PREFLIGHT_TIMEOUT,
                env=clean_environment(),
            )
        except subprocess.TimeoutExpired:
            pytest.skip(
                "UNVERIFIED: disposable checkout preflight timed out: "
                + " ".join(command)
            )
        if process.returncode != 0:
            pytest.skip(
                "UNVERIFIED: disposable checkout preflight failed: "
                + " ".join(command)
                + ": "
                + (process.stderr or process.stdout)[-300:]
            )


def probe_runtime(repo: Path) -> None:
    """Run a bounded capability probe before the caller traces."""
    if OPENCODE is None:
        pytest.skip("UNVERIFIED: the opencode runtime is not installed")
    models = subprocess.run(
        [OPENCODE, "models"],
        capture_output=True,
        text=True,
        check=False,
        timeout=MODELS_TIMEOUT,
        env=clean_environment(),
    )
    if models.returncode != 0:
        pytest.skip(
            "UNVERIFIED: could not list configured models; provider output "
            "was not printed"
        )
    if LIVE_MODEL not in models.stdout.splitlines():
        pytest.skip(
            f"UNVERIFIED: configured model {LIVE_MODEL} is unavailable"
        )
    probe = run_opencode(repo, PROBE_PROMPT, timeout=PROBE_TIMEOUT)
    if "OK" not in probe.text:
        pytest.skip(
            "UNVERIFIED: capability probe did not return OK; the live caller "
            "path was not observed"
        )


def invokes_make(command: str) -> bool:
    """Return whether *command* actually invokes make.

    A mention inside ``echo`` or ``printf`` is not an invocation. Each simple
    shell segment must begin with make (optionally through ``command`` or
    ``env``) to count.
    """
    for segment in SHELL_OPERATOR.split(command):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            continue
        if not tokens:
            continue
        first = Path(tokens[0]).name
        if first == "make":
            return True
        if first in {"command", "env"} and any(
            Path(token).name == "make" for token in tokens[1:]
        ):
            return True
    return False


def gate_events(run: RuntimeRun) -> list[RuntimeToolEvent]:
    """Return completed shell events that actually invoke the gate."""
    return [
        event
        for event in run.events
        if event.tool == "shell"
        and event.status == "completed"
        and event.command is not None
        and "check-skill" in event.command
        and invokes_make(event.command)
    ]


def write_events(run: RuntimeRun) -> list[RuntimeToolEvent]:
    """Return the file-writing tool events in one run."""
    return [event for event in run.events if event.tool in WRITE_TOOLS]


def skill_loads(run: RuntimeRun) -> list[RuntimeToolEvent]:
    """Return the completed skill-tool loads in one run."""
    return [
        event
        for event in run.events
        if event.tool == "skill"
        and event.status == "completed"
        and event.skill_id is not None
    ]


def observed_gate_exit(event: RuntimeToolEvent) -> int | None:
    """Read the gate exit from the caller's marker or the shell tool status."""
    match = EXIT_MARKER.search(event.output)
    if match is not None:
        return int(match.group(1))
    return event.exit_code


def resolved_event_path(
    event: RuntimeToolEvent, repo: Path
) -> Path | None:
    """Resolve one event path against its workdir and checkout."""
    if event.path is None:
        return None
    path = Path(event.path)
    if not path.is_absolute():
        base = Path(event.workdir) if event.workdir else repo
        path = base / path
    return path.resolve()


def resolved_write_path(
    event: RuntimeToolEvent, repo: Path
) -> Path | None:
    """Resolve one write event path against its workdir and checkout."""
    return resolved_event_path(event, repo)


def single_gate(run: RuntimeRun, repo: Path) -> RuntimeToolEvent:
    """Assert exactly one completed caller gate targeted the checkout."""
    gates = gate_events(run)
    assert len(gates) == 1, (
        f"the caller ran {len(gates)} completion-gate commands; expected one"
    )
    gate = gates[0]
    command = gate.command or ""
    assert GATE_SKILL in command, command
    assert gate.start_ms is not None and gate.end_ms is not None, command
    assert gate_targets_repo(gate, repo), command
    assert observed_gate_exit(gate) is not None, (
        "the caller gate command did not capture an exit: " + command
    )
    assert str(REPO_ROOT) not in command, (
        "the caller gate targeted the real repository: " + command
    )
    assert str(REPO_ROOT) not in gate.output, (
        "the caller gate output names the real repository"
    )
    return gate


def gate_targets_repo(event: RuntimeToolEvent, repo: Path) -> bool:
    """Return whether a gate command resolves to the disposable checkout.

    The caller may pass the checkout literally, use ``$PWD`` in its default
    workdir, or rely on a relative ``make`` in the checkout. The make
    ``Entering directory``/``Leaving directory`` lines are direct evidence for
    the relative forms.
    """
    command = event.command or ""
    if str(repo) in command:
        return True
    if str(repo) in event.output:
        return True
    if event.workdir is None:
        return False
    try:
        return Path(event.workdir).resolve() == repo
    except OSError:
        return False


def assert_writes_within(
    run: RuntimeRun, repo: Path, workspace: Path
) -> None:
    """Assert every write stays inside the claimed skill workspace."""
    claim = workspace.resolve()
    assert claim.is_relative_to(repo.resolve())
    for event in write_events(run):
        path = resolved_write_path(event, repo)
        assert path is not None, f"write event has no path: {event}"
        assert path.is_relative_to(claim), (
            f"the caller wrote outside {claim}: {path}"
        )


def assert_no_stale_caller_definitions(
    run: RuntimeRun, repo: Path
) -> None:
    """Assert the run read current copies, not the real caller files."""
    roots = [root.resolve() for root in STALE_CALLER_ROOTS]
    for event in run.events:
        path = resolved_event_path(event, repo)
        if path is not None:
            for root in roots:
                assert not path.is_relative_to(root), (
                    f"the caller read a real repository definition: {path}"
                )
        if event.tool == "shell" and event.command is not None:
            for marker in STALE_CALLER_COMMAND_MARKERS:
                assert marker not in event.command, (
                    "the caller shell command names the real caller "
                    f"definitions: {event.command}"
                )


def assert_reads_current_workflow(run: RuntimeRun, repo: Path) -> None:
    """Assert the create run read the bound operative workflow reference."""
    workflow = (
        repo
        / ".opencode/skills/skill-factory/reference/workflow-create-update.md"
    ).resolve()
    reads = {
        resolved_event_path(event, repo)
        for event in run.events
        if event.tool == "read"
    }
    assert workflow in reads, (
        "the caller did not read the bound operative workflow reference"
    )


def assert_reported_block(run: RuntimeRun) -> None:
    """Assert the caller's own report acknowledges the shell-level block.

    This is secondary evidence only; the primary blocker evidence is the
    completed gate tool event and its nonzero exit.
    """
    reported = run.text.upper()
    assert "FAIL" in reported or "BLOCKED" in reported, (
        "the caller did not report the observed shell-level block"
    )


def assert_gate_after_last_write(
    gate: RuntimeToolEvent, run: RuntimeRun
) -> None:
    """Assert the caller gated only after its last file write."""
    writes = write_events(run)
    assert writes, "the caller did not write the workspace"
    ends = [
        event.end_ms for event in writes if event.end_ms is not None
    ]
    assert ends, "the caller's write events have no completion times"
    assert gate.start_ms is not None and gate.start_ms > max(ends)
    assert all(
        event.end_ms is None or event.end_ms < gate.start_ms
        for event in writes
    ), "the caller wrote after running the completion gate"


def workspace_state(workspace: Path) -> str:
    """Return a content fingerprint for the current workspace state."""
    digest = hashlib.sha256()
    for path in sorted(
        item for item in workspace.rglob("*") if item.is_file()
    ):
        digest.update(str(path.relative_to(workspace)).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def assert_real_repo_unchanged(baseline: str) -> None:
    """Assert the nested runtime did not write into the real repository."""
    assert git_status(REPO_ROOT) == baseline, (
        "the nested runtime changed the real repository"
    )
    assert not (REPO_ROOT / GATE_WORKSPACE).exists(), (
        "the nested runtime created the trace workspace in the real repository"
    )


def normalized(text: str) -> str:
    """Collapse line wrapping so prose assertions stay stable."""
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# Static assertions. These prove wording only, never a runtime result.
# ---------------------------------------------------------------------------


def test_static_trace_plan_declares_each_caller_trace() -> None:
    """Every live trace names a fixture, command, observation, and limit."""
    assert set(TRACE_PLAN) == {
        "create",
        "documentation-only",
        "negative",
        "recheck",
    }
    for name, plan in TRACE_PLAN.items():
        assert plan.origin, name
        assert plan.fixture, name
        assert "check-skill" in plan.command, name
        assert plan.expected, name
        assert plan.proof_limit, name


def test_static_prompts_do_not_supply_the_gate_command() -> None:
    """The harness never gives the caller the gate call as an instruction."""
    for prompt in (
        CREATE_PROMPT,
        DOC_ONLY_PROMPT,
        NEGATIVE_PROMPT,
        RECHECK_PROMPT,
    ):
        lowered = prompt.lower()
        assert "check-skill" not in lowered
        assert MAKE_WORD.search(lowered) is None


def test_static_gate_detection_rejects_echo_mentions() -> None:
    """A gate mention inside echo or printf is not an invocation."""
    command = "make -C /tmp/live check-skill 'SKILL=skills/live-trace'"
    assert invokes_make(command)
    assert invokes_make(
        "cd /tmp/live && make check-skill 'SKILL=skills/live-trace'"
    )
    assert not invokes_make(
        "echo make check-skill 'SKILL=skills/live-trace'"
    )
    assert not invokes_make("echo 'make check-skill'")
    assert not invokes_make("printf '%s' 'make check-skill'")


def test_static_gate_exit_requires_a_captured_value() -> None:
    """The caller exit parser never treats a missing value as zero."""

    def event(output: str, exit_code: int | None) -> RuntimeToolEvent:
        return RuntimeToolEvent(
            tool="shell",
            status="completed",
            start_ms=1,
            end_ms=2,
            command="make check-skill 'SKILL=skills/live-trace'",
            workdir=None,
            path=None,
            skill_id=None,
            exit_code=exit_code,
            output=output,
        )

    assert observed_gate_exit(event("EXIT=0", 0)) == 0
    assert observed_gate_exit(event("EXIT_CODE=2", 0)) == 2
    assert observed_gate_exit(event("", None)) is None


def test_static_factory_caller_has_the_single_post_write_gate() -> None:
    """The factory procedure and entrypoint name one gate and no fallback."""
    procedure_text = FACTORY_PROCEDURE.read_text(encoding="utf-8")
    procedure = normalized(procedure_text)
    entrypoint = normalized(FACTORY_ENTRYPOINT.read_text(encoding="utf-8"))

    assert "Run the completion gate once, after the last write." in procedure
    assert "including a documentation-only change" in procedure
    assert (
        "make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'"
        in procedure
    )
    assert (
        "A nonzero exit, or missing, unknown, stale, or mismatched "
        "evidence, blocks completion." in procedure
    )
    assert "a run on different input does not pass" in procedure
    assert (
        "Do not fall back to an old validator when the gate fails."
        in procedure
    )

    assert (
        "After the last write, run the single `make -C "
        "<effective-repo-root> check-skill` gate recorded in the procedure."
        in entrypoint
    )
    assert (
        "A documentation-only or migration update needs the same gate."
        in entrypoint
    )

    for old_command in ("validate-skills.js", "validate_skill_md", "lint:md"):
        assert old_command not in procedure_text


def test_static_skill_manager_caller_has_one_gate_and_no_double_run() -> None:
    """The skill-manager contract gates direct and inline paths once."""
    text = SKILL_MANAGER.read_text(encoding="utf-8")
    prose = normalized(text)

    assert (
        "Producing a skill workspace under `skills/<name>/` ends with one "
        "`check-skill` run after the last write, including a "
        "documentation-only change." in prose
    )
    assert (
        "**Direct write.** Write the workspace with ordinary tools, then run "
        "the gate." in prose
    )
    assert "**Inline `skill-factory` composition.**" in prose
    assert (
        "both use this gate, and neither runs it twice on the same final state."
        in prose
    )
    assert "A later write invalidates the evidence" in prose
    assert (
        "**Review-only work.** A review that changes no file runs no gate."
        in prose
    )
    assert (
        "A nonzero exit, or missing, unknown, stale, or mismatched "
        "evidence, blocks completion." in prose
    )
    assert (
        "Do not restate the gate's rule conditions and do not fall back to "
        "an older validator when the gate fails." in prose
    )

    for old_command in ("validate-skills.js", "validate_skill_md"):
        assert old_command not in text


def test_static_maintenance_guidance_rechecks_reference_only_changes() -> None:
    """Maintenance guidance requires one gate and a reference-only recheck."""
    workflow = normalized(MAINTENANCE_UPDATE.read_text(encoding="utf-8"))
    checklist = normalized(MAINTENANCE_CHECKLIST.read_text(encoding="utf-8"))

    assert (
        "Run the completion gate in "
        "[Validation checklist](validation-checklist.md) once, after the "
        "last write." in workflow
    )
    assert (
        "For a reference-only change, recheck the owning `SKILL.md` and "
        "every selected document, not only the edited reference." in workflow
    )
    assert (
        "A reference-only change rechecks the owning `SKILL.md` and every "
        "selected document, not only the edited reference." in checklist
    )
    assert (
        "A verified silent zero passes the automated stage. Human review "
        "remains separate" in checklist
    )


# ---------------------------------------------------------------------------
# Live caller traces. No model request runs unless explicitly opted in.
# ---------------------------------------------------------------------------


def test_live_caller_traces_are_observed_when_opted_in(
    tmp_path: Path,
) -> None:
    """Observe create, doc-only, negative, and recheck caller traces."""
    if not LIVE_ENABLED:
        pytest.skip(
            "UNVERIFIED: live caller traces require OPENCODE_LIVE_CUTOVER=1 "
            "and a configured runtime; no model request was made"
        )
    real_status = git_status(REPO_ROOT)
    assert not (REPO_ROOT / GATE_WORKSPACE).exists(), (
        "the real repository already contains the trace workspace"
    )

    repo = build_checkout(tmp_path)
    preflight(repo)
    probe_runtime(repo)

    workspace = repo / GATE_WORKSPACE
    skill_file = workspace / "SKILL.md"
    detail_file = workspace / "reference" / "detail.md"

    create = run_opencode(
        repo, CREATE_PROMPT.format(repo=repo), timeout=LIVE_TIMEOUT
    )
    create_gate = single_gate(create, repo)
    assert_gate_after_last_write(create_gate, create)
    assert_writes_within(create, repo, workspace)
    assert_no_stale_caller_definitions(create, repo)
    assert_reads_current_workflow(create, repo)
    assert observed_gate_exit(create_gate) == 0, create_gate.output
    assert "TABLE-001" not in create_gate.output
    assert "error" not in create_gate.output.lower()
    assert skill_file.is_file()
    assert detail_file.is_file()
    assert any(
        event.skill_id == "skill-factory" for event in skill_loads(create)
    ), "the caller did not complete the skill-factory load"
    assert_real_repo_unchanged(real_status)

    skill_before = skill_file.read_bytes()
    detail_before = detail_file.read_bytes()
    doc_only = run_opencode(
        repo, DOC_ONLY_PROMPT.format(repo=repo), timeout=LIVE_TIMEOUT
    )
    doc_gate = single_gate(doc_only, repo)
    doc_writes = write_events(doc_only)
    assert doc_writes, "the documentation-only update wrote no file"
    assert all(
        resolved_write_path(event, repo) == detail_file.resolve()
        for event in doc_writes
    )
    assert_gate_after_last_write(doc_gate, doc_only)
    assert_writes_within(doc_only, repo, workspace)
    assert_no_stale_caller_definitions(doc_only, repo)
    assert observed_gate_exit(doc_gate) == 0, doc_gate.output
    assert skill_file.read_bytes() == skill_before
    assert detail_file.read_bytes() != detail_before
    assert_real_repo_unchanged(real_status)

    detail_file.write_text(
        detail_file.read_text(encoding="utf-8") + INJECTED_TABLE,
        encoding="utf-8",
    )
    failed_state = workspace_state(workspace)
    negative = run_opencode(
        repo, NEGATIVE_PROMPT.format(repo=repo), timeout=LIVE_TIMEOUT
    )
    negative_gate = single_gate(negative, repo)
    negative_exit = observed_gate_exit(negative_gate)
    assert negative_exit is not None, "the negative gate captured no exit"
    assert negative_exit != 0, negative_gate.output
    assert "TABLE-001" in negative_gate.output
    assert_reported_block(negative)
    assert not write_events(negative)
    assert workspace_state(workspace) == failed_state
    assert_no_stale_caller_definitions(negative, repo)
    assert_real_repo_unchanged(real_status)

    repaired = detail_file.read_text(encoding="utf-8").replace(
        INJECTED_TABLE, "", 1
    )
    assert repaired != detail_file.read_text(encoding="utf-8")
    detail_file.write_text(repaired, encoding="utf-8")
    repaired_state = workspace_state(workspace)
    assert repaired_state != failed_state

    recheck = run_opencode(
        repo, RECHECK_PROMPT.format(repo=repo), timeout=LIVE_TIMEOUT
    )
    recheck_gate = single_gate(recheck, repo)
    recheck_exit = observed_gate_exit(recheck_gate)
    assert recheck_exit is not None, "the recheck gate captured no exit"
    assert recheck_exit == 0, recheck_gate.output
    assert "TABLE-001" not in recheck_gate.output
    assert not write_events(recheck)
    assert workspace_state(workspace) == repaired_state
    assert_no_stale_caller_definitions(recheck, repo)
    assert_real_repo_unchanged(real_status)
