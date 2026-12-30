# OpenCode Agent Specification

Authoritative reference for writing OpenCode V2 Markdown agents, defaulting to simple
direct `primary` agents without sub-delegation.

## Discovery And Precedence

- **Locations:** Global agents live in `~/.config/opencode/agents/<name>.md` (this
  repository's `agents/`). Project-local agents live in `.opencode/agents/<name>.md`
  (discovered from the active directory up to the filesystem root). System-wide agents
  live in `/etc/opencode/agents/` (Linux) or `/Library/Application Support/opencode/agents/`
  (macOS).
- **Identifier:** OpenCode derives the agent ID from its relative path without `.md`
  (for example, `agents/planner.md` becomes `planner`; `agents/team/reviewer.md` becomes
  `team/reviewer`). Setting a string `name` field in frontmatter overrides the
  path-derived ID; omit `name` so filenames stay canonical.
- **Built-in agents:** OpenCode V2 ships visible `build` and `plan` (`primary`) plus
  `general` and `explore` (`subagent`), along with hidden `compaction`, `title`, and
  `summary` maintenance agents. Naming a custom agent after a built-in ID overrides it.
- **Precedence and merging:** Agent definitions merge in configuration order (global,
  project ancestors to cwd, system). Later scalar values replace earlier values, request
  maps merge by key, and `permissions` rules append. Keep static metadata, `permissions`,
  and prompt prose solely in `agents/<id>.md`, and reserve `opencode.json` `agents.<id>`
  for environment-driven `model` bindings or machine-local overrides so rules never
  duplicate.

## Frontmatter Fields

YAML frontmatter configures OpenCode V2 runtime behavior; the Markdown body below it
becomes the agent's `system` prompt (never put `system` in Markdown frontmatter). Include
only fields the agent needs:

- **`description`** *(string, required)* — Concise trigger summary shown in agent lists,
  pickers, and the subagent catalog. State what the agent does in one line.
- **`mode`** *(`primary` | `subagent` | `all`, default `primary`)* — Set explicitly.
  Use `primary` for direct interactive agents switched with `Tab`. Use `subagent` only
  when the agent runs in background child sessions through the `subagent` tool.
- **`permissions`** *(ordered list of `{action, resource, effect}`, optional)* — Native
  V2 permission rules evaluated in order with last-match-wins semantics. Supersedes
  deprecated V1 `permission` and `tools` maps.
- **`model`** *(string, optional)* — Model override as `provider/model` or
  `provider/model#variant` (for example, `anthropic/claude-sonnet-5-5#high`). Omit to
  inherit the active session or default model, or bind via `opencode.json`
  `agents.<id>.model` for env-driven configuration.
- **`steps`** *(positive integer, optional)* — Maximum model steps before OpenCode
  removes tools and asks the model to summarize in text.
- **`color`** *(string, optional)* — UI color as a six-digit hex value (for example,
  `"#ff6b6b"`).
- **`hidden`** *(boolean, optional)* — Removes an agent from normal listings, interactive
  discovery, and the subagent catalog. Controls visibility only, not security; enforce
  restrictions via `permissions`.
- **`disabled`** *(boolean, optional)* — Set `true` to disable a built-in or inherited
  agent.
- **`name`** *(string, optional)* — Overrides the path-derived agent ID. Omit unless you
  deliberately want an ID different from the filename (any `opencode.json` `agents.<id>`
  entry must match that exact ID to merge).
- **`request`** *(object with `headers` and/or `body`, optional)* — Per-agent header and
  JSON body overlays. OpenCode V2 currently preserves `request` values without sending
  them on model requests; configure active sampling parameters (`temperature`, `top_p`,
  thinking) on the provider, model, or model variant in `opencode.json` instead.
- **No legacy or custom metadata keys:** Never write V1 keys (`permission`, `tools`,
  `prompt`, `variant`, `temperature`, `top_p`, `disable`, `maxSteps`) or custom metadata
  keys (such as `version`) in V2 Markdown frontmatter.

## Permission Rules

Every rule requires three string fields: `action` (tool or permission action, wildcards
supported), `resource` (path, command, URL, skill ID, or agent ID, wildcards supported),
and `effect` (`allow`, `ask`, or `deny`).

### Built-In V2 Permission Actions

- `*` — Catch-all fallback for all tools.
- `read` — File reads and non-recursive directory listings (replaces V1 `list`).
- `edit` — Umbrella covering `edit`, `write`, and `patch` (path resource).
- `glob`, `grep` — File and content discovery tools (`glob` matches pattern; `grep`
  matches regex, not search path).
- `shell` — Shell command execution (replaces V1 `bash`; matches scanner-produced command
  strings; `~` and `$HOME` are not expanded on shell resources).
- `subagent` — Launching background child sessions (replaces V1 `task`; resource is the
  target agent ID). Set `effect: deny` with `resource: "*"` for direct agents.
- `skill` — Loading skills by exact path-derived skill ID (keep allowed so agents can
  load relevant skills beyond those highlighted in the prompt).
- `question` — Asking the user interactive clarifying questions (`resource: "*"`).
- `webfetch`, `websearch` — External web fetch and search tools.
- `generate_image` — Image generation tool (experimental; resource is model ID).
- `execute` — JavaScript Code Mode (`resource: "*"`); denying `execute` removes Code Mode
  and exposes catalog tools directly while nested tools still enforce their own rules.
- `external_directory` — Access outside the active Location and worktree. Allowed by
  default in V2; add an explicit `deny` or `ask` rule when restricting external reads or
  writes. OpenCode expands leading `~` and `$HOME` for `read`, `edit`, and
  `external_directory` resources.
- `<server>_<tool>` — MCP server tools (hyphens in server names are preserved).
- Removed or non-core V1 actions: `list`, `lsp`, and `doom_loop` are not V2 Core
  permission actions, and `todowrite` is disabled by default unless `experimental.todo`
  is enabled.

### Last-Match-Wins Ordering

Every agent starts with OpenCode's base policy (`*:*` allow, `*.env` / `*.env.*` ask,
`*.env.example` allow), followed by global `permissions`, then agent `permissions`. Rules
evaluate sequentially and the **last matching rule wins**. Always write broad catch-all
rules first and narrower overrides below them:

```yaml
# Good: catch-all first, exceptions below
permissions:
  - action: "*"
    resource: "*"
    effect: allow
  - action: subagent
    resource: "*"
    effect: deny
  - action: read
    resource: ".env"
    effect: deny
  - action: read
    resource: ".env.*"
    effect: deny
  - action: read
    resource: "**/.env"
    effect: deny
  - action: read
    resource: "**/.env.*"
    effect: deny

# Bad: catch-all last silently overrides subagent deny
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: "*"
    resource: "*"
    effect: allow
```

### Common Simple-Agent Profiles

- **Direct primary agent (default — no sub-delegation):**
  ```yaml
  mode: primary
  permissions:
    - action: "*"
      resource: "*"
      effect: allow
    - action: subagent
      resource: "*"
      effect: deny
  ```
- **Read-only reviewer or analyst (direct primary, no edits or shell):**
  ```yaml
  mode: primary
  permissions:
    - action: "*"
      resource: "*"
      effect: deny
    - action: read
      resource: "*"
      effect: allow
    - action: read
      resource: ".env"
      effect: deny
    - action: read
      resource: ".env.*"
      effect: deny
    - action: read
      resource: "**/.env"
      effect: deny
    - action: read
      resource: "**/.env.*"
      effect: deny
    - action: glob
      resource: "*"
      effect: allow
    - action: grep
      resource: "*"
      effect: allow
    - action: skill
      resource: "*"
      effect: allow
    - action: question
      resource: "*"
      effect: allow
  ```

## Simple Direct-Agent Structure

Keep the prompt concise and tailored to the domain rather than filling ceremonial
sections. A clean direct primary agent needs four parts:

```markdown
---
description: "Direct primary agent for <domain> work without sub-delegation."
mode: primary
permissions:
  - action: "*"
    resource: "*"
    effect: allow
  - action: subagent
    resource: "*"
    effect: deny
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
