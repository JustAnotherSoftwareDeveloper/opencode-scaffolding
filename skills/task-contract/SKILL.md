---
name: task-contract
description: "Use as the shared semantic contract for slicing requests into cohesive, verifiable task packets, authoring cross-task contracts and handoffs, assigning skills, and preserving source traceability."
selection:
  role: reference
  tags:
    actions: [reference, guide]
    inputs: [task packet, user request, source documents]
    outputs: [shared task-packet semantics]
    topics: [task slicing, granularity, contracts, dependencies, skill assignment, traceability]
    constraints: [passive reference, schema-aligned]
  use_when:
    - decomposing a request into .tasks/ packets or authoring/auditing a .plans/ task packet
  not_for:
    - executing a task packet directly
    - validating JSON schema structure mechanically
  supports: [breakdown-tasks, plan-writer, plan-audit]
class: documentation
---

# Task Contract

Shared semantic companion to `~/.config/opencode/schemas/task-packet.schema.json`. Both live decomposition (`breakdown-tasks`), durable planning (`plan-writer`), and plan review (`plan-audit`) follow these rules so `.tasks/*.json` and `.plans/*/tasks.json` use the exact same slicing, contract, skill-assignment, and traceability model.

## Reference Files

- [Slicing and Granularity](reference/slicing-and-granularity.md) — Cohesive vertical slices, local verification ownership, concrete split triggers, and worked code and non-code examples.
- [Contracts and Handoffs](reference/contracts-and-handoffs.md) — Authoring `planningContext`, per-task `contracts`, explicit non-goals, `dependencies` handoffs, and write-target discipline.
- [Skill Assignment](reference/skill-assignment.md) — Assigning one `class: operation` owner plus zero to three `class: documentation` skills from exact collector winners.
- [Traceability](reference/traceability.md) — Preserving `Source-derived:`, `Proposal-derived:`, `Assumption:`, `Evidence Gap:`, and `Open Question:` context across stages.
