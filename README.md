# opencode-scaffolding

An [OpenCode](https://opencode.ai) configuration, multi-agent workflow setup,
and 57-skill engineering library backed by deterministic validation scripts and
JSON Schemas.

Use the whole repository as your `~/.config/opencode` directory, or plug the 51
portable `SKILL.md` skills into Antigravity CLI, GitHub Copilot CLI, Claude
Code, OpenAI Codex CLI, Gemini CLI, or Cursor.

## Why this exists

Unstructured coding-agent sessions break down in predictable ways: context
windows fill up with exploratory file reads, architectural conventions drift
between prompts, planning bleeds into premature code edits, and agents claim
verification passes without running checks.

This repository tackles those failure modes with three layers:

1. **Separated agent roles** so planning, task breakdown, supervision, and
   implementation do not compete for the same context window or permissions.
2. **Versioned, on-demand skills** encoding concrete style, architecture,
   tooling, testing, and operational standards rather than repeating giant
   system prompts.
3. **Deterministic CLIs and JSON Schemas** that validate task packets, worker
   reports, plan snapshots, skill metadata, and Markdown structure mechanically
   instead of asking an LLM to eyeball them.

## How the workflow fits together

Work in OpenCode splits into upstream planning (producing durable artifacts)
and execution (ranging from formal supervised packets down to a plain
single-agent session):

```text
Upstream planning (planner)
  .research/ -> .analysis/ -> .proposals/ -> .plans/ (tasks.json + tasks.md)
                                                |
                                                v (optional read-only review)
                                             .audit/

Formal execution (orchestrator - default)
  request / .plans/ -> decomposer (.tasks/*.json) -> worker (1 at a time) -> verified synthesis

Lightweight hybrid execution (delegator)
  request -> quick lookups & small edits inline
          -> research / audits / multi-file slices -> worker (in memory, no .tasks/)

Direct execution (simple / skill-manager / godmode)
  request -> load matching skills -> execute & verify in one session
```

Because `opencode.json` maps models by role through environment variables, you
can pair a strong reasoning model for `planner`, `orchestrator`, and
`decomposer` with a faster, cheaper, or local Ollama model for `worker`
execution.

## Agents

Six primary agents cover different levels of structure, backed by two
subagents:

### Primary agents

- `orchestrator` *(default)* — Read-only supervisor for larger or multi-step
  changes. Hands task slicing to `decomposer`, checks assumptions and contracts
  against the repo, presents the task summary, and dispatches `worker`
  subagents serially while validating every report against
  `schemas/worker-result.schema.json`.
- `delegator` — Delegation-first hybrid agent for day-to-day work when formal
  `.tasks/*.json` packets feel heavy. Keeps the main conversation clean by
  sending web research, audits, broad codebase discovery, and multi-file edits
  to `worker` subagents while handling quick lookups, small edits, and final
  synthesis inline.
- `planner` — Upstream engineering planner with subagents disabled. Runs
  evidence-backed research (`.research/`), trade-off analysis (`.analysis/`),
  source-preserving decision proposals (`.proposals/`), task plans (`.plans/`),
  and optional read-only audits (`.audit/`) without jumping into code changes.
- `simple` — Straight single-agent mode with no subagents. Loads whatever
  skills apply and finishes the request end to end in one conversation.
- `skill-manager` — Dedicated to authoring, refactoring, reviewing, and
  validating skills and helper scripts in this repository.
- `godmode` — Unrestricted general-purpose agent with full tool access, free
  skill composition, direct execution, and optional delegation.

### Subagents

- `decomposer` *(hidden)* — Inspects the repository, loads relevant planning
  skills, and publishes validated `.tasks/<timestamp>-<slug>.json` packets for
  `orchestrator`.
- `worker` — Execution-first subagent that runs one bounded task packet,
  verifies its changes within scope, and returns a schema-valid report plus
  deliverable payload.

## What is in the skill library

The 57 skills under `skills/` are organized so an agent loads only what applies
to the task at hand instead of carrying every guide in context:

- **Enterprise language stacks (Python, TypeScript, Java, Kotlin JVM, and
  Android Kotlin):** Each stack is split into a domain-planning router, a single
  operational writer skill, and dedicated passive references for style,
  architecture, tooling, and testing.
- **Planning, research, and audit workflows:** Repeatable procedures for
  external research (`.research/`), incident or option analysis (`.analysis/`),
  decision proposals (`.proposals/`), source-preserving task plans (`.plans/`),
  and independent read-only audits (`.audit/`).
- **Everyday engineering and operations:** Scoped multi-line Git commits
  (`commit-work`), GitHub repository provisioning and hardening via `gh`
  (`setup-github-repo`, `github-conventions`), repository README and
  supplementary guide craft (`repo-docs-guide`), GNU/Linux CLI semantics
  (`linux-cli-conventions`), technical prose editing (`markdown-writing-guide`),
  and general bounded execution (`generic-executor`).
- **Skill and script authoring:** Architecture rules, templates, conformance
  review (`skill-factory`, `skill-reviewer`, `skill-architect`), and dedicated
  writers for Python, Bun/TypeScript, and Bash helper scripts.
- **OpenCode orchestration checklists:** Six OpenCode-specific skills
  (`adaptive-delegation`, `ask-question`, `breakdown-tasks`,
  `dispatch-decompose`, `display-tasks`, `task-delegation`) that drive the
  `orchestrator` and `delegator` workflows.

Browse the complete categorized index in [`skills/README.md`](skills/README.md).

## Deterministic scripts and schemas

Rather than relying on prompts alone for structural checks, helper tooling
lives centrally under `scripts/` (never scattered inside individual skill
folders) and is gated at 100% unit test coverage:

- **Python (`scripts/python/`, managed with `uv`):** Default runtime providing
  `check-skill`, `collect-skills`, `init-task-packet`, `plan-audit`,
  `render-task-markdown`, `validate-skill-meta`, and `validate-task-structure`.
- **TypeScript (`scripts/node/`, managed with `bun`):** Ecosystem-only runtime
  providing `lint-md` for remark-based Markdown, proposal, and skill linting.
- **Shell (`scripts/shell/`):** Last-resort thin Bash 3.2 wrappers with
  `shellcheck`, `shfmt`, and Bats tests.
- **Schemas (`schemas/`):** Draft-07 JSON Schemas defining canonical task
  packets (`task-packet.schema.json`) and worker reports
  (`worker-result.schema.json`).

See [`scripts/README.md`](scripts/README.md) for runtime conventions and
invocation patterns.

## Using the skills in other harnesses

You do not need OpenCode to use the engineering guides and operational
workflows. Fifty-one of the 57 skills follow the portable `SKILL.md` layout
(everything except the 6 OpenCode-only orchestration checklists) and work in:

- **Antigravity CLI (`agy`)** via declarative `~/.gemini/config/skills.json` or
  `.agents/skills.json` manifests with native exclusions
- **GitHub Copilot CLI**, **Claude Code**, **OpenAI Codex CLI**, **Gemini
  CLI**, **Cursor**, and any other `agentskills.io`-compatible client via
  filtered symlinks (including the shared `~/.agents/skills/` path)

Read [`LLM_HARNESS_INSTRUCTIONS.md`](LLM_HARNESS_INSTRUCTIONS.md) for
copy-pasteable setup commands, selective per-language installation, and script
path overrides.

## Getting started

```sh
git clone https://github.com/JustAnotherSoftwareDeveloper/opencode-scaffolding.git ~/.config/opencode
cp ~/.config/opencode/.env.example ~/.config/opencode/.env
# Edit ~/.config/opencode/.env with your provider/model IDs and optional variants
make -C ~/.config/opencode sync-service-env
```

See [`SETUP.md`](SETUP.md) for full configuration instructions, environment
variable details, managed background service setup, `uv`/`bun` script
toolchains, optional Ollama worker Modelfiles, MCP server configuration, and
verification commands.

## Repository map

```text
.
├── opencode.json               # Env-driven models, agent permissions, Ollama & MCP config
├── .env.example                # Template for model and script-root environment variables
├── SETUP.md                    # Full OpenCode installation, config, Ollama, and MCP guide
├── LLM_HARNESS_INSTRUCTIONS.md # Mounting the 51 portable skills into other CLI harnesses
├── agents/                     # Primary agent and subagent prompts
├── skills/                     # 57 SKILL.md workspaces (index in skills/README.md)
├── scripts/                    # Centralized Python, Bun/TS, and Bash CLIs (scripts/README.md)
├── schemas/                    # JSON Schemas for task packets and worker reports
├── modelfiles/                 # Optional Ollama Modelfiles for local worker execution
├── plugins/                    # Global OpenCode plugin directory (plugins/README.md)
└── Makefile                    # Repository-wide skill, Markdown, and script checks
```

## License

Licensed under a **Personal Use Only License** — personal, non-commercial use
only. Commercial, organizational, redistributive, derivative, and AI/ML training
uses require prior written permission. See [`LICENSE`](LICENSE) for full terms.
