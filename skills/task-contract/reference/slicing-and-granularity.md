# Slicing and Granularity

Break work into cohesive, independently verifiable slices that scale cleanly to multi-file software engineering as well as research, configuration, and documentation tasks.

## Core Slicing Principle

One task represents **one cohesive outcome** that a single worker can hold in context, implement cleanly, verify locally, and leave in a working repository state.

- **Tasks own their local verification.** An implementation task runs its own unit tests, linter, and typecheck so the worker iterates through edit, test, and fix in one turn. Do not split "write function" from "run its unit tests" into separate serial workers.
- **Avoid both extremes.** Dumping a multi-subsystem feature into one giant task causes context overflow and tangled diffs; shattering one feature into verb-level micro-tasks ("read file", "add helper", "run test") causes cold-start thrash and broken feedback loops.
- **One immediate outcome per task.** `purpose` names the concrete deliverable or state change (e.g., *"Implement SQLite CacheStore with TTL eviction and unit tests"*), never a vague container (*"Finish caching"*).

## Concrete Split Triggers

Create a task boundary when any of these engineering triggers apply:

1. **Discovery or design before implementation.** Unknown repository state, architecture trade-offs, or external evidence will materially determine which files or contracts later tasks touch. Run a focused discovery task first and hand off its findings.
2. **Distinct module, layer, or subsystem seams.** A feature spans separate components connected by a clear interface (for example, core library/data layer, CLI/API wiring, schema/config migration, documentation). Give each seam its own task and lock the shared agreement in `planningContext.sharedContracts` and each task's `contracts`.
3. **Different owning `operation` skills.** Loaded `class: planning` skills define distinct domain boundaries (such as environment/dependency updates, source implementation, standalone audits, or packaging) owned by different specialized operations.
4. **Cross-task integration or end-to-end verification.** Multiple predecessor slices must be verified together (full test suite, end-to-end smoke test, build + import verification) beyond what each slice checked locally.
5. **Context budget or independent review/rollback boundaries.** A change touches many unrelated files or combines independent user goals that should be reviewed, retried, or reverted separately.

## When to Keep Work Together

Keep edits in one task when they implement one tightly coupled behavior change across 1–4 closely related files and share the same local verification suite — for example, adding a CLI flag, wiring it into the client method, and updating unit tests for both.

## Worked Examples

### 1. Focused Code Change (1 Task)

**Request:** Add a `--timeout` option to the HTTP client CLI and cover it with tests.

Keep as **one task** when the CLI option, client plumbing, and unit tests live in 2–3 well-understood files:
- `contracts`: `["CLI flag --timeout FLOAT (seconds, default 30.0, must be > 0)", "Client.fetch(..., timeout: float = 30.0)"]`
- `verification`: `["uv run pytest tests/test_cli.py tests/test_client.py -q", "uv run ruff check src/ tests/"]`

### 2. Multi-Layer Code Feature (3 Tasks)

**Request:** Add persistent SQLite caching for API lookups, wire it into the CLI with `--no-cache`, and verify end-to-end.

Split on clean architectural seams:
1. **`sqlite-cache-store`** — Implement `CacheStore` module + unit tests (`contracts`: exact class methods, TTL semantics, default DB path).
2. **`cli-cache-wiring`** (depends on `sqlite-cache-store`, handoff: `CacheStore` API in `src/cache.py`) — Integrate `CacheStore` into client + `--no-cache` CLI flag + CLI unit tests.
3. **`integration-verification`** (depends on `cli-cache-wiring`, handoff: full cache + CLI implementation) — Run full test suite, linter, typechecker, and CLI smoke test against a temporary cache path.

### 3. Unknown-First Investigation + Fix (2+ Tasks)

**Request:** Diagnose why nightly exports time out on large workspaces and fix the bottleneck.

1. **`diagnose-export-timeout`** — Profile/inspect export code and return concrete root-cause findings and fix scope under `## Deliverable`.
2. **`fix-export-bottleneck`** (or re-decompose if findings reveal a multi-module change) — Implement the targeted fix with regression tests and timing verification.

### 4. Non-Code Audit and Documentation (2 Tasks)

**Request:** Audit authentication middleware error handling and write a remediation guide.

1. **`audit-auth-error-handling`** — Inspect middleware files and return a structured finding list (`contracts`: file/line references, failure mode, severity).
2. **`write-remediation-guide`** (depends on `audit-auth-error-handling`, handoff: verified finding list) — Author `docs/auth-remediation.md` covering every audited finding (`contracts`: required sections and lint checks).

## Good vs. Bad Slices

- **Bad (verb micro-split):** Task 1 reads `src/parser.py`, Task 2 edits `src/parser.py`, Task 3 runs `pytest tests/test_parser.py`. Workers cannot iterate on test failures and waste turns re-loading context.
- **Bad (giant monolith):** One task rewrites the storage schema, migrates CLI commands, updates 3 docs, and runs end-to-end benchmarks. Failures force retrying unrelated work.
- **Good (vertical slice):** Task 1 implements storage schema + migration + storage unit tests; Task 2 updates CLI commands against the locked storage contract + CLI tests; Task 3 runs full suite + docs check.
