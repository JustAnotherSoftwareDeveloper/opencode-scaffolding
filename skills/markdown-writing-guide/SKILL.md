---
name: markdown-writing-guide
description: "Use as passive guidance when authoring or substantively revising prose in Markdown or Markdown-like content, including decision visibility, plain claims, single obligations, and purposeful structure."
selection:
  role: reference
  tags:
    actions: [review prose, improve prose]
    inputs: [prose requirements, draft prose]
    outputs: [writing quality guidance]
    topics: [Markdown prose]
    constraints: [substantive prose authoring or revision]
  use_when:
    - Substantive prose is authored or revised in Markdown or Markdown-like content
  not_for:
    - Code or non-prose work with no authored prose
    - Mechanical edits or deterministic rendering that does not author or revise prose
  supports: [agent-factory, command-factory, generic-analysis, generic-research, proposal, skill-factory, skill-reviewer, plan-writer, breakdown-tasks, task-delegation, dispatch-decompose, generic-executor]
class: documentation
---

# Markdown Writing Guide

Use this passive reference when authoring or revising prose in Markdown. Select it for
substantive writing work, not merely because a file ends in `.md`.

Core method: lead with the decision, make plain claims, state each obligation once,
prefer positive directives, let structure serve the task, and run one tight revision pass.

## Documentation Files

- [Writing Quality](reference/writing-quality.md) — The core method: decision visibility,
  plain claims, positive framing, single obligations, purposeful structure, concision,
  and one-pass revision.
- [Writing Methods By Task](reference/writing-methods-by-task.md) — Short before-and-after
  examples for procedures, policies, reports, and reference docs.

## Local Contract Precedence

The owning workflow or artifact schema always takes precedence. Keep required headings,
fields, order, and evidence labels intact; apply this guide only to prose you are
actually authoring or revising.

This skill is passive and non-transitive. For cross-skill use, load it explicitly and
read `markdown-writing-guide -> reference/writing-quality.md`.
