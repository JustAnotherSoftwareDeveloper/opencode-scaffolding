---
name: repo-docs-guide
description: "Use as passive reference when authoring, restructuring, or auditing repository README.md files, supplementary guides (SETUP.md, INSTALL.md, CONTRIBUTING.md, ARCHITECTURE.md, CHANGELOG.md, docs/), or opt-in AGENTS.md documentation."
selection:
  role: reference
  tags:
    outputs: [repository documentation guidance]
    topics:
      - repository README craft
      - supplementary documentation splitting
      - Diataxis docs architecture
      - anti-LLM-slop documentation
      - AGENTS.md separation
    environments: [Git repository, Markdown]
    constraints: [passive reference, no execution authority]
  use_when:
    - writing or overhauling a repository README.md so it reads like a developer storefront rather than an LLM manual
    - splitting README content into SETUP.md, INSTALL.md, CONTRIBUTING.md, ARCHITECTURE.md, CHANGELOG.md, docs/, or AGENTS.md
    - auditing repository documentation for bloat, broken links, unverified commands, or doc drift
  not_for:
    - general sentence-level prose quality across proposals, audits, or skills (use markdown-writing-guide)
    - GitHub CLI operations, .github/ community health file precedence, or Actions CI setup (use github-conventions)
    - initializing Git repositories or provisioning GitHub remotes (use setup-github-repo)
    - executing file edits or repository mutations without an owning operation (use generic-executor or setup-github-repo)
  supports: [setup-github-repo, generic-executor, generic-audit, generic-analysis]
class: documentation
---

# Repository Documentation Architecture And README Craft

Passive reference for designing, writing, splitting, and maintaining developer-grade
repository documentation (`README.md` and supplementary guides). Load only the reference
files relevant to the current task.

## High-Frequency Rules

- **Treat `README.md` as a verified storefront, not an exhaustive manual:** Target under
  ~200 lines answering what the project does, why it exists, how to install and run it in
  the shortest working path, where deeper docs live, and how it is licensed.
- **Verify every command, path, and flag against the actual repository:** Broken
  quickstart snippets destroy trust faster than sparse docs. Remove any example or claim
  you cannot confirm from the codebase.
- **Strip LLM-manual slop before committing:** Replace hype adjectives (*blazing-fast,
  seamless, cutting-edge, robust*) and filler verbs (*delve, leverage, tapestry*) with
  concrete behavior, measurable limits, and explicit non-goals. Skip emoji-prefixed
  headings and leftover template placeholders.
- **Split by audience and depth, not on day one:** Start a greenfield private repo with
  a concise `README.md` and `LICENSE`; extract `INSTALL.md`, `SETUP.md`,
  `CONTRIBUTING.md`, `CHANGELOG.md`, `ARCHITECTURE.md`, or Diátaxis `docs/` only when
  content outgrows the README or external adoption requires them.
- **Keep `AGENTS.md` strictly opt-in and separate from `README.md`:** Never turn the
  human-facing README into an AI instruction manual. Create a compact `AGENTS.md` only
  when requested or when non-obvious repository commands, module boundaries, or gotchas
  exist.
- **Honor the target repository's active Markdown linter:** Follow repo-local lint rules
  (for example, omitting Markdown tables when `no-tables` is enforced) rather than
  forcing a rigid external template.

## Documentation Files

- [README Storefront And Anti-Slop Craft](reference/readme-storefront-and-anti-slop.md) —
  Landing-page anatomy, concrete before/after anti-slop rewrites, portable GFM features
  (relative links, Mermaid, alerts, `<picture>` dark/light images), and Minimum Viable
  Documentation maintenance rules.
- [Supplementary Guides And Splitting](reference/supplementary-guides-and-splitting.md) —
  Length and complexity split triggers, audience contracts for `INSTALL.md`, `SETUP.md`,
  `CONTRIBUTING.md`, `CHANGELOG.md`, `ARCHITECTURE.md`, Diátaxis `docs/`, and opt-in
  `AGENTS.md` separation.

## Scope And Precedence

- Existing repository documentation structure, style guides, and Markdown lint configs
  take precedence over defaults here unless refactoring is explicitly requested.
- For general sentence-level prose craft (decision visibility, plain claims, positive
  directives, one-pass revision), explicitly load `markdown-writing-guide` and read
  `markdown-writing-guide -> reference/writing-quality.md`.
- For GitHub-specific `.github/` discovery paths, Community Profile files, starter
  `.tmpl` scaffolds, and Docs-as-Code GitHub Actions CI, explicitly load
  `github-conventions` and read
  `github-conventions -> reference/community-health-and-docs-ci.md`.
