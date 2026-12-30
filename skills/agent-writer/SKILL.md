---
name: agent-writer
description: "Use when creating or updating one OpenCode agent Markdown file in agents/ or .opencode/agents/."
selection:
  role: owner
  tags:
    actions:
      - create agent
      - update agent
    inputs:
      - agent requirements
      - existing agent file
    outputs:
      - OpenCode agent definition
    topics:
      - OpenCode agents
      - agent permissions
      - agent prompts
  use_when:
    - creating or updating an OpenCode agent in agents/ or .opencode/agents/
  not_for:
    - creating custom slash commands (use command-writer)
    - creating or editing skills (use skill-factory)
    - general opencode.json provider or MCP configuration
    - running or delegating tasks through an agent
class: operation
---

# Authoring OpenCode Agents

Create or update one OpenCode V2 agent Markdown file under `agents/` (global config
repo) or `.opencode/agents/` (project repo). Default to a simple, direct `primary` agent
with `subagent` denied: a clear mission statement, notable skills to load on demand,
concise operating instructions, and real boundaries.

## Conditional Loads

- `markdown-writing-guide` — Load via the `skill` tool in direct use before drafting or
  revising agent prose; in a canonical task packet, use it when declared and loaded. Read
  `markdown-writing-guide -> reference/writing-quality.md` and keep OpenCode frontmatter
  and capability contracts authoritative.

## Procedure

1. **Validate scope and target path.** Resolve the single target path inside `agents/` or
   `.opencode/agents/` (nested paths such as `agents/team/reviewer.md` are valid). Return
   `BLOCKED: <reason>` if the request targets a skill, slash command, arbitrary non-agent
   file, or runtime task execution, or if the agent's core role is missing.
2. **Inspect neighboring agents and `opencode.json`.** Read related agents in the target
   directory to align naming, permission rules, and skill references. Check the owning
   `opencode.json` (if present) for an `agents.<id>` entry so environment-driven `model`
   bindings or overrides do not silently diverge from the Markdown file.
3. **Consult the specification.** Read [OpenCode Agent Specification](./reference/agent-specification.md)
   before choosing non-default frontmatter fields, custom `permissions` rules, or
   non-primary modes.
4. **Author valid native V2 frontmatter.** Include `description` (concise trigger
   summary) and explicit `mode` (default `primary`). Set ordered `permissions` rules
   (`action`, `resource`, `effect`) to enforce hard tool walls — default to broad direct
   access with `subagent` denied, or tighter read-only rules when the role forbids edits
   or shell commands. Use native V2 fields only, adding optional keys (`model` with
   optional `#variant`, `steps`, `color`, `hidden`, `disabled`, `name`) when
   requirements need them.
5. **Draft the agent prompt body.** Apply `markdown-writing-guide` principles (lead with
   the mission, positive directives, state each obligation once) and structure the body
   around the agent's actual role:
   - **Mission statement:** State what the agent owns, where its scope ends, and whether
     it works directly without sub-delegation.
   - **Skills to load:** List the key skills explicitly relevant to this role, framed as
     notable starting skills rather than an exclusive whitelist. Instruct the agent to
     load skills through the `skill` tool before relying on them and to load other
     materially relevant skills as needed.
   - **Basic instructions:** Give concise operating rules for grounding in repository
     files, asking focused questions only on genuine ambiguity, and running applicable
     checks before finishing.
   - **Boundaries:** State only real scope, safety, and honesty limits (such as never
     fabricating tool results or skill loads).
6. **Verify invariants and references.** Confirm every named skill resolves to an
   existing `skills/<name>/SKILL.md`, every tool or skill referenced in the prompt is
   permitted by `permissions` (and not locked down to only the listed skills unless
   requested), catch-all wildcard rules (`action: "*"`, `resource: "*"`) appear before
   narrower exceptions, and no undocumented frontmatter keys were invented.
7. **Lint the modified file.** Run the repository Markdown linter and resolve every
   diagnostic before reporting completion:
   ```sh
   make -C <effective-repo-root> lint-md 'MD=<target-path>'
   ```
   (Equivalent direct CLI: `bun run --cwd <effective-repo-root>/scripts/node lint:md -- <target-path>`.)
8. **Report results concisely.** List files read, the exact agent file written, verified
   skill references, any paired `opencode.json` `agents.<id>` model binding needing
   manual sync, and the observed lint command exit status.

## High-Frequency Gotchas

- **Avoid mixing V1 and V2 frontmatter:** Once a file uses any native V2 field
  (`permissions`, `request`, `system`, `disabled`), OpenCode parses it as V2 and ignores
  legacy V1 keys (`permission`, `tools`, `temperature`, `top_p`, `variant`, `disable`)
  with log warnings. Omit undocumented keys such as `version` so nothing leaks into
  `request.body`.
- **Last-match-wins permissions:** In `permissions` lists, place broad wildcard rules
  (`action: "*"`, `resource: "*"`) first and narrower exceptions below them. Putting an
  allow-all or deny-all rule last silently overrides every rule above it.
- **Permission–prose parity:** Enforce hard restrictions (such as `subagent` deny or
  `edit` deny) in `permissions`, never in prose alone — and never instruct the agent to
  call a tool or skill its `permissions` list denies.
- **Non-exclusive skill lists:** Listing notable skills in the prompt helps discovery; do
  not add a restrictive `skill` deny-all rule unless the user explicitly wants to block
  all other skills.
- **Single-source ownership with `opencode.json`:** OpenCode auto-discovers
  `agents/<id>.md` directly; do not wire `system: "{file:./agents/<id>.md}"` or duplicate
  `permissions` in `opencode.json`. Reserve `opencode.json` `agents.<id>` for
  environment-driven `model` bindings or machine-local overrides, and flag any mismatch
  rather than editing `opencode.json` unasked.

## Output

Return a concise summary naming the agent file written, neighboring agents and
`opencode.json` inspected, resolved skill references, any `opencode.json` sync note, and
the observed `lint-md` exit status.

## Reference

- [OpenCode Agent Specification](./reference/agent-specification.md) — Discovery and
  precedence, official OpenCode V2 frontmatter fields, ordered `permissions` actions and
  profiles, and a worked simple direct-agent skeleton.
