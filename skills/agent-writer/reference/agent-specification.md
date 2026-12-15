# OpenCode Agent Specification

Authoritative reference for writing OpenCode Markdown agents, defaulting to simple
direct `primary` agents without sub-delegation.

## Discovery And Precedence

- **Locations:** Global agents live in `~/.config/opencode/agents/<name>.md` (this
  repository's `agents/`). Project-local agents live in `.opencode/agents/<name>.md`.
- **Identifier:** OpenCode derives the agent ID from its relative path without `.md`
  (for example, `agents/planner.md` becomes `planner`; `agents/team/reviewer.md` becomes
  `team/reviewer`).
- **Built-in agents:** OpenCode ships `build` and `plan` (primary) plus `general` and
  `explore` (subagents). Naming a custom file after a built-in agent overrides it.
- **Precedence:** Project `.opencode/agents/` overrides global `agents/`. Entries under
  `agent.<name>` in `opencode.json` merge over Markdown frontmatter for the same ID.
  When an agent is wired through `opencode.json` (`"prompt": "{file:./agents/<name>.md}"`),
  keep permissions and model settings aligned or report any drift.

## Frontmatter Fields

YAML frontmatter configures OpenCode runtime behavior; the Markdown body below it becomes
the agent's system prompt. Include only fields the agent needs:

- **`description`** *(string, required)* — Concise trigger summary shown in agent lists
  and pickers. State what the agent does in one line.
- **`mode`** *(`primary` | `subagent` | `all`, default `all`)* — Set explicitly.
  Use `primary` for direct interactive agents switched with `Tab`. Use `subagent` only
  when the user specifically wants an `@`-mention or `task`-dispatched helper.
- **`permission`** *(map, optional)* — Tool access rules (`allow`, `ask`, `deny`).
  Supersedes the deprecated `tools` boolean map.
- **`model`** *(string, optional)* — Provider/model override (`provider/model-id`). Omit
  to inherit the active session or default model.
- **`variant`** *(string, optional)* — Provider reasoning or effort tier (such as `high`,
  `low`, `max`).
- **`temperature`** *(float, optional)* — Sampling randomness (`0.0`–`1.0`); use `0.1`–`0.2`
  for deterministic reviewers or auditors.
- **`top_p`** *(float, optional)* — Nucleus sampling threshold (`0.0`–`1.0`).
- **`steps`** *(positive integer, optional)* — Maximum agentic tool-call turns before
  forcing a final text summary (supersedes deprecated `maxSteps`).
- **`color`** *(string, optional)* — TUI badge color as hex (`"#4CAF50"`) or theme token
  (`primary`, `secondary`, `accent`, `success`, `warning`, `error`, `info`).
- **`hidden`** *(boolean, optional)* — Hides a `subagent` from `@`-mention autocomplete
  while leaving it callable via `task`.
- **`disable`** *(boolean, optional)* — Set `true` to disable a built-in or inherited
  agent.
- **Provider passthrough options:** Any unrecognized frontmatter key is forwarded directly
  to the model provider API (useful intentionally for provider-native options such as
  `reasoningEffort` or `textVerbosity`). Never invent custom metadata keys (`name`,
  `version`, routing tags, or arbitrary notes) in standalone agent frontmatter.

## Permission Rules

Every rule evaluates to `"allow"` (runs automatically), `"ask"` (prompts user), or
`"deny"` (blocks execution).

### Built-In Permission Keys

- `*` — Catch-all fallback for all tools.
- `read` — File reads (glob-matched against file path).
- `edit` — Umbrella covering `edit`, `write`, `patch`, and `multiedit` (glob-matched).
- `glob`, `grep`, `list` — File and content discovery tools.
- `bash` — Shell command execution (glob-matched against command strings).
- `task` — Launching subagents (set `"deny"` for simple direct agents).
- `skill` — Loading skills by canonical skill name (keep allowed so agents can load
  other relevant skills beyond those highlighted in the prompt).
- `question` — Asking the user interactive clarifying questions.
- `lsp` — Language Server Protocol queries.
- `todoread`, `todowrite` — Session task list tools.
- `webfetch`, `websearch`, `codesearch` — External web and code search tools.
- `external_directory` — Guard triggered when accessing paths outside the workspace root.
- `doom_loop` — Guard triggered when identical tool calls repeat consecutively.
- `<mcp_server>_*` — Wildcard matching MCP server tools.

### Last-Match-Wins Ordering

OpenCode evaluates rules sequentially; the **last matching rule wins**. Always write the
broad wildcard first and narrow overrides below it:

```yaml
# Good: catch-all first, exceptions below
permission:
  "*": "allow"
  task: "deny"
  read:
    "*": "allow"
    ".env": "deny"
    ".env.*": "deny"
    "**/.env": "deny"
    "**/.env.*": "deny"

# Bad: catch-all last silently overrides task: deny
permission:
  task: "deny"
  "*": "allow"
```

### Common Simple-Agent Profiles

- **Direct primary agent (default — no sub-delegation):**
  ```yaml
  mode: primary
  permission:
    "*": "allow"
    task: "deny"
  ```
- **Read-only reviewer or analyst (direct primary, no edits or shell):**
  ```yaml
  mode: primary
  temperature: 0.1
  permission:
    "*": "deny"
    read:
      "*": "allow"
      ".env": "deny"
      ".env.*": "deny"
      "**/.env": "deny"
      "**/.env.*": "deny"
    glob: "allow"
    grep: "allow"
    list: "allow"
    skill: "allow"
    question: "allow"
  ```

## Simple Direct-Agent Structure

Keep the prompt concise and tailored to the domain rather than filling ceremonial
sections. A clean direct primary agent needs four parts:

```markdown
---
description: "Direct primary agent for <domain> work without sub-delegation."
mode: primary
permission:
  "*": "allow"
  task: "deny"
---

# <Agent Title>

Act as a direct primary agent for <mission and concrete scope>. Work directly with
repository files, tools, validation checks, and user questions; handle work directly
without delegating to subagents.

## Skills To Load

Load these skills via the `skill` tool whenever they apply (this list highlights key
skills for this domain, not an exclusive limit — load any other materially relevant skill
as needed):

- `<skill-a>` — <when and why to load it>.
- `<skill-b>` — <when and why to load it>.

## Operating Rules

- Inspect relevant repository files and existing conventions before editing or deciding.
- Load each needed skill through the `skill` tool before relying on its rules.
- Resolve routine details from repository evidence; use `question` only for genuine
  scope, design, or safety ambiguity.
- Run the strongest applicable validation checks before reporting completion.

## Boundaries

- Keep changes scoped to the user's request and preserve unrelated work.
- Report only observed tool outputs, file edits, and check results; never fabricate
  skill loads or verification passes.
```
