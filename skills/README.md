# Skills

Browse these broad work-area groups to find a likely skill. When one matches your request, load it through the skill tool before relying on its guidance; use its references only through the loaded skill.

## Planning References

- [`planning-pipeline-architecture`][planning-architecture] —
  lifecycle and handoff planning.
- [`skill-architect`][architect] — skill class boundaries, deterministic script offloading, and platform layout.
- [`python-domain-planning`][python-planning] — Python change ownership, handoff evidence, and project layers.
- [`node-domain-planning`][node-planning] — Node.js and Bun project structure and outcome boundaries.

## Documentation References

- [`skill-authoring-guide`][authoring] —
  authoring rules, selection profiles, progressive disclosure, and maintenance.
- [`markdown-writing-guide`][markdown-writing] — guidance for authoring and
  revising Markdown prose.
- [`linux-cli-conventions`][linux-cli] — passive reference for GNU/Linux CLI tools,
  shell/pipeline semantics, permissions, `apt`/Flatpak, systemd, GPU/drivers, networking,
  and containers.
- [`skill-template-library`][templates] — canonical profiles, templates, schemas,
  and snippets.
- [`task-contract`][task-contract] — shared semantics for cohesive task slicing,
  contracts, skill assignment, and traceability.
- [`python-project-reference`][python-project-context] — Python project constraints and technical guidance.
- [`python-source-style-guide`][python-style] — source conventions and worked examples.
- [`node-project-reference`][node-project-context] — passive shared project mechanics reference for TypeScript questions in Node.js and Bun projects.
- [`node-source-style-guide`][node-source-style] — passive TypeScript source-style reference for Node.js and Bun projects.

## Operations

- [`breakdown-tasks`][decomposition] — decompose requests into cohesive,
  verifiable task packets.
- [`generic-analysis`][analysis] — produce evidence-calibrated analysis under
  `.analysis/`.
- [`generic-audit`][generic-audit] — run independent read-only audits under
  `.audit/` when no specialized auditor owns the scope.
- [`generic-executor`][generic-execution] — execute bounded work across any
  domain when no specialized operation owns it.
- [`generic-research`][research] — discover external evidence and persist
  `.research/` bundles.
- [`plan-audit`][plan-audit] — independent read-only review when requested: a targeted review of a proposal-linked plan snapshot.
- [`plan-writer`][plan-writing] — create source-preserving plan workspaces with authoritative tasks.json and generated tasks.md.
- [`proposal`][proposals] — create evidence-based decision proposals.
- [`python-project-writer`][python-production] — production behavior and directly coupled regression tests.
- [`python-project-test-writer`][python-project-tests] — standalone test-only changes.
- [`python-quality-workflow`][python-quality] — quality configuration and scoped diagnostics without remediation.
- [`python-project-dependencies`][python-dependencies] — dependency decisions, declarations, locks, and environments.
- [`python-package-distribution`][python-distribution] — distribution metadata, builds, and install checks.
- [`node-project-writer`][node-production] — Node.js and Bun production behavior changes.
- [`node-project-test-writer`][node-project-tests] — standalone test-only changes.
- [`node-project-dependencies`][node-dependencies] — dependency decisions and project environment changes.
- [`node-quality-workflow`][node-quality] — standalone quality configuration and diagnostics.
- [`node-package-distribution`][node-distribution] — package artifacts and consumer validation.

## Inline Checklists

- [`ask-question`][questions] — resolve material ambiguity in one batched
  question call.
- [`dispatch-decompose`][dispatch] — dispatch decomposition to `decomposer` and
  validate its `.tasks/` path.
- [`display-tasks`][display] — render canonical task packets as a user-facing
  summary table.
- [`task-delegation`][delegation] — build one worker packet, dispatch `worker`,
  and validate its report.

## Workspace and Script Workers

- [`agent-writer`][agent-writer] / [`command-writer`][command-writer] —
  create or update simple OpenCode agents and thin slash commands.
- [`skill-factory`][skill-factory] — create or update skill workspaces.
- [`skill-reviewer`][skill-reviewer] — assess existing skill workspaces for
  conformance.
- [`skill-script-python-writer`][python-writer] — default deterministic Python
  scripts and pytest suites under `scripts/python/`.
- [`skill-script-node-writer`][node-writer] — ecosystem-only TypeScript/Bun
  scripts and tests under `scripts/node/`.
- [`skill-script-bash-writer`][bash-writer] — last-resort macOS Bash 3.2
  scripts and Bats tests under `scripts/shell/`.

[planning-architecture]: ./planning-pipeline-architecture/SKILL.md
[architect]: ./skill-architect/SKILL.md
[agent-writer]: ./agent-writer/SKILL.md
[authoring]: ./skill-authoring-guide/SKILL.md
[command-writer]: ./command-writer/SKILL.md
[linux-cli]: ./linux-cli-conventions/SKILL.md
[markdown-writing]: ./markdown-writing-guide/SKILL.md
[templates]: ./skill-template-library/SKILL.md
[task-contract]: ./task-contract/SKILL.md
[decomposition]: ./breakdown-tasks/SKILL.md
[display]: ./display-tasks/SKILL.md
[generic-audit]: ./generic-audit/SKILL.md
[generic-execution]: ./generic-executor/SKILL.md
[research]: ./generic-research/SKILL.md
[plan-audit]: ./plan-audit/SKILL.md
[plan-writing]: ./plan-writer/SKILL.md
[proposals]: ./proposal/SKILL.md
[questions]: ./ask-question/SKILL.md
[analysis]: ./generic-analysis/SKILL.md
[skill-factory]: ./skill-factory/SKILL.md
[skill-reviewer]: ./skill-reviewer/SKILL.md
[bash-writer]: ./skill-script-bash-writer/SKILL.md
[node-writer]: ./skill-script-node-writer/SKILL.md
[python-writer]: ./skill-script-python-writer/SKILL.md
[delegation]: ./task-delegation/SKILL.md
[dispatch]: ./dispatch-decompose/SKILL.md
[python-planning]: ./python-domain-planning/SKILL.md
[python-project-context]: ./python-project-reference/SKILL.md
[python-style]: ./python-source-style-guide/SKILL.md
[python-production]: ./python-project-writer/SKILL.md
[python-project-tests]: ./python-project-test-writer/SKILL.md
[python-quality]: ./python-quality-workflow/SKILL.md
[python-dependencies]: ./python-project-dependencies/SKILL.md
[python-distribution]: ./python-package-distribution/SKILL.md
[node-planning]: ./node-domain-planning/SKILL.md
[node-project-context]: ./node-project-reference/SKILL.md
[node-source-style]: ./node-source-style-guide/SKILL.md
[node-production]: ./node-project-writer/SKILL.md
[node-project-tests]: ./node-project-test-writer/SKILL.md
[node-dependencies]: ./node-project-dependencies/SKILL.md
[node-quality]: ./node-quality-workflow/SKILL.md
[node-distribution]: ./node-package-distribution/SKILL.md
