# Plan Audit Check Rules

A plan audit separates **deterministic verification** (proven mechanically by `scripts/plan_audit.py`) from **semantic engineering review** (evaluated by the auditing agent using `task-contract`). Both contribute structured findings to the three check families below.

## 1. Proposal Compliance

### Deterministic (`scripts/plan_audit.py`)
- `PROPOSAL.md` has valid YAML frontmatter with required fields (`title`, `slug`, `created`, `created-at`, `status`, `readiness`, `source-documents`), valid `readiness` (`not-ready`, `review-ready`, `decision-ready`), and non-empty `status`.
- Canonical eight H2 sections exist once in order, and any optional H2 appears only between `Questions` and `Options Considered`.
- `source-documents` reconciles 1:1 with internal links under `## Sources`, and every declared source file exists as a regular file inside `proposalDir`.
- No readiness conflict: a `decision-ready` proposal with an unresolved blocking `Evidence Gap:` fails (`PC-READINESS-CONFLICT`).
- Byte-for-byte source integrity: copied sources (and copied `PROPOSAL.md`) present in `planDir` match `proposalDir` by SHA-256 (`PC-SOURCE-DRIFT` on any mismatch).

### Semantic (Agent Review)
Hunt for concrete planning failures that regexes miss:
- **Dropped requirements or invariants:** An affected component, compatibility rule, or failure mode from `Implementation Details` has no task covering it.
- **Dropped verification criteria:** An observable check from `Verification Criteria` is missing from both task-level `verification` and any integration verification task.
- **Silent scope creep:** Tasks write files or introduce behavior outside the proposal's recommendation and stated non-goals.
- **Lost uncertainty labels:** An `Assumption:`, `Evidence Gap:`, or `Open Question:` in `PROPOSAL.md` disappeared or was silently rewritten as a settled fact in `tasks.json`.

## 2. Task Structure, Slicing, and Dependencies

### Deterministic (`scripts/plan_audit.py`)
- `tasks.json` passes `~/.config/opencode/schemas/task-packet.schema.json` validation cleanly.
- Every `taskId` is unique.
- `dependencies` forms a valid acyclic DAG: every referenced `taskId` exists in the packet, with no self-dependencies or cycles.
- Predecessor-read traceability: whenever a predecessor task declares `filesToWrite`, each dependent task's `filesToRead` covers at least one matching path/pattern (unless the handoff is explicitly non-file output).
- `tasks.md` parity (when present): every `taskId` and `purpose` from `tasks.json` appears in order in `tasks.md`.

### Semantic (Agent Review per `task-contract`)
- **Cohesive vertical slices:** Flag both extremes — verb-level micro-splits (e.g., splitting "edit function" from "run its unit tests" across separate workers) and bloated multi-subsystem monoliths that cannot be verified or retried cleanly.
- **Concrete contracts and verification:** Flag vague `contracts` (*"follow conventions"*), ungrounded/invented file paths, or unrunnable `verification` (*"ensure it works"*).
- **Usable handoffs:** Flag placeholder `handoff` text (*"prior work"*) or missing shared-write serialization (two unrelated tasks writing the same file without a dependency edge).

## 3. Skill Assignment

### Deterministic (`scripts/plan_audit.py`)
- Fresh `collect-skills --class operation --class documentation` runs cleanly (fail-closed `BLOCKED` on failure or malformed output).
- Every task lists 1–3 unique skill names, all exact winners in the fresh collector array whose `SKILL.md` files exist and match `name` and `class`.
- Exact class composition: **exactly one** `class: operation` owner plus **zero to two** `class: documentation` skills. Zero owners, multiple owners, or any `planning` / `inline` / `delegated` skill fails.

### Semantic (Agent Review per `task-contract`)
- **Wrong operation owner:** Using `generic-executor` when a specialized operation skill clearly owns the workflow (e.g., `proposal`, `skill-factory`, `python-test-writer`), or assigning a specialized skill whose contract does not match the task's actual outcome.
- **Noise or missing documentation skills:** Assigning `markdown-writing-guide` to mechanical non-prose edits, or omitting a clearly needed domain/contract guide (such as `task-contract` on a `plan-writer` task).
