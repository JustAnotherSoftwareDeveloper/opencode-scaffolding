# OpenCode Configuration and Skills

A curated [OpenCode](https://opencode.ai) configuration, multi-agent setup,
56-skill engineering and workflow library, and centralized validation script
suite. Use it natively as your `~/.config/opencode` directory, or mount its 50
portable `SKILL.md` skills into Antigravity CLI, GitHub Copilot CLI, Claude
Code, OpenAI Codex CLI, Gemini CLI, and Cursor.

## What Is Included

- **Multi-agent OpenCode setup (`opencode.json` and `agents/`):** Six primary
  agents covering formal orchestration, lightweight delegation, upstream
  planning, direct execution, skill maintenance, and unrestricted work, backed
  by two specialized subagents (`decomposer` and `worker`).
- **56 structured skills (`skills/`):** Enterprise engineering guides and
  writers for Python, TypeScript, Java, and Kotlin (JVM and Android), an
  evidence-based planning/proposal/audit pipeline, Git/GitHub and Linux CLI
  references, and a skill-authoring toolkit.
- **Centralized deterministic CLIs (`scripts/`):** `uv`-managed Python tools
  (`check-skill`, `collect-skills`, `init-task-packet`, `plan-audit`,
  `render-task-markdown`, `validate-skill-meta`, `validate-task-structure`), a
  Bun/TypeScript Markdown linter (`lint-md`), and Bash 3.2 shell utilities, all
  gated at 100% unit test coverage.
- **Machine-checked contracts (`schemas/`):** Draft-07 JSON Schemas for
  canonical task packets (`task-packet.schema.json`) and worker result
  envelopes (`worker-result.schema.json`).
- **Optional local Ollama worker profiles (`modelfiles/`):** Modelfiles and an
  installer script for running local worker models via Ollama.

## Repository Layout

- `opencode.json` — OpenCode config with environment-driven model bindings,
  agent permission boundaries, Ollama provider definitions, and MCP servers.
- `.env.example` — Template of model and script-path environment variables
  consumed by `opencode.json` and script-backed skills.
- `agents/` — Prompt definitions for all primary agents and subagents.
- `skills/` — 56 `SKILL.md` workspaces; see [`skills/README.md`](skills/README.md)
  for the full index.
- `scripts/` — Centralized Python, Bun/TypeScript, and Bash helper workspaces;
  see [`scripts/README.md`](scripts/README.md).
- `schemas/` — Canonical JSON Schemas for task packets and worker reports.
- `LLM_HARNESS_INSTRUCTIONS.md` — Setup instructions for using these skills in
  other AI coding harnesses.
- `modelfiles/` — Optional Ollama Modelfiles for local worker execution.
- `plugins/` — Global plugin directory and documentation; see
  [`plugins/README.md`](plugins/README.md).
- `Makefile` — Single-entry verification targets for skills, Markdown linting,
  and all script runtimes.

## Quick Start for OpenCode

### Clone the Repository

Clone directly into OpenCode's global configuration directory so agent prompts,
schemas, and helper scripts resolve automatically:

```sh
git clone <repo-url> ~/.config/opencode
```

### Configure Model Environment Variables

`opencode.json` offloads all remote model selections and reasoning variants to
environment variables using OpenCode's `{env:VARIABLE_NAME}` substitution
syntax. Copy [`.env.example`](.env.example) to `.env` (gitignored), fill in
your provider/model IDs, and source it from your shell profile (`~/.bashrc`,
`~/.zshrc`, etc.):

```sh
cp ~/.config/opencode/.env.example ~/.config/opencode/.env
# Edit ~/.config/opencode/.env with your provider/model IDs, then load it in your shell:
set -a && source ~/.config/opencode/.env && set +a
```

Or export the variables directly in your shell profile:

```sh
export OPENCODE_MODEL="anthropic/claude-sonnet-4-5"
export OPENCODE_ORCHESTRATOR_MODEL="anthropic/claude-sonnet-4-5"
export OPENCODE_DECOMPOSER_MODEL="anthropic/claude-sonnet-4-5"
export OPENCODE_PLANNER_MODEL="openai/gpt-5.4"
export OPENCODE_WORKER_MODEL="openrouter/deepseek/deepseek-chat"
export OPENCODE_MODEL_VARIANT=""
```

Replace the example values with any `provider/model-id` pairs supported by your
authenticated OpenCode providers (`opencode auth login` or provider API keys):

- `OPENCODE_MODEL` — Default model inherited by `simple`, `delegator`,
  `skill-manager`, and `godmode`.
- `OPENCODE_ORCHESTRATOR_MODEL` — Supervisory model for `orchestrator`.
- `OPENCODE_DECOMPOSER_MODEL` — Task-breakdown model for `decomposer`.
- `OPENCODE_PLANNER_MODEL` — Reasoning model for `planner`.
- `OPENCODE_WORKER_MODEL` — Execution model for `worker` (often a faster or
  lower-cost coding model, or a local Ollama model such as `ollama/qwen`).
- `OPENCODE_MODEL_VARIANT` — Optional reasoning effort variant (such as `high`
  or `medium`). Leave empty if your chosen models do not support variants.

**Important:** OpenCode replaces unset `{env:VAR}` placeholders with an empty
string (`""`). Always export every model variable above in your shell before
starting OpenCode. If you run OpenCode as a managed background service, set
them on the service environment with `opencode service set env <KEY> <VALUE>`.
To layer machine-specific overrides without editing `opencode.json`, point
`OPENCODE_CONFIG` at a local override JSON file or use `OPENCODE_CONFIG_CONTENT`.

### Install Script Toolchains

Several planning, audit, and skill-management skills invoke helper CLIs under
`scripts/`. Install both runtimes to enable full validation:

- [`uv`](https://docs.astral.sh/uv/) for `scripts/python/`
- [`bun`](https://bun.sh/) for `scripts/node/`

Dependencies install automatically on first `uv run` invocation. For the Bun
workspace, install dependencies once:

```sh
bun install --cwd ~/.config/opencode/scripts/node
```

### Optional Local Providers and MCP Servers

- **Ollama worker models:** `opencode.json` defines an `ollama` provider
  pointing at `http://localhost:11434/v1` with tuned local worker profiles. Run
  `./modelfiles/install-all.sh` if you want to create those local models in
  Ollama, then set `OPENCODE_WORKER_MODEL="ollama/qwen"` (or another installed
  profile).
- **MCP servers:** `opencode.json` includes remote MCP endpoints (`context7`,
  `deepwiki`, `exa`) plus optional local servers (`playwright`, `serena`)
  resolved relative to `{env:HOME}/.config/opencode`. Run `npm install` in
  `~/.config/opencode` if you want local Playwright MCP, or disable unused
  servers in a local `OPENCODE_CONFIG` override file with `"enabled": false`.

## Agents

Select the primary agent that matches the level of structure your task needs.
`orchestrator` is the default primary agent in `opencode.json`.

### Primary Agents

- `orchestrator` — Read-only supervisor for multi-step work. Delegates formal
  `.tasks/*.json` decomposition to `decomposer`, displays the task plan, and
  dispatches `worker` subagents serially while validating every report against
  `schemas/worker-result.schema.json`.
- `delegator` — Delegation-first hybrid agent. Offloads context-heavy research,
  audits, and multi-file slices to `worker` subagents without creating
  `.tasks/` files, while handling small lookups, glue edits, and synthesis
  inline.
- `planner` — Upstream engineering planning agent without code-execution
  subagents. Composes research (`.research/`), analysis (`.analysis/`),
  decision proposals (`.proposals/`), source-preserving task plans (`.plans/`),
  and optional read-only audits (`.audit/`).
- `simple` — Direct general-purpose agent with subagents disabled. Loads
  relevant skills and completes tasks end to end in one conversation.
- `skill-manager` — Direct agent specialized for authoring, reviewing,
  refactoring, and validating skills and helper scripts in this repository.
- `godmode` — Unrestricted general-purpose agent with full tool access, free
  skill composition, direct execution, and delegation.

### Subagents

- `decomposer` (hidden) — Runs `breakdown-tasks` with repository inspection and
  planning skills to publish validated `.tasks/*.json` packets for
  `orchestrator`.
- `worker` — Execution-first subagent that runs one delegated task packet,
  verifies changes within scope, and returns a schema-valid hybrid report.

## Skills Overview

Skills are loaded on demand through progressive disclosure, so only matching
skills enter context. Broad capability areas include:

- **Enterprise language stacks (Python, TypeScript, Java, Kotlin JVM, and
  Android Kotlin):** Each stack pairs a domain-planning router, an operational
  writer skill, and dedicated passive guides for style, architecture, tooling,
  and testing.
- **Planning, research, and audit pipeline:** Evidence-grounded workflows for
  `.research/`, `.analysis/`, `.proposals/`, `.plans/`, and `.audit/`
  artifacts with machine-verified schemas and Markdown linting.
- **Git, GitHub, Linux, and Markdown craft:** Multi-line commit conventions,
  GitHub repository provisioning and hardening via `gh`, GNU/Linux CLI
  conventions, and concise technical writing rules.
- **Skill authoring and script engineering:** Rules, templates, reviewers, and
  Python/Bun/Bash script writers for maintaining this library.
- **OpenCode orchestration checklists:** Internal dispatch, clarification, and
  task-display skills used by `orchestrator` and `delegator`.

Browse the complete categorized catalog in [`skills/README.md`](skills/README.md).

## Using Skills with Other AI Tools

The 50 portable skills work directly in other AI coding clients that follow the
`SKILL.md` standard (excluding the 6 OpenCode-only orchestration skills):

- **Antigravity CLI (`agy`):** Declarative `~/.gemini/config/skills.json` or
  `.agents/skills.json` with `entries` and `exclude` — no symlinks needed.
- **GitHub Copilot CLI:** `~/.copilot/skills/` or `~/.agents/skills/` (project:
  `.github/skills/` or `.agents/skills/`).
- **Claude Code:** `~/.claude/skills/` (project: `.claude/skills/`).
- **OpenAI Codex CLI:** `~/.codex/skills/` or `~/.agents/skills/` (project:
  `.codex/skills/` or `.agents/skills/`).
- **Gemini CLI:** `~/.gemini/skills/` or `~/.agents/skills/` (project:
  `.gemini/skills/` or `.agents/skills/`).
- **Cursor and other `agentskills.io` clients:** `~/.cursor/skills/` or
  `~/.agents/skills/` (project: `.cursor/skills/` or `.agents/skills/`).

Read [`LLM_HARNESS_INSTRUCTIONS.md`](LLM_HARNESS_INSTRUCTIONS.md) for
copy-pasteable setup commands, Antigravity `skills.json` manifests, selective
language-stack installation, and `OPENCODE_SCRIPTS_*` path overrides.

## Verification and Maintenance

Run repository quality gates from the root directory:

```sh
make validate-skill-meta                 # Validate SKILL.md frontmatter across all skills
make check-skill SKILL=skills/<name>     # Validate one skill workspace and lint its Markdown
make lint-md MD=README.md                # Lint a single Markdown file
make check-scripts                       # Run Python, Bun/Node, and Shell lint, types, and 100% unit tests
```

## License

This repository is licensed under a **Personal Use Only License**. See
[`LICENSE`](LICENSE) for full terms, restrictions on commercial,
organizational, redistribution, and AI/ML training uses, and permission contact
details.
