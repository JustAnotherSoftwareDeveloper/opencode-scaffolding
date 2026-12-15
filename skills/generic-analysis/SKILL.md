---
name: generic-analysis
description: "Use when analyzing an ambiguous problem, incident, system, artifact, or set of options to produce an evidence-calibrated assessment persisted under .analysis/."
selection:
  role: owner
  tags:
    actions: [analyze, assess, diagnose, evaluate]
    inputs: [problem, incident, artifact, system state, decision options]
    outputs: [evidence-calibrated analysis]
    topics: [root cause, trade-offs, risk, failure modes, cross-domain reasoning]
    constraints: [exploratory assessment, no silent implementation]
  use_when:
    - "a problem, incident, system, dataset, artifact, or option set needs evidence-calibrated analysis and next actions"
    - "user-supplied or local materials need synthesis and evaluation without external web discovery"
  not_for:
    - "discovering external docs or prior art without recommendations (generic-research owns that)"
    - "independent read-only audit or conformance reports under .audit/ (generic-audit, plan-audit, or skill-reviewer)"
    - "authoring a durable decision proposal with an implementation spec (proposal owns that)"
    - "executing changes or applying fixes directly (generic-executor or a specialized writer owns that)"
class: operation
---

# Generic Analysis

Produce an evidence-calibrated assessment of an ambiguous or cross-domain problem—across software, Linux/system operations, infrastructure, data, workflows, configurations, or general decisions—and persist one durable analysis document at `$CWD/.analysis/<epoch-ms>-<slug>.md`.

Keep analysis distinct from execution and formal audits: do not modify the analyzed subject unless the request explicitly includes implementation, and route formal read-only conformance/review reports to `generic-audit` (or a specialized auditor such as `plan-audit` or `skill-reviewer`).

## Normalize Input

Extract the question or decision under analysis, supplied materials, target environment or scope, constraints, and what kind of conclusion would actually change what happens next.

- **Interactive sessions (`planner` or direct use):** Ask one focused question only when a missing fact or constraint would materially change the conclusion.
- **Non-interactive packets (`worker`):** Never call `question`. Treat missing material facts as explicit unknowns in the analysis, or return `BLOCKED` if the analysis cannot produce a meaningful conclusion without them.

## Procedure

1. **Frame the question and decision criterion.** Rewrite vague requests into a concrete, testable question and state what evidence would settle it using [Framing And Evidence](reference/framing-and-evidence.md).
2. **Select 1–2 primary analytical lenses.** Pick only the guides that match the problem rather than applying every lens mechanically:
   - [Root Cause And Systems](reference/root-cause-and-systems.md) — Incidents, failures, operational/CLI bugs, performance bottlenecks, queueing, and second-order interactions.
   - [Options And Trade-Offs](reference/options-and-tradeoffs.md) — Comparing alternatives, feasibility, reversibility, impact, and assumption sensitivity.
   - [Risk And Failure Modes](reference/risk-and-failure-modes.md) — Pre-mortems, failure paths, blast radius, trust/security exposure, and control design.
   - [Artifact And Data Inspection](reference/artifact-and-data-inspection.md) — Inspecting configs, logs, datasets, documents, policies, CLI outputs, specs, or code for defects, drift, and requirement gaps.
3. **Inspect primary evidence directly.** Read the relevant files, logs, command outputs, configs, data samples, or supplied sources first. Gather only evidence that can actually move the conclusion. Cite exact locations, commands, or inputs; separate **Observed**, **Inferred**, **Assumed**, and **Unknown**.
4. **Build and stress-test the model.** Connect evidence to a causal or comparative conclusion, then actively try to falsify it: steelman the strongest alternative explanation or competing option, check boundary conditions, and note the exact observation that would reverse your verdict.
5. **Calibrate confidence and prioritize next actions.** Assign a calibrated confidence level (`High`, `Moderate`, or `Low`) tied to concrete criteria and name the smallest reversible next step or missing measurement that resolves remaining uncertainty.
6. **Draft and persist under `$CWD/.analysis/`.**
   - **Prose quality:** Before drafting, load `markdown-writing-guide` via the `skill` tool (in `worker`, record it in `skillsLoaded.documentation` and `deviations` if not pre-declared) and apply `markdown-writing-guide -> reference/writing-quality.md` while keeping the six-section order intact.
   - Write one new file at `$CWD/.analysis/<unix-epoch-milliseconds>-<summary-slug>.md` (creating `$CWD/.analysis/` when absent; never overwriting an existing file) using [Analysis Format](reference/analysis-format.md).
7. **Return the result.** Return the relative path to the created analysis document together with a brief direct summary of the conclusion and confidence level (inside `## Deliverable` when running in `worker`).

## Boundaries

- Run one disciplined reasoning pass; do not delegate subagents or mutate the system being analyzed.
- Anchor every material claim in directly inspected evidence or label it explicitly as an assumption or unknown.
- Route formal read-only audit/review reports to `generic-audit` (or a specialized auditor) rather than repurposing `.analysis/` as an audit report or writing to `.audit/` from this skill.

## Self-Validation

- [ ] The question, scope, and decision criterion are explicit and free of baked-in conclusions.
- [ ] Every material claim distinguishes direct observation from inference, assumption, or unknown and cites exact evidence.
- [ ] The strongest credible alternative or counter-explanation was tested fairly rather than dismissed.
- [ ] Confidence is calibrated (`High` / `Moderate` / `Low`) with explicit flip conditions.
- [ ] The file exists at a new path under `$CWD/.analysis/<epoch-ms>-<slug>.md` with all six required sections (`Question`, `Scope`, `Evidence`, `Analysis`, `Conclusion`, `Next Actions`).

## References

- [Framing And Evidence](reference/framing-and-evidence.md) — Problem framing, epistemic evidence tiers, steelmanning/falsification, confidence calibration, and analytical traps.
- [Root Cause And Systems](reference/root-cause-and-systems.md) — Causal chains, timelines, counterfactual testing, bottleneck diagnosis, and feedback loops.
- [Options And Trade-Offs](reference/options-and-tradeoffs.md) — Non-leading criteria, status-quo baseline, reversibility, blast radius, and sensitivity testing.
- [Risk And Failure Modes](reference/risk-and-failure-modes.md) — Failure paths, detectability, single points of failure, trust boundaries, and control selection.
- [Artifact And Data Inspection](reference/artifact-and-data-inspection.md) — Systematic review of configs, logs, datasets, documents, CLI outputs, requirements, and code.
- [Analysis Format](reference/analysis-format.md) — Required `.analysis/<epoch-ms>-<slug>.md` structure, naming rules, and worked high-signal example.
