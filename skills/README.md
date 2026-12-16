# Skills

Browse these broad work-area groups to find a likely skill. When one matches your request, load it through the skill tool before relying on its guidance; use its references only through the loaded skill.

## Planning References

- [`planning-pipeline-architecture`][planning-architecture] —
  lifecycle and handoff planning.
- [`skill-architect`][architect] — skill class boundaries, deterministic script offloading, and platform layout.
- [`python-domain-planning`][python-planning] — Python workflow router mapping project
  setup, CLI, web service/Docker, feature, test, tooling, and packaging workflows to
  slices and guides.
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
- [`python-style-guide`][python-style] — enterprise Python code craft, enums,
  dataclasses, typing, errors, async/logging idioms, code-level pytest craft, and
  anti-LLM-slop patterns.
- [`python-architecture-guide`][python-architecture] — high-level Python system
  architecture: `src/lib/<capability>/`, CLIs, FastAPI/ASGI, SQLAlchemy/Alembic,
  workers, runtime/concurrency, OpenTelemetry/structlog, security, and `uv` Dockerfiles.
- [`python-tooling-guide`][python-tooling] — `uv` and workspaces, library selection and
  pinning, Ruff, Pyright/Mypy/`ty`, Hatchling/`uv_build`/native builds, CI/`pre-commit`,
  and OIDC Trusted Publishing.
- [`python-testing-guide`][python-testing] — high-level pytest suite architecture,
  verified fakes, factories, Testcontainers + SQLAlchemy savepoints, `pytest-asyncio` 1.x,
  `pytest-xdist`, Hypothesis/contract/mutation testing, and branch coverage.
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
- [`enterprise-python-writer`][enterprise-python] — thin unified operational owner for
  user Python 3.11+ applications, services, CLIs, libraries, tests, tooling, Dockerfiles,
  and packaging.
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
[enterprise-python]: ./enterprise-python-writer/SKILL.md
[python-style]: ./python-style-guide/SKILL.md
[python-architecture]: ./python-architecture-guide/SKILL.md
[python-tooling]: ./python-tooling-guide/SKILL.md
[python-testing]: ./python-testing-guide/SKILL.md
[node-planning]: ./node-domain-planning/SKILL.md
[node-project-context]: ./node-project-reference/SKILL.md
[node-source-style]: ./node-source-style-guide/SKILL.md
[node-production]: ./node-project-writer/SKILL.md
[node-project-tests]: ./node-project-test-writer/SKILL.md
[node-dependencies]: ./node-project-dependencies/SKILL.md
[node-quality]: ./node-quality-workflow/SKILL.md
[node-distribution]: ./node-package-distribution/SKILL.md
