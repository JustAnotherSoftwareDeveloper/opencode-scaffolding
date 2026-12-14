# Platform Layout And Discovery

Canonical directory layout for OpenCode skills and script-root resolution order.

## Skill Workspace Layout

Each skill lives in its own lowercase, hyphenated directory whose name matches the
frontmatter `name` field:

- Global skills: `~/.config/opencode/skills/<name>/SKILL.md`
- Project-local skills: `.opencode/skills/<name>/SKILL.md` (OpenCode also discovers
  `.claude/skills/<name>/SKILL.md`)
- Optional supporting directories inside a skill: `reference/`, `templates/`, `schemas/`,
  `snippets/`, `examples/`.

## Script Roots

The resolver precedence below matches `scripts/python/src/lib/resolve_script_root/core.py`
and its tests.

### Python

1. Non-empty `OPENCODE_SCRIPTS_PYTHON` environment variable (`env-var`).
2. Project-local `<project-root>/opencode/scripts/python` when that directory exists
   (`project-local`, where `<project-root>` is the explicit argument or current working
   directory).
3. Global fallback `~/.config/opencode/scripts/python` (`global`).

### Node and shell

Node and shell resolve independently of Python's `opencode/` segment:

1. Non-empty `OPENCODE_SCRIPTS_NODE` or `OPENCODE_SCRIPTS_SHELL` override.
2. Project-local `<project-root>/.opencode/scripts/node` or
   `<project-root>/.opencode/scripts/shell` when that directory exists.
3. Global fallback `~/.config/opencode/scripts/node` or
   `~/.config/opencode/scripts/shell`.
