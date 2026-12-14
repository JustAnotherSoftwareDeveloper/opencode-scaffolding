# Slicing and Granularity

Break requests into cohesive, independently verifiable slices that scale cleanly to real multi-file software engineering as well as research, config, and documentation work.

## Core Slicing Principle

One task should represent **one cohesive engineering outcome** that a single worker can hold in context, implement cleanly, verify locally, and leave in a working repository state.

- **Tasks own their local verification.** An implementation task includes running its own unit tests, linter, and typecheck so the worker can iterate through edit, test, and fix in a single turn. Do not split "write function" from "run its unit tests" into separate serial workers.
- **Avoid both extremes.** Do not dump an entire multi-subsystem feature into one giant task (causes context bloat and tangled diffs), and do not shatter a single feature into trivial verb-level micro-tasks (causes cold-start thrash and broken feedback loops).

## When to Split Into Separate Tasks

Create a task boundary when any of these concrete engineering triggers apply:

1. **Discovery or design before implementation.** When unknown repository state, architecture trade-offs, or external evidence will materially determine which files or contracts later tasks must touch, run a focused discovery/design task first and hand off its findings.
2. **Distinct module, layer, or subsystem seams.** When a feature spans separate components connected by a clear contract (e.g., core data/library layer, CLI/API wiring, configuration/migrations, documentation), give each seam its own task and state the exact shared agreements in `planningContext.sharedContracts` and each task's `contracts`.
3. **Different owning `operation` skills.** Follow the domain boundaries from loaded `class: planning` skills (for example, separating dependency/environment updates, source implementation, standalone quality audits, or packaging when each belongs to a different specialized operation skill).
4. **Cross-task integration or end-to-end verification.** Add a dedicated final verification task when multiple predecessor slices must be verified together (full test suite, end-to-end smoke test, build + import check) beyond what each individual slice could verify in isolation.
5. **Context budget or independent review/rollback boundaries.** If a change touches many unrelated files or combines two independent user goals that should be accepted or reverted separately, split them.

## Writing High-Signal Packet Fields

- **`planningContext.assumptions`:** Record concrete defaults adopted during decomposition (e.g., *"Reuse existing Click error exit code 2 for invalid flags"*) so the orchestrator can confirm risky ones with the user before dispatching workers.
- **`planningContext.sharedContracts` & task `contracts`:** Spell out exact cross-task agreements so later workers do not guess or drift — function/type signatures, module exports, CLI flags, exit codes, JSON schema keys, file paths, or required report headings.
- **`context`:** Include observed repository patterns (existing helpers, test layout, commands) plus explicit **non-goals / out-of-scope boundaries** so workers do not refactor unrelated code.
- **`dependencies`:** Every dependency names both `taskId` and the concrete `handoff` consumed (file path, exported symbol, schema shape, or finding). List file handoffs in the consumer's `filesToRead`.
- **`verification`:** Specify concrete, runnable commands and observable assertions (e.g., `uv run pytest tests/test_parser.py -q`, `ruff check src/parser.py`).

## Worked Examples

### 1. Focused Code Change (1 Task)

**Request:** Add a `--timeout` option to the HTTP client CLI and cover it with tests.

Keep as **one task** when the CLI option, client plumbing, and targeted unit tests live in 2–3 well-understood files:
- `contracts`: `["CLI flag --timeout FLOAT (seconds, default 30.0, must be > 0)", "Client.fetch(..., timeout: float = 30.0)"]`
- `verification`: `["uv run pytest tests/test_cli.py tests/test_client.py -q", "uv run ruff check src/ tests/"]`

### 2. Multi-Layer Code Feature (3–4 Tasks)

**Request:** Add persistent SQLite caching for API lookups, wire it into the CLI with `--no-cache`, and verify end-to-end.

Split on clean architectural seams:
1. **`sqlite-cache-store`** — Implement `CacheStore` module + unit tests (`contracts`: exact class methods, TTL semantics, DB path default).
2. **`cli-cache-wiring`** (depends on `sqlite-cache-store`, handoff: `CacheStore` API in `src/cache.py`) — Integrate `CacheStore` into client + `--no-cache` CLI flag + CLI unit tests.
3. **`integration-verification`** (depends on `cli-cache-wiring`, handoff: full cache + CLI implementation) — Run full test suite, linter, typechecker, and CLI smoke test against a temp cache path.

### 3. Unknown-First Investigation + Implementation (2+ Tasks)

**Request:** Diagnose why nightly exports time out on large workspaces and fix the bottleneck.

1. **`diagnose-export-timeout`** — Profile/inspect export code and produce concrete root-cause findings + proposed fix scope under `## Deliverable`.
2. **`fix-export-bottleneck`** (or re-decompose if findings reveal a multi-module fix) — Implement the targeted fix with regression tests and benchmark verification.

### 4. Non-Code Analysis and Documentation (2 Tasks)

**Request:** Audit authentication middleware error handling and write a remediation guide.

1. **`audit-auth-error-handling`** — Inspect middleware files and return a structured finding list (`contracts`: file/line references, failure mode, severity).
2. **`write-remediation-guide`** (depends on `audit-auth-error-handling`, handoff: verified finding list) — Author `docs/auth-remediation.md` covering every audited finding (`contracts`: required sections and lint compliance).
