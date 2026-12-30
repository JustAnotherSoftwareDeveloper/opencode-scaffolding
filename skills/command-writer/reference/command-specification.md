# OpenCode Command Specification

Authoritative reference for authoring thin OpenCode V2 custom slash commands in Markdown.

## Discovery And Built-In Collisions

- **Locations:** Global commands live in `~/.config/opencode/commands/<name>.md` (this
  repository's `commands/`). Project-local commands live in
  `.opencode/commands/<name>.md` (discovered from the active directory up to the
  filesystem root; legacy singular `command/` is still discovered, but use `commands/`
  for new files).
- **Naming:** Only `.md` files are discovered. The filename stem becomes the slash
  command (for example, `review.md` becomes `/review`). Nested paths create namespaced
  commands (for example, `commands/git/pr.md` becomes `/git/pr`).
- **Precedence:** Markdown and JSON `commands` entries share one registry. Project
  sources override global sources (nearer overrides ancestor), and any custom command can
  override a built-in command of the same name. OpenCode reloads command file changes
  automatically.
- **Built-in commands to avoid shadowing unintentionally:** `/init`, `/undo`, `/redo`,
  `/share`, `/help`, `/compact`, `/new`, `/models`, `/sessions`, `/editor`, `/export`,
  `/themes`, `/thinking`.

## Frontmatter Fields

YAML frontmatter configures command metadata and execution routing; the trimmed Markdown
body below it is the prompt template itself. Do not write a `template` key in Markdown
frontmatter (that key exists only in JSON `opencode.json` `commands.<name>` definitions).

- **`description`** *(string, recommended)* — Short one-line summary displayed in the
  TUI `/` autocomplete menu and command listings.
- **`agent`** *(string, optional)* — Built-in or custom agent ID that handles execution
  (for example, `planner`, `skill-manager`, `plan`, `build`, `general`). Omit to run with
  the currently active agent.
- **`model`** *(string, optional)* — Model override in `provider/model` or
  `provider/model#variant` format (for example, `anthropic/claude-sonnet-5-5#high`).
  Selection precedence is command `model` > selected agent's configured `model` > active
  session model.
- **`subagent`** *(boolean, optional)* — Controls background child-session execution:
  - `true` always runs in a background child session, even for `mode: primary` agents,
    and reports the child's result or failure back to the parent session.
  - `false` always runs in the current session, even for `mode: subagent` agents.
  - Omitted runs in a background child session only when the selected agent has
    `mode: subagent`.
- **`subtask`** *(boolean, deprecated)* — Legacy alias for `subagent`; do not use in new
  commands (when both appear, `subagent` takes precedence).

## Template Expansion And Context Injection

OpenCode expands argument placeholders and shell blocks before submitting the durable
user prompt:

- **Full argument string (`$ARGUMENTS`):** Replaced with everything typed after
  `/<command>`. Ideal for free-form prompts, file lists, or natural-language focus
  instructions.
- **Positional arguments (`$1`, `$2`, ...):** Replaced with whitespace-delimited tokens
  (single or double quotes group spaces and are removed). The highest-numbered
  placeholder consumes its argument and everything after it; missing positions expand to
  empty strings. Always define what the agent should do when an optional placeholder is
  empty.
- **No-placeholder fallback:** When a template contains neither `$ARGUMENTS` nor
  positional placeholders, OpenCode appends non-empty arguments after a blank line.
- **Shell output injection (`` !`command` ``):** Argument placeholders expand first, then
  OpenCode executes `command` in the active project location outside tool permission
  prompts and inserts its combined output inline into the prompt.
  - Keep injected commands strictly **read-only, fast, and output-bounded** (for example,
    `git status --short`, `git diff --stat`, `git log --oneline -n 10`).
  - Handle expected non-zero exits cleanly (`|| true`) when a command may legitimately
    return non-zero.
  - Never perform state mutations, network fetches, or unbounded dumps inside shell
    injection blocks, and never interpolate untrusted `$ARGUMENTS` or `$1` values into a
    shell block.
  - Exercise extra caution with shell injections in project-shared `.opencode/commands/`
    files because they execute with the invoking user's privileges before model approval.
- **File attachments (no `@path` expansion in stored templates):** Stored command
  templates do **not** expand `@path/to/file`; it remains ordinary prompt text. Users
  attach files through the composer when invoking the command (OpenCode preserves those
  composer attachments), or the template directs the agent to call `read` selectively.
- **Accidental expansion trap:** Avoid writing literal shell-injection backticks or raw
  argument placeholders inside illustrative examples in a command body, because OpenCode
  parses the body for those tokens before sending it to the model.

## Thin Command Patterns

Choose a command when the user wants a repeatable `/` shortcut with arguments, pre-fetched
snapshot context, or explicit agent/model routing. Put multi-step procedures in a skill
(`skill-factory`) and persistent personas or permission boundaries in an agent
(`agent-writer`).

### Pattern 1: Short Direct Shortcut

```markdown
---
description: Review staged git changes for bugs and missing tests
---

Inspect the staged diff below and report correctness bugs, regressions, and missing
tests with file and line references. Focus on: $ARGUMENTS (if empty, review all staged
hunks).

!`git diff --cached --stat`
!`git diff --cached`
```

### Pattern 2: Thin Skill-Delegating Entry Point

```markdown
---
description: Draft a decision proposal for a technical change
agent: planner
---

Load the `proposal` skill through the `skill` tool and draft a decision proposal for:
$ARGUMENTS

If no topic or source file was provided, ask one concise question to clarify the target
decision and scope before creating any files.
```

### Agent-Permission Parity Check

Whenever frontmatter sets `agent: <name>`, confirm that agent's `permissions` rules allow
every tool and skill the command body asks it to invoke (for example, do not route an
edit-producing command to a read-only agent, or a skill-loading command to an agent that
denies that skill).
