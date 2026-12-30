# Setup Guide

Complete installation, model configuration, optional local services, and
verification steps for running this repository as your OpenCode configuration.
If you only want to mount the portable skills into another coding harness
(Antigravity CLI, GitHub Copilot CLI, Claude Code, Codex CLI, Gemini CLI, or
Cursor), see [`LLM_HARNESS_INSTRUCTIONS.md`](LLM_HARNESS_INSTRUCTIONS.md)
instead.

## Prerequisites

- [OpenCode](https://opencode.ai) authenticated with at least one model provider
  (`opencode auth login` or provider API key environment variables)
- Git
- Optional, for script-backed skills (planning, proposals, audits, and skill
  validation): [`uv`](https://docs.astral.sh/uv/) and [`bun`](https://bun.sh/)
- Optional, for local worker models: [Ollama](https://ollama.com)
- Optional, for local Playwright MCP: Node.js and `npm`

Pure reference and language-guide skills require no extra runtimes.

## Clone into the OpenCode Config Directory

Clone directly into `~/.config/opencode` so agent prompts, JSON schemas, and
helper script paths resolve without extra configuration:

```sh
git clone https://github.com/JustAnotherSoftwareDeveloper/opencode-scaffolding.git ~/.config/opencode
```

If you clone the repository somewhere else, export the three script-root
override variables so script-backed skills can locate the centralized helper
workspaces:

```sh
export OPENCODE_SCRIPTS_PYTHON="/path/to/repo/scripts/python"
export OPENCODE_SCRIPTS_NODE="/path/to/repo/scripts/node"
export OPENCODE_SCRIPTS_SHELL="/path/to/repo/scripts/shell"
```

See [`scripts/README.md`](scripts/README.md) for the full three-tier override
precedence (`env-var` > project-local `.opencode/scripts/<runtime>` >
`~/.config/opencode/scripts/<runtime>`).

## Configure Model Environment Variables

`opencode.json` does not hardcode personal model selections. Instead, it uses
OpenCode's `{env:VARIABLE_NAME}` substitution syntax so you can plug in whatever
providers and models you have access to.

1. Copy [`.env.example`](.env.example) to `.env` (gitignored):

```sh
cp ~/.config/opencode/.env.example ~/.config/opencode/.env
```

2. Edit `~/.config/opencode/.env` with `provider/model-id` values supported by
   your OpenCode providers. Append an optional `#<variant>` suffix (such as
   `#low`, `#high`, or `#max`) to select a reasoning effort tier, or omit it to
   use the model's catalog default:

- `OPENCODE_MODEL` — Default model for `simple`, `delegator`,
  `skill-manager`, and `godmode`.
- `OPENCODE_ORCHESTRATOR_MODEL` — Supervisory model for `orchestrator`.
- `OPENCODE_DECOMPOSER_MODEL` — Task-breakdown model for `decomposer`.
- `OPENCODE_PLANNER_MODEL` — Reasoning model for `planner`.
- `OPENCODE_WORKER_MODEL` — Execution model for `worker` (commonly a faster or
  lower-cost coding model, or a local Ollama profile like `ollama/qwen`).

3. Sync `.env` into the OpenCode background service and restart it:

```sh
make -C ~/.config/opencode sync-service-env
```

Or run the script directly (supports `--dry-run`, `--no-restart`, and
`--env-file <path>`):

```sh
~/.config/opencode/scripts/shell/src/sync-service-env.sh
```

Re-run this command whenever you edit `~/.config/opencode/.env`, then verify
the resolved models and variants with `opencode debug agents`.

4. *(Optional)* If you also launch OpenCode with `--standalone` or use
   `OPENCODE_SCRIPTS_*` overrides from your shell, source `.env` in your shell
   profile (`~/.bashrc`, `~/.zshrc`, etc.):

```sh
set -a && source ~/.config/opencode/.env && set +a
```

### Important OpenCode Variable Behavior

- **Managed background service does not inherit shell variables:** By default
  OpenCode connects to its background service (`opencode serve --service`),
  which ignores variables exported only in `~/.bashrc` or `~/.zshrc`. Always
  run `make -C ~/.config/opencode sync-service-env` after editing `.env`; the
  script calls `opencode service set env` for non-empty values, unsets empty
  values with `opencode service unset env`, and restarts the service.
- **Unset variables expand to empty strings:** OpenCode replaces any unset
  `{env:VAR}` placeholder with `""` and drops empty agent `model` fields. Start
  a fresh session after syncing, because existing sessions retain their
  previously selected model and variant.
- **Upgrading from older `OPENCODE_*_MODEL_VARIANT` variables:** Fold any
  non-empty variant onto the corresponding `OPENCODE_*_MODEL` value with
  `#<variant>`, delete the old `*_VARIANT` lines from `.env`, and clear stale
  service values with `opencode service unset env <VAR>` before syncing.
- **Machine-local overrides without editing `opencode.json`:** OpenCode merges
  configuration layers in precedence order. Point `OPENCODE_CONFIG` at a local
  override JSON file (or pass inline JSON via `OPENCODE_CONFIG_CONTENT`) to
  override models, providers, or MCP servers on one machine while keeping the
  repo clean.

## Install Script Toolchains

Python helper CLIs under `scripts/python/` are managed by `uv` and create their
virtual environment automatically on first `uv run`. For the Bun/TypeScript
Markdown linter under `scripts/node/`, install dependencies once:

```sh
bun install --cwd ~/.config/opencode/scripts/node
```

If you plan to run the shell verification gate (`make check-shell`), install
`shellcheck`, `shfmt`, `bats`, and `bashcov`.

## Optional Local Ollama Worker Models

`opencode.json` preconfigures an `ollama` provider pointing at
`http://localhost:11434/v1` with tuned context windows and sampling options for
local worker profiles (`qwen`, `laguna`, `mellum2-thinking`, `mellum2-instruct`,
and `granite`).

To build those profiles from the included Modelfiles:

```sh
~/.config/opencode/modelfiles/install-all.sh
```

Then route `worker` tasks to a local model by setting:

```sh
export OPENCODE_WORKER_MODEL="ollama/qwen"
```

## Optional MCP Servers

`opencode.json` configures three remote MCP servers (`context7`, `deepwiki`,
`exa`) and two optional local servers (`playwright`, `serena`) resolved relative
to `{env:HOME}/.config/opencode`:

- **Playwright MCP:** Install root Node dependencies with
  `npm install --prefix ~/.config/opencode` (and install Chromium browsers if
  needed).
- **Serena MCP:** Install the `serena` binary under
  `~/.config/opencode/.tools/bin/serena`.
- **Disabling unused servers:** Create a local override file pointed to by
  `OPENCODE_CONFIG` and set `"disabled": true` under `mcp.servers.<name>`.

## Verify Your Installation

Run the repository quality gates from `~/.config/opencode` to verify skill
metadata, Markdown linting, and helper scripts:

```sh
make validate-skill-meta                 # Validate SKILL.md frontmatter across all 57 skills
make check-skill SKILL=skills/<name>     # Validate one skill workspace and lint its Markdown
make lint-md MD=README.md                # Lint a single Markdown file
make check-scripts                       # Run Python, Bun/Node, and Shell checks and 100% unit tests
```

Return to [`README.md`](README.md) for the architecture overview, agent guide,
and skill library summary.
