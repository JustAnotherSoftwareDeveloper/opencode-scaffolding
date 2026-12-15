# OpenCode Command Specification

Authoritative reference for authoring thin OpenCode custom slash commands in Markdown.

## Discovery And Built-In Collisions

- **Locations:** Global commands live in `~/.config/opencode/commands/<name>.md` (this
  repository's `commands/`). Project-local commands live in
  `.opencode/commands/<name>.md`.
- **Naming:** The filename stem becomes the slash command (for example, `review.md`
  becomes `/review`). Nested paths create namespaced commands (for example,
  `commands/git/pr.md` becomes `/git/pr`).
- **Precedence:** Project `.opencode/commands/` overrides global `commands/`, and any
  custom command overrides a built-in command of the same name.
- **Built-in commands to avoid shadowing unintentionally:** `/init`, `/undo`, `/redo`,
  `/share`, `/help`, `/compact`, `/new`, `/models`, `/sessions`, `/editor`, `/export`,
  `/themes`, `/thinking`.

## Frontmatter Fields

YAML frontmatter configures command metadata and execution routing; the Markdown body
below it is the prompt template itself. Do not write a `template` key in Markdown
frontmatter (that key exists only in JSON `opencode.json` command definitions).

- **`description`** *(string, recommended)* — Short one-line summary displayed in the
  TUI `/` autocomplete menu.
- **`agent`** *(string, optional)* — Built-in or custom agent ID that handles execution
  (for example, `planner`, `skill-manager`, `plan`, `build`). Omit to run with the
  currently active agent. If the target agent has `mode: subagent`, OpenCode runs the
  command as a subtask automatically.
- **`model`** *(string, optional)* — Model override (`provider/model-id`). Omit unless
  this command specifically requires a different model tier.
- **`subtask`** *(boolean, optional)* — Set `true` to execute in an isolated subtask
  session so verbose diagnostics or searches do not clutter the primary conversation
  thread.

## Template Expansion And Context Injection

OpenCode expands three constructs in the command body before sending the prompt to the
model:

- **Full argument string (`$ARGUMENTS`):** Replaced with everything typed after
  `/<command>`. Ideal for free-form prompts, file lists, or natural-language focus
  instructions.
- **Positional arguments (`$1`, `$2`, ...):** Replaced with whitespace-delimited tokens
  (single or double quotes group spaces into one token). Avoid mixing `$ARGUMENTS` and
  positional placeholders inconsistently, and always define what the agent should do
  when an optional placeholder expands to an empty string.
- **Shell output injection (`` !`command` ``):** Executes `command` locally in the
  workspace root at invocation time and inserts its stdout inline into the prompt.
  - Keep injected commands strictly **read-only, fast, and output-bounded** (for example,
    `git status --short`, `git diff --stat`, `git log --oneline -n 10`).
  - Handle expected non-zero exits cleanly (`|| true`) and append `2>&1` only when
    stderr is useful to the prompt.
  - Never perform state mutations, network fetches, or unbounded dumps inside shell
    injection blocks, and never interpolate raw `$ARGUMENTS` into a shell injection.
  - Exercise extra caution with shell injections in project-shared `.opencode/commands/`
    files because they execute with the invoking user's privileges before model approval.
- **File references (`@path/to/file`):** Reads and attaches the referenced file content
  directly into prompt context. Use `@path` only for small, always-needed specs or
  configs; for large or optional files, instruct the agent to use `read` selectively.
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

Whenever frontmatter sets `agent: <name>`, confirm that agent's `permission` map allows
every tool and skill the command body asks it to invoke (for example, do not route an
edit-producing command to a read-only agent, or a skill-loading command to an agent that
denies that skill).
