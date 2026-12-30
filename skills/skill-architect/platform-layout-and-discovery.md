# Platform Layout And Discovery

Canonical directory layout for OpenCode skill workspaces and centralized script roots.

## Skill Workspace Layout (Zero Executable Scripts)

Each skill lives in its own lowercase, hyphenated directory whose name matches the
frontmatter `name` field:

- Global skills: `~/.config/opencode/skills/<name>/SKILL.md`
- Project-local skills: `.opencode/skills/<name>/SKILL.md` (OpenCode also discovers
  `.claude/skills/<name>/SKILL.md`)
- Optional supporting directories inside a skill: `reference/`, `templates/` (`.tmpl`
  non-executable templates only), `schemas/`, `snippets/`, `examples/`, `fixtures/`.

Skill directories contain Markdown, metadata, schemas, and fixtures only. Executable
script files (`.py`, `.ts`, `.js`, `.mjs`, `.cjs`, `.sh`, `.bash`, `.bats`) belong
exclusively under centralized `scripts/{python,node,shell}/`, never inside
`skills/<name>/`, `skills/<name>/scripts/`, `agents/`, or ad-hoc repo directories (see
[Script Offloading And Ownership](script-offloading-and-ownership.md)).

## Centralized Script Workspaces

All executable helper scripts live under the repository's centralized `scripts/` tree so
package management, shared libraries, linters, typecheckers, and 100% unit-coverage gates
stay unified:

- **Python (default):** `scripts/python/` — `uv` + hatchling workspace with
  `src/{lib,cli}` (cohesive `src/lib/<capability>/__init__.py` packages, thin per-CLI
  `src/cli/<snake_name>.py`, and `src/cli/runtime.py`) and `tests/`.
- **Bun/TypeScript (ecosystem-only):** `scripts/node/` — Bun/TypeScript workspace
  with `src/{lib,cli}` (`src/lib/<capability>/index.ts`, `src/lib/shared/index.ts`, thin
  per-CLI `src/cli/<kebab-name>.ts`) and `tests/`.
- **Bash (last resort):** `scripts/shell/` — thin `Makefile`-driven macOS Bash 3.2
  workspace with `src/<kebab-name>.sh`, minimal `lib/shared/common.sh`, and unified
  `tests/`.

## Script-Root Override Precedence

When resolving a runtime script root across global and project-local contexts, all three
runtimes follow the same uniform three-tier precedence:

1. Non-empty `OPENCODE_SCRIPTS_PYTHON`, `OPENCODE_SCRIPTS_NODE`, or
   `OPENCODE_SCRIPTS_SHELL` environment variable (`env-var`).
2. Project-local `<project-root>/.opencode/scripts/<runtime>` when that directory exists
   (`project-local`, where `<project-root>` is the explicit target or current working
   directory).
3. Global centralized root `~/.config/opencode/scripts/<runtime>` (`global`).
