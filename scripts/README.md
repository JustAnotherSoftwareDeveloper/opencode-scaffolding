# Centralized Scripts Workspaces (`scripts/`)

All deterministic helper scripts for OpenCode skills and orchestration workflows live exclusively under `scripts/` — never inside `skills/<name>/` or ad-hoc folders (enforced automatically by `check-skill` rule `SCRIPT-001`; non-executable starter templates use `.tmpl`).

## Runtime Workspaces & Escalation Ladder

1. **`scripts/python/` (Default — `uv` + Hatchling + Click):**
   - Grouped `src/{lib,cli}` layout: expansive, shared-by-default capability packages (`src/lib/<capability>/__init__.py` with `__all__` + `src/lib/shared/`) and thin registered Click adapters (`src/cli/<snake_name>.py`).
   - Registered CLIs: `check-skill`, `collect-skills`, `init-task-packet`, `plan-audit`, `render-task-markdown`, `validate-skill-meta`, `validate-task-structure`.
2. **`scripts/node/` (Ecosystem-only — Bun + TypeScript + `cleye`):**
   - Used only when core logic requires npm/JS ecosystem APIs (`remark`, `mdast`, TypeScript/AST tooling).
   - Grouped `src/{lib,cli}` layout (`src/lib/<capability>/index.ts` explicit named re-exports + strictly domain-neutral `src/lib/shared/`) and unit-testable `src/cli/` adapters (`lint-md.ts`).
3. **`scripts/shell/` (Last resort — thin `Makefile`-driven macOS Bash 3.2):**
   - Thin executable wrappers in `src/` (≤ 150 lines) backed by minimal `lib/shared/common.sh` (`EXIT_*`, `die`/`err`/`info`, `require`, `register_cleanup`) and unified Bats tests in `tests/`.

## Script-Root Override Precedence

All three runtimes follow the same three-tier override order:

1. Non-empty `OPENCODE_SCRIPTS_PYTHON`, `OPENCODE_SCRIPTS_NODE`, or `OPENCODE_SCRIPTS_SHELL` environment variable (`env-var`).
2. Project-local `<project-root>/.opencode/scripts/<runtime>` when that directory exists (`project-local`).
3. Global fallback `~/.config/opencode/scripts/<runtime>` (`global`).

## Invocation Patterns

- **Python CLI against caller's workspace CWD** (preserves `.tasks/`, `.plans/`, `.audit/` paths):
  ```sh
  uv run --project ~/.config/opencode/scripts/python <entry-point> [args]
  ```
- **Python workspace checks / tests** (changes CWD to `scripts/python/`):
  ```sh
  uv run --directory ~/.config/opencode/scripts/python pytest -q
  ```
- **Bun + TypeScript:**
  ```sh
  bun run --cwd ~/.config/opencode/scripts/node lint:md -- <target>
  bun ~/.config/opencode/scripts/node/src/cli/lint-md.ts <target>
  ```
- **Shell via Make:**
  ```sh
  make -C ~/.config/opencode/scripts/shell run-<name>
  ```

## Verification Gates (100% Unit Coverage Across All Runtimes)

Run from the repository root:

```sh
make check-scripts       # Runs check-python, check-node, and check-shell
make check-python        # ruff format/check, pyright, 100% unit pytest coverage, full pytest
make check-node          # tsc --noEmit, biome check src/ tests/, 100% unit Bun coverage, full test
make check-shell         # shellcheck, shfmt -d, bats, 100% bashcov line coverage
make validate-skill-meta # Sweep SKILL.md frontmatter across all skills
make check-skill SKILL=skills/<name>
```
