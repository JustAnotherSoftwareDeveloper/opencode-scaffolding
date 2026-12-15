"""Proposal baseline structure, source parity, and readiness checks."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from lib.shared.files import is_within

from .models import (
    AuditDiagnostic,
    CheckResult,
    make_diagnostic,
    rollup_status,
)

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


def parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Parse leading YAML frontmatter mapping from Markdown *text*."""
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


def _check_headings(text: str, diagnostics: list[AuditDiagnostic]) -> None:
    h2s = _extract_h2s(text)
    seen: set[str] = set()
    for heading in h2s:
        if heading in seen:
            diagnostics.append(
                make_diagnostic(
                    "PC",
                    "FAIL",
                    "DUPLICATE-H2",
                    f"PROPOSAL.md:## {heading}",
                    "unique H2 headings",
                    f"duplicate '{heading}'",
                    "proposal structure is ambiguous",
                )
            )
        seen.add(heading)

    missing = [h for h in REQUIRED_H2S if h not in h2s]
    for heading in missing:
        diagnostics.append(
            make_diagnostic(
                "PC",
                "FAIL",
                "H2-MISSING",
                "PROPOSAL.md",
                f"required H2 '## {heading}'",
                "missing",
                "proposal baseline is missing a required section",
            )
        )
    if missing:
        return
    positions = [h2s.index(h) for h in REQUIRED_H2S]
    if positions != sorted(positions):
        diagnostics.append(
            make_diagnostic(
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
                make_diagnostic(
                    "PC",
                    "FAIL",
                    "OPTIONAL-H2-ORDER",
                    f"PROPOSAL.md:## {heading}",
                    "between Questions and Options Considered",
                    f"position {idx}",
                    "optional H2 violates canonical proposal layout",
                )
            )


def _check_sources_and_drift(
    proposal_dir: Path,
    text: str,
    declared_raw: object,
    plan_manifest: list[dict[str, Any]],
    proposal_manifest: list[dict[str, Any]],
    diagnostics: list[AuditDiagnostic],
) -> list[str]:
    declared: list[str] = []
    if isinstance(declared_raw, list):
        for entry in declared_raw:
            norm = _normalize_rel_link(entry) if isinstance(entry, str) else ""
            if not norm:
                diagnostics.append(
                    make_diagnostic(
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
            if not src_path.is_file() or not is_within(src_path, proposal_dir):
                diagnostics.append(
                    make_diagnostic(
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
                make_diagnostic(
                    "PC",
                    "FAIL",
                    "SOURCE-MANIFEST-MISMATCH",
                    f"PROPOSAL.md:## Sources:{norm}",
                    "exactly one internal link matching source-documents",
                    f"found {sources_links.count(norm)}",
                    "source manifest and Sources section disagree",
                )
            )
    for link in sorted(set(sources_links)):
        if link and link not in declared:
            diagnostics.append(
                make_diagnostic(
                    "PC",
                    "FAIL",
                    "SOURCE-UNDECLARED",
                    f"PROPOSAL.md:## Sources:{link}",
                    "declared in frontmatter source-documents",
                    "undeclared internal link",
                    "Sources lists an undeclared copied file",
                )
            )

    prop_by_path = {e["path"]: e["sha256"] for e in proposal_manifest}
    plan_by_path = {e["path"]: e["sha256"] for e in plan_manifest}
    plan_by_name: dict[str, list[tuple[str, str]]] = {}
    for entry in plan_manifest:
        plan_by_name.setdefault(Path(entry["path"]).name, []).append(
            (entry["path"], entry["sha256"])
        )

    for rel in ["PROPOSAL.md", *declared]:
        expected_sha = prop_by_path.get(rel)
        if not expected_sha:
            continue
        if rel in plan_by_path:
            if plan_by_path[rel] != expected_sha:
                diagnostics.append(
                    make_diagnostic(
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
                    make_diagnostic(
                        "PC",
                        "FAIL",
                        "SOURCE-DRIFT",
                        f"planDir/{candidates[0][0]}",
                        expected_sha,
                        candidates[0][1],
                        "plan copy drifted from proposal baseline",
                    )
                )
    return declared


def check_proposal(
    proposal_dir: Path,
    plan_manifest: list[dict[str, Any]],
    proposal_manifest: list[dict[str, Any]],
) -> tuple[CheckResult, dict[str, Any], list[str]]:
    """Verify PROPOSAL.md baseline, sources, readiness, and source drift."""
    diagnostics: list[AuditDiagnostic] = []
    proposal_md = proposal_dir / "PROPOSAL.md"
    if not proposal_md.is_file() or proposal_md.is_symlink():
        diagnostics.append(
            make_diagnostic(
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
    fm, fm_err = parse_frontmatter(text)
    if fm_err or fm is None:
        diagnostics.append(
            make_diagnostic(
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
                make_diagnostic(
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
            make_diagnostic(
                "PC",
                "FAIL",
                "READINESS-INVALID",
                "PROPOSAL.md:readiness",
                ", ".join(VALID_READINESS),
                readiness,
                "proposal readiness value is invalid",
            )
        )

    _check_headings(text, diagnostics)
    declared = _check_sources_and_drift(
        proposal_dir,
        text,
        fm.get("source-documents"),
        plan_manifest,
        proposal_manifest,
        diagnostics,
    )
    gaps = _blocking_evidence_gaps(_section_body(text, "Questions"))
    if readiness == "decision-ready" and gaps:
        diagnostics.append(
            make_diagnostic(
                "PC",
                "FAIL",
                "READINESS-CONFLICT",
                "PROPOSAL.md:readiness",
                "no blocking Evidence Gap when readiness is decision-ready",
                f"{len(gaps)} blocking Evidence Gap(s) present",
                "proposal claims decision-ready despite blocking evidence gaps",
            )
        )

    metadata = {
        "title": fm.get("title"),
        "slug": fm.get("slug"),
        "status": fm.get("status"),
        "readiness": fm.get("readiness"),
        "source-documents": declared,
    }
    return (
        CheckResult(
            "Proposal baseline and source integrity",
            rollup_status(d.status for d in diagnostics),
            diagnostics,
        ),
        metadata,
        gaps,
    )
