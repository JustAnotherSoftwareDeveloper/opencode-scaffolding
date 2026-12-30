---
name: command-writer
description: "Use when creating or updating one thin OpenCode custom slash command in commands/ or .opencode/commands/."
selection:
  role: owner
  tags:
    actions:
      - create command
      - update command
    inputs:
      - command requirements
      - prompt template
    outputs:
      - OpenCode slash command
    topics:
      - OpenCode commands
      - slash commands
      - command templates
  use_when:
    - creating or updating a thin OpenCode slash command in commands/ or .opencode/commands/
  not_for:
    - creating or updating OpenCode agents (use agent-writer)
    - creating reusable multi-step skills (use skill-factory)
    - general opencode.json configuration
    - executing the workflow a command describes
class: operation
---

# Authoring Thin OpenCode Commands

Create or update one thin OpenCode V2 custom slash command under `commands/` (global
config repo) or `.opencode/commands/` (project repo). Keep commands short and ergonomic:
accept arguments, inject only small read-only context when helpful, optionally route to
an agent or model, and delegate substantive procedures to an existing skill or agent.

## Conditional Loads

- `markdown-writing-guide` — Load via the `skill` tool in direct use before drafting or
  revising command prose; in a canonical task packet, use it when declared and loaded.
  Read `markdown-writing-guide -> reference/writing-quality.md` and keep OpenCode
  frontmatter and template syntax authoritative.

## Procedure

1. **Validate scope, thinness, and target path.** Resolve one target file inside
   `commands/` or `.opencode/commands/` (nested subdirectories are valid). Return
   `BLOCKED: <reason>` if the request targets an agent, skill, arbitrary non-command
   file, or execution of the command's workflow. If the request really calls for a
   reusable multi-step manual or a persistent permission profile, note that the logic
   belongs in `skill-factory` or `agent-writer` and keep the command itself a thin
   entry point.
2. **Check for built-in collisions and inspect neighbors.** Verify the command filename
   does not unintentionally shadow a built-in OpenCode slash command (`/init`, `/undo`,
   `/redo`, `/share`, `/help`, `/compact`, `/new`, `/models`, `/sessions`, `/editor`,
   `/export`, `/themes`, `/thinking`). Read related commands in the target directory plus
   any referenced agent or skill so naming, argument handling, and permissions align.
3. **Consult the specification.** Read [OpenCode Command Specification](./reference/command-specification.md)
   when using positional arguments (`$1`, `$2`), shell output injection (`` !`...` ``),
   or `agent`/`model`/`subagent` routing.
4. **Author minimal valid V2 frontmatter.** Include `description` (short TUI `/`
   autocomplete trigger line). Add optional `agent`, `model` (supporting
   `provider/model#variant`), or `subagent` (`true` for a background child session,
   `false` to force the current session) only when the command needs routing, a model
   override, or background child execution. Use `subagent` rather than deprecated
   `subtask`, and omit `template` from Markdown frontmatter because the body is the
   template.
5. **Draft a thin prompt template body.** Aim for ~5–20 lines matched to complexity — do
   not force ceremony headings (`## Workflow`, `## Constraints`) onto simple shortcuts.
   - Define `$ARGUMENTS` (or `$1`, `$2`) cleanly and state fallback behavior when
     arguments are omitted so the model does not guess inputs.
   - Keep `` !`...` `` shell injections strictly read-only, fast, output-bounded, and
     safe on expected non-zero exits; leave untrusted arguments out of shell blocks.
   - Instruct the agent to `read` repository files on demand rather than writing `@path`
     in the template.
   - When non-trivial workflow rules exist in a skill, instruct the agent to load that
     skill via the `skill` tool rather than duplicating its steps in the command body.
6. **Verify references, safety, and parity.** Confirm every named skill resolves to an
   existing `skills/<name>/SKILL.md`, any `agent` in frontmatter resolves to a real
   built-in or custom agent whose `permissions` allow the tools and skills the body
   requests, and no accidental literal `` !`...` `` or `$ARGUMENTS` expansion traps exist
   in explanatory text.
7. **Lint the modified file.** Run the repository Markdown linter and fix every
   diagnostic before reporting completion:
   ```sh
   make -C <effective-repo-root> lint-md 'MD=<target-path>'
   ```
   (Equivalent direct CLI: `bun run --cwd <effective-repo-root>/scripts/node lint:md -- <target-path>`.)
8. **Report results concisely.** List files read, the exact command file written,
   verified agent/skill references, any built-in override note, and the observed lint
   exit status.

## High-Frequency Gotchas

- **Shell injections run pre-LLM outside tool permissions:** OpenCode expands argument
  placeholders first and then evaluates `` !`cmd` `` with user privileges before model
  approval. Keep snippets read-only and bounded (such as `git status --short` or
  `git diff --stat`), never mutate state, and never substitute untrusted arguments into
  shell blocks.
- **Stored templates do not expand `@path`:** Writing `@README.md` inside a command file
  leaves literal `@README.md` text in the prompt; instruct the agent to call `read`, or
  have the user attach files in the composer when running the command.
- **Empty `$ARGUMENTS` hallucination trap:** Invoking `/cmd` with no arguments replaces
  `$ARGUMENTS` (and `$1`) with an empty string. Always include an explicit fallback
  (for example, inspecting staged changes or asking for the target) when arguments are
  optional.
- **Keep commands thin:** Putting 150 lines of workflow prose inside `commands/` breaks
  reuse and drifts from skills. Put reusable rules in a skill and have the command load
  it via the `skill` tool.
- **Silent built-in shadowing:** A file named `init.md`, `help.md`, or `compact.md`
  overrides OpenCode's native command of the same name. Override built-ins only when
  explicitly requested.
- **`agent` + `subagent` interaction:** Targeting a `mode: subagent` agent runs in a
  background child session automatically unless `subagent: false` is set; set
  `subagent: true` explicitly to isolate a `primary` agent run into a background child
  session.

## Output

Return a concise summary naming the command file written, related commands and targets
inspected, resolved agent/skill references, and the observed `lint-md` exit status.

## Reference

- [OpenCode Command Specification](./reference/command-specification.md) — Discovery,
  built-in command list, native V2 frontmatter fields, template expansion mechanics, and
  concise thin-command examples.
