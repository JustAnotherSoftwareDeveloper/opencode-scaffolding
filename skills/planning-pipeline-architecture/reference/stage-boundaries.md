# Stage Boundaries

Pick the lightest stage that reduces real risk. Not every change needs a proposal, and not every proposal needs a separate `.plans/` workspace before execution.

## Choosing the Right Entry Point

- **Go straight to `orchestrator` (`.tasks/`)** when the scope is clear, requirements are already settled, and no durable design record is needed (for example, a focused bug fix, targeted refactor, or well-specified small feature).
- **Start with `generic-research` (`.research/`)** when external facts — library APIs, version compatibility, protocol specs, or prior art — could materially change the recommendation or options considered.
- **Start with `generic-analysis` (`.analysis/`)** when the problem itself is ambiguous, root cause is unknown, or multiple options need evaluation before committing to one direction.
- **Run `generic-audit` (`.audit/`)** when an explicit, read-only conformance or risk review is requested for a system, config, proposal, standalone plan, or other artifact not owned by a specialized auditor (`plan-audit` or `skill-reviewer`).
- **Start with `proposal` (`.proposals/`)** when the user wants a durable architectural/design record capturing the chosen direction, rejected alternatives, affected interfaces/invariants, and completion verification criteria before writing code or plans.
- **Start with `plan-writer` (`.plans/`)** when requirements or design docs already exist (standalone or from an accepted/`decision-ready` `PROPOSAL.md`) and you want a reviewable, human-editable task breakdown (`tasks.json` + `tasks.md`) preserved alongside its source documents before kicking off execution.

## Common Multi-Stage Paths

- **Uncertain design:** `generic-research` (if external facts matter) → `generic-analysis` → `proposal` → `plan-writer`.
- **Known problem, needs design sign-off:** `proposal` → `plan-writer` (→ optional `plan-audit` if requested).
- **Spec already settled, needs reviewable breakdown:** `plan-writer` standalone (no `PROPOSAL.md` required).
- **Ready to implement a plan or proposal:** Pass `.plans/<id>-<slug>/tasks.json` or `.proposals/<id>-<slug>/PROPOSAL.md` to `orchestrator`; `decomposer` (`breakdown-tasks`) re-verifies repository state and current skills and publishes a live `.tasks/<id>-<slug>.json` packet.

## What Does Not Cross Boundaries

- **`.plans/` is not an execution queue.** Publishing, editing, or auditing a plan never starts workers or modifies repository source files.
- **Readiness is not approval.** A `PROPOSAL.md` marked `review-ready` or `decision-ready` records evidence closure, not automatic execution sign-off.
- **Research discovers; analysis evaluates; audit verifies; proposal decides.** Keep `generic-research` focused on external evidence, `generic-analysis` on trade-offs/diagnosis, `generic-audit` on read-only criteria conformance, and `proposal` on a single concrete recommendation and implementation boundary.

## Offloading Deterministic Work To Scripts During Planning

When a proposal, plan, or task breakdown includes repeatable, well-understood mechanical work — such as schema validation, file scanning, batch formatting, path checks, or deterministic report generation — prefer offloading that step to a tested helper script rather than encoding a fragile prose checklist for workers to execute manually. Deterministic scripts improve reliability and cut token burn; consult `skill-architect -> script-offloading-and-ownership.md` for offload criteria, runtime escalation (Python default, Node ecosystem-only, Bash last resort), and two-step script-then-skill slicing.
