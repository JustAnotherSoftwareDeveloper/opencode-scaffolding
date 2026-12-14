---
name: skill-authoring-guide
description: "Use when authoring, maintaining, or reviewing OpenCode skill metadata, instructions, progressive disclosure, cross-references, or migrations."
selection:
  role: reference
  tags:
    topics:
      - skill selection profiles
      - skill authoring
      - skill maintenance
    outputs:
      - valid skill metadata
      - effective skill instructions
  use_when:
    - creating, updating, migrating, or reviewing an OpenCode skill workspace
  not_for:
    - executing a skill creation, update, or conformance review workflow directly
class: documentation
---

# Skill Authoring Guide

Use this passive reference to write, maintain, or review one OpenCode skill: its
selection profile, agent instructions, disclosure layout, cross-references, and
validation gate.

## Reference Files

- [Frontmatter Rules](./reference/frontmatter-rules.md) — Required fields, roles,
  optional fields, and schema limits.
- [Tagging Guide](./reference/tagging-guide.md) — Request-facing grouped tags,
  `use_when`, `not_for`, `aliases`, and `supports`.
- [Trigger Evaluation](./reference/trigger-evaluation.md) — Testing positive,
  near-miss neighbor, and negative requests.
- [Authoring Style](./reference/authoring-style.md) — Token-cost discipline, degrees of
  freedom, worker compatibility, gotchas, positive framing, and `TABLE-001`.
- [Skill Cross-References](./reference/cross-references.md) — Explicit skill loading
  and canonical `skill -> path` reference syntax.
- [Progressive Disclosure](./reference/progressive-disclosure.md) — Keeping `SKILL.md`
  lean, when to split references, and the 9 rules enforced by `check-skill`.
- [Maintenance And Migration](./reference/maintenance-and-migration.md) — Updating
  existing skills, retiring legacy metadata, running `check-skill`, and common pitfalls.

Run the canonical gate after any edit to a skill workspace:
`make -C <effective-repo-root> check-skill 'SKILL=skills/<name>'` (add
`'REQUIRE=reference/a.md:reference/b.md'` when a run introduces required operative
references).
