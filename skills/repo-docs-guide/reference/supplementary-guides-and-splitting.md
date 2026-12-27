# Supplementary Guides And Progressive-Disclosure Splitting

Keep `README.md` focused on evaluation and quickstart by moving deeper operational,
contributor, architectural, and agent-specific content into dedicated files only when
project complexity or audience demands it.

## Split Triggers And Phased Rollout

Use line counts and audience boundaries as pragmatic triggers rather than rigid quotas:

- **Under ~200 lines (`README.md`):** Healthy landing page; keep everything in one file
  unless distinct audiences (end-users vs. local contributors) collide.
- **200–400 lines:** Prune secondary configuration matrices, troubleshooting lists, and
  deep internals into linked guides.
- **Over ~400 lines (or install >10–15 lines):** Split immediately so human readers and
  coding agents do not scroll past noise to reach core usage.
- **Phased rollout (never dump empty stubs on day one):**
  - *Day 1 (greenfield / private):* Concise `README.md` + `LICENSE`.
  - *Complex install or local dev setup:* Extract `INSTALL.md` and/or `SETUP.md`.
  - *External or team contributors:* Add `CONTRIBUTING.md` (and GitHub community health
    files per `github-conventions -> reference/community-health-and-docs-ci.md`).
  - *Tagged releases:* Add `CHANGELOG.md` (or use GitHub Releases with generated notes).
  - *Larger codebases (~10k+ LoC or multi-subsystem repos):* Add `ARCHITECTURE.md` and
    multi-page `docs/`.

## Root Supplementary Guide Contracts

Each root supplementary file serves one distinct reader and job:

- **`INSTALL.md` (or `BUILD.md`) — End-user installation matrices:** Extract when
  installing requires OS-specific prerequisites, package managers, container images,
  cross-compilation, or building from source. Keep the single most common command in
  `README.md` and link here for alternatives.
- **`SETUP.md` — Developer environment and local services:** Separate contributor
  onboarding from end-user installation—environment variable templates (`.env.example`),
  local databases/services, toolchains, linters, test commands, and verification gates.
- **`CONTRIBUTING.md` — Contribution workflow:** Explain how to file bugs or feature
  requests, branch/commit/PR expectations, local test gates that must pass before
  opening a PR, and link to `CODE_OF_CONDUCT.md` when applicable. Link to `SETUP.md`
  instead of duplicating setup steps.
- **`CHANGELOG.md` — Human-readable release history (Keep a Changelog `1.1.0`):**
  Maintain an `## [Unreleased]` header followed by reverse-chronological SemVer
  releases (`## [1.2.0] - YYYY-MM-DD`) grouped under `Added`, `Changed`, `Deprecated`,
  `Removed`, `Fixed`, and `Security`, with explicit callouts for breaking changes and
  Git tag comparison links at the bottom. Skip hand-edited changelogs when a repository
  relies exclusively on automated GitHub Release notes.
- **`ARCHITECTURE.md` — Bird's-eye contributor code map (`matklad` convention):** Target
  a concise (<10 minute) read for non-trivial codebases covering:
  - a 2–3 sentence system overview and primary design constraint;
  - a physical code map answering "where is the module that does X?";
  - component interactions and data flow across boundaries;
  - core invariants and deliberate architectural trade-offs.
  Omit volatile line-level implementation details, function lists, and internal
  refactors that rot on every PR.

## Organizing Multi-Page `docs/` With Diátaxis

Create a `docs/` directory once multiple standalone guides exist, partitioning pages by
reader intent without mixing quadrants inside one document:

- **`docs/tutorials/` (learning-oriented):** Guided, safe hands-on lessons that walk a
  newcomer from zero to a working result. Avoid branching options or deep theory.
- **`docs/how-to/` (goal-oriented):** Direct recipes solving a concrete real-world task
  for a competent user ("How to rotate signing keys", "How to run behind Nginx").
- **`docs/reference/` (information-oriented):** Dry, complete, factual lookup material
  (CLI flags, environment variables, schema fields, error codes) with zero chatty prose.
- **`docs/explanation/` (understanding-oriented):** Conceptual background, design
  rationale, threat models, and architectural trade-offs answering "why".

Adopt Diátaxis iteratively—create only the subdirectories that hold real documents,
never empty placeholder folders.

## Human `README.md` Vs. Opt-In Machine `AGENTS.md`

Humans and AI coding agents need fundamentally different documents:

- **`README.md` stays human-first:** Narrative pitch, user quickstart, capability
  overview, and pointers to deeper guides. Keep agent-specific prompt rules and tool
  guardrails out of `README.md`.
- **`AGENTS.md` is strictly opt-in:** Create `AGENTS.md` only when explicitly requested
  or when the repository has concrete, non-obvious operational rules an AI agent would
  otherwise get wrong. Do not scaffold boilerplate `AGENTS.md` files on greenfield repos
  by default.
- **When creating `AGENTS.md`, keep it compact (<150 lines) and strictly operational:**
  - exact build, lint, format, and test wrapper commands (for example, `uv run pytest`
    instead of bare `pytest`);
  - hard module/layer import boundaries and canonical reference files to mimic;
  - non-obvious repo gotchas, safety invariants, or generated-file rules.
  Omit generic advice ("write clean code", "follow best practices") and facts already
  obvious from manifest files. In large monorepos, place nested `AGENTS.md` files inside
  package subdirectories and link to existing `docs/` instead of duplicating prose.
