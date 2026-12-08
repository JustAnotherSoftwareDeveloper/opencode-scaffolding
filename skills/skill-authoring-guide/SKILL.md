---
name: skill-authoring-guide
description: "Use when authoring or reviewing a readable, discriminative skill selection profile."
selection:
  role: reference
  tags:
    topics:
      - skill selection profiles
      - skill authoring
    outputs:
      - valid skill metadata
  use_when:
    - creating or reviewing direct-selection metadata
  not_for:
    - creating or updating skill implementation files
class: documentation
---

# Skill Authoring Guide

Use this guide to create or review one valid, readable skill: its selection profile,
authored body, and entry-point/reference structure. Factory and template maintenance are
separate operations.

## Reference Files

- [Frontmatter rules](./reference/frontmatter-rules.md) — Required fields, roles,
  groups, optionals, and bounds.
- [Tagging guide](./reference/tagging-guide.md) — How to write grouped tags, aliases,
  conditions, and supports.
- [Trigger evaluation](./reference/trigger-evaluation.md) — How to test positive,
  negative, and neighboring requests.
- [Authoring style](./reference/authoring-style.md) — Semantic prose forms, headings,
  examples, and discrimination rules for filled content.
- [Skill cross-references](./reference/cross-references.md) — Explicit skill loading
  and the canonical skill-to-document reference syntax.
- [Progressive disclosure](./reference/progressive-disclosure.md) — When instructions
  stay in `SKILL.md` or move to references, the reader and loader route, mandatory
  common-path retention, one-hop discoverability, and the enforcement status,
  severities, exclusions, and review-only dispositions of the conformance rules.

Read the relevant reference before editing. For a skill workspace change, run the
canonical gate after editing: `make -C <effective-repo-root> check-skill
SKILL=<skill-path> [REQUIRE=<a:b>]`. Retain the gate output separately from human
review.
