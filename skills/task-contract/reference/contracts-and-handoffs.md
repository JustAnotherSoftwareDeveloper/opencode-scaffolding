# Contracts and Handoffs

Every field in `~/.config/opencode/schemas/task-packet.schema.json` exists to prevent workers from guessing, drifting, or clobbering each other's work. Populate each field with observed repository facts and concrete agreements.

## Packet-Level `planningContext`

- **`planningSkills`:** Exact names of every `class: planning` skill loaded during decomposition or planning. Leave empty only when no planning skill applies. Never put a `class: planning` skill into a task's `skills` array.
- **`assumptions`:** Concrete defaults adopted because the request or sources left them unspecified (for example, *"Reuse existing Click exit code 2 for invalid flags"*). Keep assumptions visible so the orchestrator or user can confirm risky ones before execution.
- **`sharedContracts`:** Cross-task invariants, data shapes, flags, file layouts, or conventions that two or more tasks must honor consistently.

## Per-Task Contract Fields

- **`taskId`:** Short, stable kebab-case or identifier slug naming the slice (`sqlite-cache-store`, `cli-cache-wiring`). Dependencies reference `taskId`, never array indices.
- **`context`:** Observed repository patterns (existing helpers, test layout, build/lint commands), fixed upstream decisions, and explicit **non-goals / out-of-scope boundaries** so workers do not refactor unrelated code.
- **`contracts`:** Concrete interfaces or invariants this task honors or exposes — function/type signatures, module exports, CLI flags and exit codes, JSON schema keys, file paths, or required document sections. Leave as `[]` only when no concrete contract applies.
- **`filesToRead`:** Minimum starting files the worker must read first, including every consumed predecessor file artifact and relevant copied source documents. Purposeful task-related discovery remains permitted.
- **`filesToWrite`:** Suggested file paths or bounded glob patterns (`src/cache/*.py`). Never leave two independent tasks writing the same file without an explicit dependency edge serializing them.
- **`executionInstructions`:** 1–10 concrete, ordered steps (`{ step, action, verification? }`) grounded in actual files and symbols, not generic boilerplate ("understand the codebase", "make sure it works").
- **`verification`:** Runnable commands with working directory context (for example, `uv run --directory scripts/python pytest tests/test_cache.py -q`) or concrete observable checks with clear pass thresholds (exact exit code, zero lint diagnostics, expected file presence). Never write vague checks like *"verify everything works"*.
- **`expectedOutput`:** Exact shape or content required under the worker report's `## Deliverable` section (file path, summary structure, or finding list) so downstream consumers and reviewers can verify completion directly.

## Dependencies and Usable Handoffs

A dependency expresses ordering and an explicit handoff: `{ "taskId": "<predecessor>", "handoff": "<artifact, symbol, schema, or finding consumed>" }`.

- **No handoff by gesture:** Never write `"handoff": "prior work"`. Name the exact file, exported API, schema, or deliverable the consumer needs.
- **Mirror file handoffs in `filesToRead`:** Whenever a predecessor writes a file that a dependent task reads or modifies, include that path in the dependent task's `filesToRead`.
- **Serialize shared writes:** If Task B modifies a file created or edited by Task A, Task B must declare a dependency on Task A and list that file in `filesToRead`.
- **Keep the graph acyclic:** Every `dependencies[].taskId` must point to an existing earlier task in the same packet with no self-dependencies or cycles.

## Good vs. Weak Field Examples

- **Weak `contracts`:** `["Follow project conventions"]`
- **Strong `contracts`:** `["init-task-packet --output-file PATH writes atomically without overwriting existing files and exits 2 if combined with --output-dir"]`
- **Weak `verification`:** `["Run tests and check formatting"]`
- **Strong `verification`:** `["uv run --directory scripts/python pytest tests/integration/test_task_packets_clis.py -q passes with 0 failures", "uv run --directory scripts/python ruff check src/cli/init_task_packet.py exits 0"]`
