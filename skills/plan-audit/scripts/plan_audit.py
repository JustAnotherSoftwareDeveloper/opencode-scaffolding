#!/usr/bin/env python3
"""Deterministic read-only verifier for proposal-linked plan snapshots.

Checks immutable input integrity (SHA-256 manifest + drift detection),
PROPOSAL.md baseline structure and copied-source byte parity, canonical
tasks.json schema validation, tasks.md parity, dependency DAG + predecessor
reads, and fresh collect-skills reconciliation.

Semantic checks (proposal coverage, slice quality, semantic skill fit) are
owned by the plan-audit agent using these verified deterministic facts.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_PYTHON = REPO_ROOT / "scripts" / "python"
SRC_DIR = SCRIPTS_PYTHON / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from lib.schema import load_task_packet_schema  # noqa: E402
from lib.validate_task_structure.core import validate_root  # noqa: E402

REQUIRED_FRONTMATTER = (
    "title",
    "slug",
    "created",
    "created-at",
    "status",
    "readiness",
    "source-documents",
)
VALID_READINESS = ("not-ready", "review-ready", "decision-ready")
REQUIRED_H2S = (
    "Table of Contents",
    "Recommendation",
    "Technical Rationale",
    "Questions",
    "Options Considered",
    "Implementation Details",
    "Verification Criteria",
    "Sources",
)
COLLECTOR_COMMAND = (
    "uv run --project ~/.config/opencode/scripts/python collect-skills "
    "--class operation --class documentation"
)
PRECEDENCE = {"PASS": 0, "CONDITIONAL PASS": 1, "FAIL": 2, "BLOCKED": 3}


class AuditInputError(ValueError):
    """Raised when audit input paths or boundaries are invalid."""


@dataclass(frozen=True)
class Diagnostic:
    """One deterministic audit finding."""

    finding_id: str
    family: str
    status: str
    criterion: str
    location: str
    expected: str
    observed: str
    impact: str


@dataclass(frozen=True)
class CheckResult:
    """Result of one deterministic check family."""

    name: str
    status: str
    diagnostics: list[Diagnostic]


@dataclass(frozen=True)
class CollectorResult:
    """Outcome of one fresh collect-skills run."""

    ok: bool
    command: str
    items: list[dict[str, Any]]
    digest: str
    stderr: str = ""


@dataclass(frozen=True)
class AuditResult:
    """Complete deterministic audit outcome."""

    audit_id: str
    timestamp: str
    plan_dir: str
    proposal_dir: str
    output_path: str | None
    overall: str
    proposal_metadata: dict[str, Any]
    checks: list[CheckResult]
    integrity: list[Diagnostic]
    manifest: list[dict[str, Any]]
    collector_digest: str
    collector_count: int
    evidence_gaps: list[str]
    report_markdown: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize into a JSON-compatible dictionary."""
        return asdict(self)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return _sha256_bytes(raw)


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _diag(
    family: str,
    status: str,
    criterion: str,
    location: str,
    expected: str,
    observed: str,
    impact: str,
) -> Diagnostic:
    seed = f"{family}|{criterion}|{location}|{expected}|{observed}"
    digest = _sha256_bytes(seed.encode("utf-8"))[:8]
    return Diagnostic(
        finding_id=f"{family}-{criterion}-{digest}",
        family=family,
        status=status,
        criterion=criterion,
        location=location,
        expected=expected,
        observed=observed,
        impact=impact,
    )


def _rollup(statuses: Iterable[str]) -> str:
    best = "PASS"
    for status in statuses:
        mapped = "CONDITIONAL PASS" if status == "WARNING" else status
        if PRECEDENCE.get(mapped, 0) > PRECEDENCE[best]:
            best = mapped
    return best


def _tree_manifest(root: Path, label: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not root.is_dir():
        return entries
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            entries.append(
                {
                    "label": label,
                    "path": path.relative_to(root).as_posix(),
                    "bytes": len(data),
                    "sha256": _sha256_bytes(data),
                }
            )
    return entries


def _parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing opening --- frontmatter delimiter"
    end = next(
        (i for i in range(1, len(lines)) if lines[i].strip() == "---"),
        None,
    )
    if end is None:
        return None, "missing closing --- frontmatter delimiter"
    try:
        parsed = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError as exc:
        return None, f"invalid YAML frontmatter: {exc}"
    if not isinstance(parsed, dict):
        return None, "frontmatter must be a YAML mapping"
    return parsed, None


def _extract_h2s(text: str) -> list[str]:
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        end = next(
            (i for i in range(1, len(lines)) if lines[i].strip() == "---"),
            None,
        )
        if end is not None:
            start = end + 1
    h2s: list[str] = []
    in_fence = False
    for line in lines[start:]:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and line.startswith("## "):
            h2s.append(line[3:].strip())
    return h2s


def _section_body(text: str, heading: str) -> str:
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.strip() == f"## {heading}"),
        None,
    )
    if start is None:
        return ""
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def _normalize_rel_link(target: str) -> str | None:
    cleaned = target.split("#", 1)[0].strip()
    if not cleaned or cleaned.startswith("#"):
        return None
    if re.match(r"^[a-z][a-z0-9+.-]*:", cleaned, re.I) or cleaned.startswith(
        "//"
    ):
        return None
    norm = re.sub(r"^\./+", "", cleaned.replace("\\", "/"))
    if norm.startswith("/") or ".." in norm.split("/"):
        return ""
    return norm


def _internal_links(text: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)", text):
        norm = _normalize_rel_link(match.group(1))
        if norm is not None:
            found.append(norm)
    return found


def _blocking_evidence_gaps(questions_body: str) -> list[str]:
    gaps: list[str] = []
    for line in questions_body.splitlines():
        stripped = re.sub(r"^\s*[-*]\s*", "", line).strip()
        if not stripped.startswith("Evidence Gap:"):
            continue
        payload = stripped.removeprefix("Evidence Gap:").strip()
        lowered = payload.lower()
        if not payload or lowered in ("none", "none."):
            continue
        if (
            re.search(
                r"\b(?:does not|doesn't|not)\s+block\b.*"
                r"\b(?:decision|readiness)\b",
                lowered,
            )
            or "non-blocking" in lowered
        ):
            continue
        gaps.append(payload)
    return gaps


def _check_proposal(
    proposal_dir: Path,
    plan_manifest: list[dict[str, Any]],
    proposal_manifest: list[dict[str, Any]],
) -> tuple[CheckResult, dict[str, Any], list[str]]:
    diagnostics: list[Diagnostic] = []
    evidence_gaps: list[str] = []
    proposal_md = proposal_dir / "PROPOSAL.md"

    if not proposal_md.is_file() or proposal_md.is_symlink():
        diagnostics.append(
            _diag(
                "PC",
                "BLOCKED",
                "PROPOSAL-MISSING",
                "PROPOSAL.md",
                "regular PROPOSAL.md in proposalDir",
                "missing or symlink",
                "proposal baseline is unavailable",
            )
        )
        return (
            CheckResult(
                "Proposal baseline and source integrity", "BLOCKED", diagnostics
            ),
            {},
            ["PROPOSAL.md is missing from proposalDir"],
        )

    text = proposal_md.read_text(encoding="utf-8")
    fm, fm_err = _parse_frontmatter(text)
    if fm_err or fm is None:
        diagnostics.append(
            _diag(
                "PC",
                "FAIL",
                "FRONTMATTER-INVALID",
                "PROPOSAL.md",
                "valid YAML frontmatter mapping",
                fm_err or "missing frontmatter",
                "proposal metadata cannot be verified",
            )
        )
        fm = {}

    for field in REQUIRED_FRONTMATTER:
        val = fm.get(field)
        if field not in fm or val is None or val == "" or val == []:
            diagnostics.append(
                _diag(
                    "PC",
                    "FAIL",
                    "FRONTMATTER-MISSING",
                    f"PROPOSAL.md:{field}",
                    f"non-empty frontmatter field '{field}'",
                    "missing or empty",
                    "proposal metadata is incomplete",
                )
            )

    readiness = str(fm.get("readiness", ""))
    if readiness and readiness not in VALID_READINESS:
        diagnostics.append(
            _diag(
                "PC",
                "FAIL",
                "READINESS-INVALID",
                "PROPOSAL.md:readiness",
                ", ".join(VALID_READINESS),
                readiness,
                "proposal readiness value is invalid",
            )
        )

    h2s = _extract_h2s(text)
    seen_h2: set[str] = set()
    for heading in h2s:
        if heading in seen_h2:
            diagnostics.append(
                _diag(
                    "PC",
                    "FAIL",
                    "DUPLICATE-H2",
                    f"PROPOSAL.md:## {heading}",
                    "unique H2 headings",
                    f"duplicate '{heading}'",
                    "proposal structure is ambiguous",
                )
            )
        seen_h2.add(heading)

    missing_h2s = [h for h in REQUIRED_H2S if h not in h2s]
    for heading in missing_h2s:
        diagnostics.append(
            _diag(
                "PC",
                "FAIL",
                "H2-MISSING",
                "PROPOSAL.md",
                f"required H2 '## {heading}'",
                "missing",
                "proposal baseline is missing a required section",
            )
        )
    if not missing_h2s:
        positions = [h2s.index(h) for h in REQUIRED_H2S]
        if positions != sorted(positions):
            diagnostics.append(
                _diag(
                    "PC",
                    "FAIL",
                    "H2-ORDER",
                    "PROPOSAL.md",
                    " -> ".join(REQUIRED_H2S),
                    " -> ".join(h2s),
                    "proposal H2 sections are out of canonical order",
                )
            )
        q_idx = h2s.index("Questions")
        opt_idx = h2s.index("Options Considered")
        for idx, heading in enumerate(h2s):
            if heading not in REQUIRED_H2S and not (q_idx < idx < opt_idx):
                diagnostics.append(
                    _diag(
                        "PC",
                        "FAIL",
                        "OPTIONAL-H2-ORDER",
                        f"PROPOSAL.md:## {heading}",
                        "between Questions and Options Considered",
                        f"position {idx}",
                        "optional H2 violates canonical proposal layout",
                    )
                )

    declared_raw = fm.get("source-documents")
    declared: list[str] = []
    if isinstance(declared_raw, list):
        for entry in declared_raw:
            norm = (
                _normalize_rel_link(str(entry))
                if isinstance(entry, str)
                else ""
            )
            if not norm:
                diagnostics.append(
                    _diag(
                        "PC",
                        "FAIL",
                        "SOURCE-PATH-UNSAFE",
                        "PROPOSAL.md:source-documents",
                        "safe workspace-relative file path",
                        str(entry),
                        "unsafe source-documents manifest path",
                    )
                )
                continue
            declared.append(norm)
            src_path = proposal_dir / norm
            if not src_path.is_file() or not _inside(src_path, proposal_dir):
                diagnostics.append(
                    _diag(
                        "PC",
                        "FAIL",
                        "SOURCE-FILE-MISSING",
                        f"proposalDir/{norm}",
                        "existing regular copied source file",
                        "missing or outside proposalDir",
                        "declared source evidence is absent",
                    )
                )

    sources_links = _internal_links(_section_body(text, "Sources"))
    for norm in declared:
        if sources_links.count(norm) != 1:
            diagnostics.append(
                _diag(
                    "PC",
                    "FAIL",
                    "SOURCE-MANIFEST-MISMATCH",
                    f"PROPOSAL.md:## Sources:{norm}",
                    "exactly one internal link matching source-documents",
                    f"found {sources_links.count(norm)}",
                    "source manifest and Sources section disagree",
                )
            )
    for link in set(sources_links):
        if link and link not in declared:
            diagnostics.append(
                _diag(
                    "PC",
                    "FAIL",
                    "SOURCE-UNDECLARED",
                    f"PROPOSAL.md:## Sources:{link}",
                    "declared in frontmatter source-documents",
                    "undeclared internal link",
                    "Sources lists an undeclared copied file",
                )
            )

    gaps = _blocking_evidence_gaps(_section_body(text, "Questions"))
    evidence_gaps.extend(gaps)
    if readiness == "decision-ready" and gaps:
        diagnostics.append(
            _diag(
                "PC",
                "FAIL",
                "READINESS-CONFLICT",
                "PROPOSAL.md:readiness",
                "no blocking Evidence Gap when readiness is decision-ready",
                f"{len(gaps)} blocking Evidence Gap(s) present",
                "proposal claims decision-ready despite blocking evidence gaps",
            )
        )

    prop_by_path = {e["path"]: e["sha256"] for e in proposal_manifest}
    plan_by_path = {e["path"]: e["sha256"] for e in plan_manifest}
    plan_by_name: dict[str, list[tuple[str, str]]] = {}
    for entry in plan_manifest:
        name = Path(entry["path"]).name
        plan_by_name.setdefault(name, []).append(
            (entry["path"], entry["sha256"])
        )

    for rel in ["PROPOSAL.md", *declared]:
        expected_sha = prop_by_path.get(rel)
        if not expected_sha:
            continue
        if rel in plan_by_path:
            if plan_by_path[rel] != expected_sha:
                diagnostics.append(
                    _diag(
                        "PC",
                        "FAIL",
                        "SOURCE-DRIFT",
                        f"planDir/{rel}",
                        expected_sha,
                        plan_by_path[rel],
                        "plan copy drifted from proposal baseline",
                    )
                )
        else:
            candidates = plan_by_name.get(Path(rel).name, [])
            if candidates and all(sha != expected_sha for _, sha in candidates):
                diagnostics.append(
                    _diag(
                        "PC",
                        "FAIL",
                        "SOURCE-DRIFT",
                        f"planDir/{candidates[0][0]}",
                        expected_sha,
                        candidates[0][1],
                        "plan copy drifted from proposal baseline",
                    )
                )

    metadata = {
        "title": fm.get("title"),
        "slug": fm.get("slug"),
        "status": fm.get("status"),
        "readiness": fm.get("readiness"),
        "source-documents": declared,
    }
    status = _rollup(d.status for d in diagnostics)
    return (
        CheckResult(
            "Proposal baseline and source integrity", status, diagnostics
        ),
        metadata,
        evidence_gaps,
    )


def _bounded_path_matches(pattern: str, candidate: str) -> bool:
    pat = pattern.strip().strip("`").replace("\\", "/")
    cand = candidate.strip().strip("`").replace("\\", "/")
    if not pat or not cand:
        return False
    if "**" in pat:
        prefix = pat.split("**", 1)[0].rstrip("/")
        return cand == prefix or cand.startswith(prefix + "/")
    if any(ch in pat for ch in "*?["):
        return fnmatch.fnmatch(cand, pat)
    return cand == pat


def _check_tasks(plan_dir: Path) -> tuple[CheckResult, dict[str, Any] | None]:
    diagnostics: list[Diagnostic] = []
    tasks_json_path = plan_dir / "tasks.json"
    if not tasks_json_path.is_file():
        diagnostics.append(
            _diag(
                "TS",
                "BLOCKED",
                "TASKS-JSON-MISSING",
                "tasks.json",
                "readable tasks.json in planDir",
                "missing",
                "task packet cannot be audited",
            )
        )
        return (
            CheckResult(
                "Task structure and dependency graph", "BLOCKED", diagnostics
            ),
            None,
        )

    try:
        packet = json.loads(tasks_json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        diagnostics.append(
            _diag(
                "TS",
                "FAIL",
                "TASKS-JSON-PARSE",
                "tasks.json",
                "valid JSON object",
                str(exc),
                "tasks.json is malformed",
            )
        )
        return (
            CheckResult(
                "Task structure and dependency graph", "FAIL", diagnostics
            ),
            None,
        )

    schema = load_task_packet_schema()
    valid, schema_errors = validate_root(packet, schema)
    if not valid:
        for err in schema_errors:
            diagnostics.append(
                _diag(
                    "TS",
                    "FAIL",
                    "SCHEMA-VIOLATION",
                    "tasks.json",
                    "valid TaskPacketDocument",
                    err,
                    "tasks.json violates canonical task-packet schema",
                )
            )

    tasks = packet.get("tasks", []) if isinstance(packet, dict) else []
    identities: dict[str, int] = {}
    for idx, task in enumerate(tasks):
        if not isinstance(task, Mapping):
            continue
        tid = str(task.get("taskId") or f"task-{idx + 1}")
        if tid in identities:
            diagnostics.append(
                _diag(
                    "TS",
                    "FAIL",
                    "DUPLICATE-TASK-ID",
                    f"tasks[{idx}].taskId",
                    "unique taskId",
                    tid,
                    "dependency targets are ambiguous",
                )
            )
        identities[tid] = idx

    graph: dict[str, list[str]] = {tid: [] for tid in identities}
    for idx, task in enumerate(tasks):
        if not isinstance(task, Mapping):
            continue
        current = str(task.get("taskId") or f"task-{idx + 1}")
        reads = [str(item) for item in task.get("filesToRead", [])]
        for dep in task.get("dependencies", []) or []:
            pred = (
                str(dep.get("taskId", "")) if isinstance(dep, Mapping) else ""
            )
            if pred not in identities or pred == current:
                diagnostics.append(
                    _diag(
                        "TS",
                        "FAIL",
                        "INVALID-DEPENDENCY",
                        f"tasks[{idx}].dependencies",
                        "existing distinct taskId",
                        pred or "<empty>",
                        "dependency reference is invalid",
                    )
                )
                continue
            graph[current].append(pred)
            pred_writes = [
                str(item)
                for item in tasks[identities[pred]].get("filesToWrite", [])
            ]
            if pred_writes and not any(
                _bounded_path_matches(w, r) for w in pred_writes for r in reads
            ):
                diagnostics.append(
                    _diag(
                        "TS",
                        "WARNING",
                        "PREDECESSOR-READ-MISSING",
                        f"tasks[{idx}].filesToRead",
                        f"read path matching predecessor {pred} filesToWrite",
                        ", ".join(reads) or "none",
                        "dependent task may miss predecessor file handoff",
                    )
                )

    visiting: set[str] = set()
    visited: set[str] = set()
    reported_cycles: set[str] = set()

    def _visit(node: str) -> None:
        if node in visiting:
            if node not in reported_cycles:
                reported_cycles.add(node)
                diagnostics.append(
                    _diag(
                        "TS",
                        "FAIL",
                        "DEPENDENCY-CYCLE",
                        node,
                        "acyclic dependency graph",
                        f"cycle involving {node}",
                        "tasks cannot execute in dependency order",
                    )
                )
            return
        if node in visited:
            return
        visiting.add(node)
        for pred in graph.get(node, []):
            _visit(pred)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        _visit(node)

    tasks_md = plan_dir / "tasks.md"
    if tasks_md.is_file():
        md_text = tasks_md.read_text(encoding="utf-8")
        last_pos = -1
        for idx, task in enumerate(tasks):
            if not isinstance(task, Mapping):
                continue
            tid = str(task.get("taskId", ""))
            purpose = str(task.get("purpose", ""))
            tid_pos = md_text.find(tid) if tid else -1
            if tid and tid_pos == -1:
                diagnostics.append(
                    _diag(
                        "TS",
                        "FAIL",
                        "TASKS-MD-DRIFT",
                        f"tasks.md:tasks[{idx}]",
                        f"taskId '{tid}' in tasks.md",
                        "missing",
                        "tasks.md drifted from authoritative tasks.json",
                    )
                )
            elif tid and tid_pos < last_pos:
                diagnostics.append(
                    _diag(
                        "TS",
                        "FAIL",
                        "TASKS-MD-ORDER",
                        f"tasks.md:tasks[{idx}]",
                        f"taskId '{tid}' in tasks.json order",
                        "out of order",
                        "tasks.md task order drifted from tasks.json",
                    )
                )
            elif tid:
                last_pos = tid_pos
            rendered_purpose = (
                purpose.replace("\\", "\\\\")
                .replace("\r", " ")
                .replace("\n", " ")
            )
            if rendered_purpose and rendered_purpose not in md_text:
                diagnostics.append(
                    _diag(
                        "TS",
                        "FAIL",
                        "TASKS-MD-PURPOSE-DRIFT",
                        f"tasks.md:tasks[{idx}]",
                        f"purpose '{purpose}'",
                        "missing in tasks.md",
                        "tasks.md purpose drifted from tasks.json",
                    )
                )

    status = _rollup(d.status for d in diagnostics)
    return (
        CheckResult("Task structure and dependency graph", status, diagnostics),
        packet if isinstance(packet, dict) else None,
    )


def _run_collector(cwd: Path) -> CollectorResult:
    cmd = [
        "uv",
        "run",
        "--project",
        str(SCRIPTS_PYTHON),
        "collect-skills",
        "--class",
        "operation",
        "--class",
        "documentation",
    ]
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=[],
            digest="",
            stderr=proc.stderr.strip() or f"exit {proc.returncode}",
        )
    try:
        parsed = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=[],
            digest="",
            stderr=f"invalid collector JSON: {exc}",
        )
    if not isinstance(parsed, list) or not all(
        isinstance(item, dict) for item in parsed
    ):
        return CollectorResult(
            ok=False,
            command=COLLECTOR_COMMAND,
            items=[],
            digest="",
            stderr="collector output is not a JSON array of objects",
        )
    return CollectorResult(
        ok=True,
        command=COLLECTOR_COMMAND,
        items=parsed,
        digest=_sha256_json(parsed),
    )


def _check_skills(
    packet: dict[str, Any] | None,
    collector: CollectorResult,
) -> CheckResult:
    diagnostics: list[Diagnostic] = []
    if not collector.ok:
        diagnostics.append(
            _diag(
                "SA",
                "BLOCKED",
                "COLLECTOR-FAILED",
                "collect-skills",
                COLLECTOR_COMMAND,
                collector.stderr or "collector failed",
                "fresh skill inventory is unavailable",
            )
        )
        return CheckResult(
            "Skill inventory reconciliation", "BLOCKED", diagnostics
        )

    if packet is None:
        diagnostics.append(
            _diag(
                "SA",
                "BLOCKED",
                "PACKET-UNAVAILABLE",
                "tasks.json",
                "readable tasks.json",
                "unavailable",
                "cannot check task skill assignments",
            )
        )
        return CheckResult(
            "Skill inventory reconciliation", "BLOCKED", diagnostics
        )

    winners: dict[str, dict[str, Any]] = {}
    for item in collector.items:
        name = item.get("name")
        if isinstance(name, str) and name:
            winners[name] = item

    for idx, task in enumerate(packet.get("tasks", []) or []):
        if not isinstance(task, Mapping):
            continue
        skills = task.get("skills", [])
        if not isinstance(skills, list) or not (1 <= len(skills) <= 3):
            diagnostics.append(
                _diag(
                    "SA",
                    "FAIL",
                    "SKILL-CARDINALITY",
                    f"tasks[{idx}].skills",
                    "1 to 3 unique skill names",
                    str(skills),
                    "task violates skill cardinality bounds",
                )
            )
            continue

        op_count = 0
        doc_count = 0
        for skill_name in skills:
            record = winners.get(str(skill_name))
            if record is None:
                diagnostics.append(
                    _diag(
                        "SA",
                        "FAIL",
                        "SKILL-NOT-FOUND",
                        f"tasks[{idx}].skills:{skill_name}",
                        "exact fresh collector winner",
                        "not in operation/documentation inventory",
                        "assigned skill is missing or wrong class",
                    )
                )
                continue
            skill_class = str(record.get("class", ""))
            skill_path = Path(str(record.get("path", "")))
            if not skill_path.is_file():
                diagnostics.append(
                    _diag(
                        "SA",
                        "FAIL",
                        "SKILL-PATH-MISSING",
                        f"tasks[{idx}].skills:{skill_name}",
                        "readable SKILL.md",
                        str(skill_path),
                        "collector winner path does not exist",
                    )
                )
            else:
                fm, err = _parse_frontmatter(
                    skill_path.read_text(encoding="utf-8")
                )
                if (
                    err
                    or not fm
                    or fm.get("name") != skill_name
                    or fm.get("class") != skill_class
                ):
                    actual_meta = (
                        err
                        or f"name={fm.get('name') if fm else None}, "
                        f"class={fm.get('class') if fm else None}"
                    )
                    diagnostics.append(
                        _diag(
                            "SA",
                            "FAIL",
                            "SKILL-METADATA-MISMATCH",
                            f"tasks[{idx}].skills:{skill_name}",
                            f"name={skill_name}, class={skill_class}",
                            actual_meta,
                            "SKILL.md metadata disagrees with collector",
                        )
                    )
            if skill_class == "operation":
                op_count += 1
            elif skill_class == "documentation":
                doc_count += 1
            else:
                diagnostics.append(
                    _diag(
                        "SA",
                        "FAIL",
                        "SKILL-CLASS-INVALID",
                        f"tasks[{idx}].skills:{skill_name}",
                        "operation or documentation",
                        skill_class,
                        "disallowed skill class in task skills[]",
                    )
                )

        if op_count != 1 or doc_count > 2:
            diagnostics.append(
                _diag(
                    "SA",
                    "FAIL",
                    "SKILL-COMPOSITION",
                    f"tasks[{idx}].skills",
                    "1 operation owner + 0..2 documentation skills",
                    f"{op_count} operation, {doc_count} documentation",
                    "task violates single-operation ownership rule",
                )
            )

    status = _rollup(d.status for d in diagnostics)
    return CheckResult("Skill inventory reconciliation", status, diagnostics)


def _render_markdown(result: AuditResult) -> str:
    readiness = result.proposal_metadata.get("readiness")
    digest = result.collector_digest or "unavailable"
    lines = [
        f"# Plan Audit Report — {result.audit_id}",
        "",
        "## Audit Identity and Provenance",
        "",
        f"- **Audit ID:** `{result.audit_id}`",
        f"- **Timestamp:** `{result.timestamp}`",
        f"- **Plan Workspace:** `{result.plan_dir}`",
        f"- **Proposal Baseline:** `{result.proposal_dir}`",
        f"- **Proposal Status:** `{result.proposal_metadata.get('status')}`",
        f"- **Proposal Readiness:** `{readiness}`",
        f"- **Fresh Collector Digest:** `{digest}`"
        f" ({result.collector_count} records)",
        f"- **Manifest Entries:** {len(result.manifest)} regular files hashed",
        "",
        "## Overall Disposition",
        "",
        f"**{result.overall}**",
    ]

    for check in result.checks:
        lines.extend(
            ["", f"## {check.name}", "", f"- **Status:** `{check.status}`"]
        )
        if not check.diagnostics:
            lines.append("- No deterministic violations found.")
        for d in check.diagnostics:
            lines.append(
                f"- **`{d.finding_id}`** (`{d.status}`) at `{d.location}` — "
                f"expected {d.expected}; observed {d.observed}. "
                f"Impact: {d.impact}."
            )

    lines.extend(["", "## Evidence Gaps and Open Questions", ""])
    if result.evidence_gaps:
        lines.extend(f"- {gap}" for gap in result.evidence_gaps)
    else:
        lines.append("- None.")

    lines.extend(["", "## Remediation Handoff", ""])
    actionable = [
        d
        for c in result.checks
        for d in c.diagnostics
        if d.status in ("FAIL", "BLOCKED", "WARNING")
    ]
    if actionable:
        for d in actionable:
            lines.append(
                f"- `{d.finding_id}` -> `plan-writer` target `{d.location}` "
                f"({d.impact})"
            )
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"


def _write_new_atomically(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(tmp_path, path)
        except FileExistsError as exc:
            raise AuditInputError(f"report already exists: {path}") from exc
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def audit(
    *,
    plan_dir: Path,
    proposal_dir: Path,
    output_path: Path | None = None,
    workspace_root: Path | None = None,
    collector_runner: Callable[[Path], CollectorResult] | None = None,
    write_report: bool = False,
) -> AuditResult:
    """Run deterministic read-only checks on one plan/proposal snapshot."""
    root = (workspace_root or Path.cwd()).resolve()
    resolved_plan = (
        plan_dir if plan_dir.is_absolute() else root / plan_dir
    ).resolve()
    resolved_proposal = (
        proposal_dir if proposal_dir.is_absolute() else root / proposal_dir
    ).resolve()

    if not resolved_plan.is_dir():
        raise AuditInputError(f"plan directory not found: {resolved_plan}")
    if not resolved_proposal.is_dir():
        raise AuditInputError(
            f"proposal directory not found: {resolved_proposal}"
        )

    audit_root = (root / ".audit").resolve()
    resolved_output: Path | None = None
    if output_path is not None:
        resolved_output = (
            output_path if output_path.is_absolute() else root / output_path
        ).resolve()
    elif write_report:
        epoch_ms = time.time_ns() // 1_000_000
        resolved_output = audit_root / f"{epoch_ms}-{resolved_plan.name}.md"

    if resolved_output is not None:
        if not _inside(resolved_output, audit_root):
            raise AuditInputError(
                f"audit output must resolve under {audit_root}: "
                f"{resolved_output}"
            )
        if _inside(resolved_output, resolved_plan) or _inside(
            resolved_output, resolved_proposal
        ):
            raise AuditInputError(
                "audit output cannot lie inside audited trees"
            )
        if resolved_output.exists():
            raise AuditInputError(
                f"audit output already exists: {resolved_output}"
            )

    before_plan = _tree_manifest(resolved_plan, "plan")
    before_proposal = _tree_manifest(resolved_proposal, "proposal")
    before_all = sorted(
        before_plan + before_proposal, key=lambda e: (e["label"], e["path"])
    )

    proposal_check, metadata, evidence_gaps = _check_proposal(
        resolved_proposal, before_plan, before_proposal
    )
    task_check, packet = _check_tasks(resolved_plan)
    collector = (
        collector_runner(root)
        if collector_runner is not None
        else _run_collector(root)
    )
    skill_check = _check_skills(packet, collector)

    after_all = sorted(
        _tree_manifest(resolved_plan, "plan")
        + _tree_manifest(resolved_proposal, "proposal"),
        key=lambda e: (e["label"], e["path"]),
    )
    integrity: list[Diagnostic] = []
    if after_all != before_all:
        integrity.append(
            _diag(
                "INT",
                "BLOCKED",
                "INPUT-DRIFT",
                "snapshot",
                _sha256_json(before_all)[:12],
                _sha256_json(after_all)[:12],
                "audited files changed during verification",
            )
        )

    checks = [proposal_check, task_check, skill_check]
    overall = _rollup(
        [*(c.status for c in checks), *(d.status for d in integrity)]
    )
    audit_id = f"audit-{_sha256_json([before_all, collector.digest])[:12]}"
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    result = AuditResult(
        audit_id=audit_id,
        timestamp=timestamp,
        plan_dir=str(resolved_plan),
        proposal_dir=str(resolved_proposal),
        output_path=str(resolved_output) if resolved_output else None,
        overall=overall,
        proposal_metadata=metadata,
        checks=checks,
        integrity=integrity,
        manifest=before_all,
        collector_digest=collector.digest,
        collector_count=len(collector.items),
        evidence_gaps=evidence_gaps,
    )

    if write_report and resolved_output is not None:
        markdown = _render_markdown(result)
        _write_new_atomically(resolved_output, markdown)
        result = AuditResult(**{**result.__dict__, "report_markdown": markdown})

    return result


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for deterministic plan-audit verification."""
    parser = argparse.ArgumentParser(
        description="Deterministic verifier for proposal-linked plans."
    )
    parser.add_argument("--plan-dir", required=True, type=Path)
    parser.add_argument("--proposal-dir", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--workspace-root", type=Path, default=None)
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON result to stdout without writing a report.",
    )
    args = parser.parse_args(argv)

    try:
        result = audit(
            plan_dir=args.plan_dir,
            proposal_dir=args.proposal_dir,
            output_path=args.output,
            workspace_root=args.workspace_root,
            write_report=not args.json,
        )
    except AuditInputError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(result.output_path or result.overall)

    if result.overall == "BLOCKED":
        return 2
    if result.overall == "FAIL":
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
