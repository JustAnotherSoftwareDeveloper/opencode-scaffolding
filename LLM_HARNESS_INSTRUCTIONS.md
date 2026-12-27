# LLM Harness Instructions

Reuse this repository's portable skills in AI coding harnesses other than
OpenCode, including Antigravity CLI, GitHub Copilot CLI, Claude Code, OpenAI
Codex CLI, Gemini CLI, and Cursor. Every skill follows the standard `SKILL.md`
directory format with YAML frontmatter and progressive disclosure.

## Portable vs OpenCode-Only Skills

Of the 57 skills in `skills/`, **51 are portable** across any client that reads
`SKILL.md` directories. They cover enterprise language guides and writers
(Python, TypeScript, Java, and Kotlin), research/analysis/proposal/plan/audit
workflows, Git and GitHub workflows, repository documentation craft, Linux CLI
conventions, Markdown writing, and skill authoring.

Exclude these **6 OpenCode-only orchestration skills** when wiring `skills/`
into another harness. They depend on OpenCode's `orchestrator`, `delegator`,
`decomposer`, and `worker` subagent loop and `.tasks/` packet dispatch:

- `adaptive-delegation`
- `ask-question`
- `breakdown-tasks`
- `dispatch-decompose`
- `display-tasks`
- `task-delegation`

See [`skills/README.md`](skills/README.md) for the full skill catalog.

## Prerequisites and Script Resolution

Pure reference and style guides work immediately with no extra runtimes.
Operational skills that run deterministic validators or renderers (`proposal`,
`plan-writer`, `plan-audit`, `skill-factory`, `skill-reviewer`, and the
`skill-script-*-writer` family) invoke helper CLIs under `scripts/`.

1. Install [`uv`](https://docs.astral.sh/uv/) for Python CLIs (`scripts/python/`)
   and [`bun`](https://bun.sh/) for Markdown linting (`scripts/node/`).
2. Clone this repository to `~/.config/opencode` even if you do not use
   OpenCode. Helper commands in skill instructions default to
   `~/.config/opencode/scripts/{python,node,shell}` when no override is set.
3. If you clone this repository to a different path, export the three override
   environment variables in your shell profile so script-backed skills find the
   centralized workspaces:

```sh
export OPENCODE_SCRIPTS_PYTHON="/path/to/repo/scripts/python"
export OPENCODE_SCRIPTS_NODE="/path/to/repo/scripts/node"
export OPENCODE_SCRIPTS_SHELL="/path/to/repo/scripts/shell"
```

See [`scripts/README.md`](scripts/README.md) for script-root precedence and
CLI invocation patterns.

## Shared Setup with Antigravity CLI

Antigravity CLI (`agy`) supports declarative JSON skill manifests with native
exclusions, so no symlinks are required.

### Global Antigravity Configuration

Add or merge `~/.gemini/config/skills.json` to expose all 51 portable skills
across every workspace:

```json
{
  "entries": [
    {
      "path": "~/.config/opencode/skills",
      "exclude": [
        "adaptive-delegation",
        "ask-question",
        "breakdown-tasks",
        "dispatch-decompose",
        "display-tasks",
        "task-delegation"
      ]
    }
  ]
}
```

### Workspace-Scoped Antigravity Configuration

To attach the library to one repository only, commit or create
`.agents/skills.json` at the project root using the same `entries` block, or
inherit your global manifest with `"inherits": [{ "path": "~/.gemini/config/skills.json" }]`.

## Symlink Setup for Standard Skill Directories

Harnesses that scan a flat directory of `<skill-name>/SKILL.md` folders (GitHub
Copilot CLI, Claude Code, Codex CLI, Gemini CLI, and Cursor) can link directly
to this repository's portable skills without copying files. Pulling updates in
`~/.config/opencode` immediately updates every linked harness.

Set `TARGET_DIR` to the destination directory for your harness (see the
sections below) and run:

```sh
SRC_DIR="${HOME}/.config/opencode/skills"
TARGET_DIR="${HOME}/.agents/skills"

mkdir -p "${TARGET_DIR}"

for skill_dir in "${SRC_DIR}"/*/; do
  name="$(basename "${skill_dir}")"
  case "${name}" in
    adaptive-delegation|ask-question|breakdown-tasks|dispatch-decompose|display-tasks|task-delegation)
      continue
      ;;
  esac
  [ -f "${skill_dir}/SKILL.md" ] || continue
  ln -sfn "${skill_dir%/}" "${TARGET_DIR}/${name}"
done
```

On Windows without symlink privileges, copy the selected skill folders instead
of running `ln -sfn`, or create directory junctions with `mklink /J`.

## Harness-Specific Paths and Notes

### Shared Cross-Agent Directory

Linking once into `~/.agents/skills/` (global) or `.agents/skills/` (per
project) is automatically discovered by GitHub Copilot CLI, OpenAI Codex CLI,
Gemini CLI, and other clients adopting the cross-agent `agentskills.io`
convention. Use this path first if you run multiple CLIs on the same machine.

### GitHub Copilot CLI

- **User-level paths:** `~/.copilot/skills/` or `~/.agents/skills/`
- **Repository-level paths:** `.github/skills/`, `.agents/skills/`, or
  `.claude/skills/`

Run the symlink snippet above with `TARGET_DIR="${HOME}/.copilot/skills"` (or
`${HOME}/.agents/skills`). Copilot discovers each skill's `name` and
`description` at startup and loads the full `SKILL.md` on demand.

### Claude Code

- **User-level path:** `~/.claude/skills/`
- **Repository-level path:** `.claude/skills/`

Run the symlink snippet above with `TARGET_DIR="${HOME}/.claude/skills"` for
global availability, or point `TARGET_DIR` at `<repo>/.claude/skills` for a
single repository. Claude Code activates matching skills automatically from
their descriptions and supports explicit slash invocation (for example,
`/enterprise-python-writer` or `/commit-work`).

### OpenAI Codex CLI

- **User-level paths:** `~/.codex/skills/` or `~/.agents/skills/`
- **Repository-level paths:** `.codex/skills/` or `.agents/skills/`

Run the symlink snippet above with `TARGET_DIR="${HOME}/.codex/skills"` (or
`${HOME}/.agents/skills`). Inside a Codex session, inspect or invoke skills
with `/skills` or let Codex load them automatically when a prompt matches.

### Gemini CLI

- **User-level paths:** `~/.gemini/skills/` or `~/.agents/skills/`
- **Repository-level paths:** `.gemini/skills/` or `.agents/skills/`

Run the symlink snippet above with `TARGET_DIR="${HOME}/.gemini/skills"` (or
`${HOME}/.agents/skills`). Inside an active Gemini CLI session, run
`/skills reload` followed by `/skills list` to verify discovery. To link a
single skill interactively, run `/skills link ~/.config/opencode/skills/<name>`.

### Cursor and Other Agent Skills Clients

- **User-level paths:** `~/.cursor/skills/` (Cursor also reads
  `~/.claude/skills/` and `~/.codex/skills/`)
- **Repository-level paths:** `.cursor/skills/` or `.agents/skills/`

Run the symlink snippet above with `TARGET_DIR="${HOME}/.cursor/skills"`, or
reuse an existing `~/.claude/skills/` or `~/.codex/skills/` link. Any other
client supporting the [`agentskills.io`](https://agentskills.io) specification
can point at the same filtered symlinks.

## Selective Installation by Domain

If you want only one language stack or workflow family instead of all 51
portable skills, install just the folders you need:

- **Python stack:** `enterprise-python-writer`, `python-domain-planning`,
  `python-style-guide`, `python-architecture-guide`, `python-tooling-guide`,
  `python-testing-guide`
- **TypeScript stack:** `enterprise-typescript-writer`,
  `typescript-domain-planning`, `typescript-style-guide`,
  `typescript-architecture-guide`, `typescript-tooling-guide`,
  `typescript-testing-guide`
- **Java stack:** `enterprise-java-writer`, `java-domain-planning`,
  `java-style-guide`, `java-architecture-guide`, `java-tooling-guide`,
  `java-testing-guide`
- **Kotlin stack (JVM and Android):** `enterprise-kotlin-writer`,
  `android-kotlin-writer`, `kotlin-domain-planning`, `kotlin-style-guide`,
  `kotlin-enterprise-architecture-guide`, `kotlin-android-architecture-guide`,
  `kotlin-tooling-guide`, `kotlin-testing-guide`
- **Planning and audit pipeline:** `planning-pipeline-architecture`,
  `task-contract`, `generic-research`, `generic-analysis`, `generic-audit`,
  `proposal`, `plan-writer`, `plan-audit`, `markdown-writing-guide`
- **Git and Linux operations:** `commit-work`, `setup-github-repo`,
  `github-conventions`, `repo-docs-guide`, `linux-cli-conventions`,
  `generic-executor`

In Antigravity CLI, replace `"exclude"` with `"include_only"` in `skills.json`
to mount only your chosen directories:

```json
{
  "entries": [
    {
      "path": "~/.config/opencode/skills",
      "include_only": [
        "enterprise-python-writer",
        "python-domain-planning",
        "python-style-guide",
        "python-architecture-guide",
        "python-tooling-guide",
        "python-testing-guide",
        "commit-work"
      ]
    }
  ]
}
```

## Troubleshooting and Caveats

- **Worker-envelope references in operation skills:** A few operational skills
  mention OpenCode's `skill` tool or `worker-result.schema.json` output
  contract for delegated subagents. When running those skills directly in
  Claude Code, Copilot CLI, Antigravity CLI, Codex CLI, or Gemini CLI, follow
  the domain workflow and verification checks directly and reply in normal
  prose.
- **Missing `uv` or `bun` when running validators:** Install `uv` and `bun` if
  a skill invokes `check-skill`, `lint-md`, `validate-task-structure`,
  `render-task-markdown`, or `plan-audit`. Pure language style and architecture
  guides never require either runtime.
- **Stale symlinks after pulling updates:** If a skill is renamed or removed in
  this repository, prune broken symlinks in your target directory with
  `find "${TARGET_DIR}" -maxdepth 1 -xtype l -delete` (GNU `find`).
- **Back to main setup:** Return to [`README.md`](README.md) for the project
  overview or [`SETUP.md`](SETUP.md) for full OpenCode installation and
  validation instructions.
