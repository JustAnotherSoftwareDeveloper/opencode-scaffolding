---
name: skill-reviewer
description: "Use when assessing one existing skill workspace for structural conformance and instruction effectiveness."
selection:
  role: owner
  tags:
    actions: [assess, review]
    inputs: [existing skill workspace, class contract, selection profile]
    outputs: [conformance and effectiveness report]
    topics: [skill conformance, instruction effectiveness, validation evidence]
    constraints: [read-only review, one workspace]
  use_when:
    - a maintainer needs findings and a pass/fail recommendation for one existing skill
  not_for:
    - creating or editing a skill, choosing taxonomy, or replacing validators
    - ordinary analysis unrelated to a skill review
class: operation
---

# Skill Reviewer

Assess one existing skill workspace for both structural conformance and agent-instruction
effectiveness, and publish one read-only report without modifying the workspace.

## Normalize Input

Identify the target skill path (`skills/<name>/`) and its class. Load
`skill-authoring-guide` for metadata, style, `TABLE-001`, and disclosure rules. When
evaluating or drafting prose, load `markdown-writing-guide` and read
`markdown-writing-guide -> reference/writing-quality.md` (in a canonical packet, use it
only if declared and already loaded).

## Procedure

1. Identify the skill class and read every file in the target workspace.
2. Run `make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'` without editing
   the workspace and capture its exact exit code and diagnostics.
3. Check structural and prose conformance against `skill-authoring-guide`:
   - Frontmatter schema, neighbor trigger discrimination, and class step shape.
   - Progressive disclosure (`SKILL.md` scannability, one-hop reference labels, no
     duplicated 3+ sentence blocks).
   - Centralized scripts only (`SCRIPT-001` enforced automatically by `check-skill`: no
     executable `.py`, `.ts`, `.js`, `.sh`, or `.bats` files inside `skills/<name>/`;
     non-executable templates use `.tmpl`).
   - Semantic prose forms and `TABLE-001` (no live Markdown tables).
4. Evaluate **instruction effectiveness** using this rubric:
   - **Token economy & bloat:** Flag boilerplate disclaimers (*"illustrative; not
     executed"*, *"grants no authority"*, *"no reader-comprehension measurement"*),
     repeated summaries, or word-count padding.
   - **Baseline-intelligence filter:** Flag explanations of language/tool basics an LLM
     already knows (e.g., Python 101 syntax) and brittle point-release pins (`uv 0.13.5`)
     where a feature threshold (`Python 3.12+`) belongs.
   - **Worker compatibility:** For `operation`/`delegated` skills, flag false-block traps
     (*"ask before editing"*, *"obtain separate authorization to read docs"*), excessive
     reporting ceremonies, or cross-skill ping-pong exceeding the worker's 2-doc budget.
   - **Actionability:** Flag missing concrete gotchas, missing contrastive examples, or
     stacked negative rules that should be positive directives.
5. Separate deterministic `check-skill` results from human/review judgment.
6. Publish one conformance report with findings, file/line evidence, severity, concrete
   fixes, and disposition (`PASS`, `PASS WITH FINDINGS`, or `FAIL`) to repository-root
   `.audit/<epoch-ms>-<slug>.md` (creating `.audit/` if absent; never overwriting an
   existing report). Do not use this destination for ordinary analyses; this operation
   produces only its conformance review report.

## Self-Validation

- The target skill workspace was not modified; only the report was written outside it.
- The conformance report is under repository-root `.audit/` with a clear `PASS`,
  `PASS WITH FINDINGS`, or `FAIL` disposition.
- Every finding cites a path, concrete evidence, severity, and bounded fix.
- Both automated gate output and instruction-effectiveness findings are reported cleanly.

## Expected Output

One evidence-linked report under repository-root `.audit/` grouped by automated gate
results, metadata/triggers, structure/disclosure, and instruction effectiveness, with a
final disposition.
