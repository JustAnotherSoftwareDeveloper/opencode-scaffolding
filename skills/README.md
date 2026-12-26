# Skills

Browse these broad work-area groups to find a likely skill. When one matches your request, load it through the skill tool before relying on its guidance; use its references only through the loaded skill.

## Planning References

- [`planning-pipeline-architecture`][planning-architecture] —
  lifecycle and handoff planning.
- [`skill-architect`][architect] — skill class boundaries, deterministic script offloading, and platform layout.
- [`python-domain-planning`][python-planning] — Python workflow router mapping project
  setup, CLI, web service/Docker, feature, test, tooling, and packaging workflows to
  slices and guides.
- [`typescript-domain-planning`][typescript-planning] — TypeScript (Bun-first and
  Node.js) workflow router mapping project setup, CLI, web service/Docker, feature, test,
  tooling, and npm packaging workflows to slices and guides.
- [`java-domain-planning`][java-planning] — Java (Maven-first and Gradle parity)
  workflow router mapping project setup, CLI, Spring Boot/Hibernate service/Docker,
  feature, legacy upgrade, test, tooling, and library packaging workflows to slices and
  guides.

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
- [`typescript-style-guide`][typescript-style] — enterprise TypeScript code craft,
  `as const` unions, Zod v4 boundaries, typing, errors/resource safety, async/Pino idioms,
  code-level test craft, and anti-LLM-slop patterns.
- [`typescript-architecture-guide`][typescript-architecture] — high-level Bun-first and
  Node.js LTS architecture: `src/lib/<capability>/`, CLIs, Hono/`Bun.serve` & Fastify v5,
  Drizzle/PostgreSQL, BullMQ workers, runtime/concurrency, Pino/OpenTelemetry, security,
  and multi-stage Dockerfiles.
- [`typescript-tooling-guide`][typescript-tooling] — Bun and `pnpm` 10+ workspaces,
  library selection and supply-chain controls, strict `tsconfig`, Biome v2/ESLint,
  `tsdown`/`bun build`, `exports`/`publint`/`attw`, CI, and npm OIDC Trusted Publishing.
- [`typescript-testing-guide`][typescript-testing] — high-level TypeScript test suite
  architecture: `bun test`, Vitest v3/v4, `node:test`, verified fakes, Testcontainers,
  MSW v2, `fast-check`, StrykerJS mutation testing, and coverage engines.
- [`java-style-guide`][java-style] — enterprise Java code craft: package visibility,
  Data-Oriented Programming records/sealed ADTs, JSpecify 1.0 nullability, `var`,
  Streams/Gatherers, JLS Ch. 13 binary compatibility, resource safety, `///` Markdown
  Javadoc, JUnit/AssertJ craft, and anti-LLM-slop patterns.
- [`java-architecture-guide`][java-architecture] — high-level Java system architecture:
  modular monolith layout, Picocli CLIs, Spring Boot 4 & non-Spring APIs, Hibernate 7/JPA
  + Flyway, outbox/Kafka/ShedLock workers, Virtual Threads/JVM runtime, OpenTelemetry,
  OWASP/Docker, and Java 8 → 25 legacy migrations.
- [`java-tooling-guide`][java-tooling] — Maven 3.9/4.0 and Gradle 9 builds, BOMs and
  stdlib-first dependency hygiene, `javac` + JSpecify/Error Prone/NullAway, Spotless +
  Palantir Java Format, Checkstyle/OpenRewrite, packaging, CI, and Maven Central Portal
  publishing.
- [`java-testing-guide`][java-testing] — high-level Java test suite architecture:
  Surefire/Failsafe, JUnit 6/Vintage, Spring TestContext caching & Boot 4
  `MockMvcTester`/`RestTestClient`/`@MockitoBean`, Testcontainers 2.0 + Hibernate N+1
  (`datasource-proxy`), WireMock 3, ArchUnit `FreezingArchRule`, PITest, JMH, and
  multi-module JaCoCo coverage.

## Operations

- [`breakdown-tasks`][decomposition] — decompose requests into cohesive,
  verifiable task packets.
- [`commit-work`][commit-work] — commit scoped logical changes with structured
  multi-line commit messages.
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
- [`enterprise-typescript-writer`][enterprise-typescript] — thin unified operational
  owner for TypeScript-only Bun and Node.js applications, services, CLIs, libraries,
  tests, tooling, Dockerfiles, and npm packaging.
- [`enterprise-java-writer`][enterprise-java] — thin unified operational owner for
  Java-only Maven and Gradle applications, services, CLIs, libraries, legacy upgrades,
  tests, tooling, Dockerfiles, and Maven Central packaging.

## Inline Checklists

- [`adaptive-delegation`][adaptive-delegation] — triage requests into inline
  execution or bounded worker slices without `.tasks/` decomposition.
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
[adaptive-delegation]: ./adaptive-delegation/SKILL.md
[architect]: ./skill-architect/SKILL.md
[agent-writer]: ./agent-writer/SKILL.md
[authoring]: ./skill-authoring-guide/SKILL.md
[command-writer]: ./command-writer/SKILL.md
[linux-cli]: ./linux-cli-conventions/SKILL.md
[markdown-writing]: ./markdown-writing-guide/SKILL.md
[templates]: ./skill-template-library/SKILL.md
[task-contract]: ./task-contract/SKILL.md
[commit-work]: ./commit-work/SKILL.md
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
[typescript-planning]: ./typescript-domain-planning/SKILL.md
[enterprise-typescript]: ./enterprise-typescript-writer/SKILL.md
[typescript-style]: ./typescript-style-guide/SKILL.md
[typescript-architecture]: ./typescript-architecture-guide/SKILL.md
[typescript-tooling]: ./typescript-tooling-guide/SKILL.md
[typescript-testing]: ./typescript-testing-guide/SKILL.md
[java-planning]: ./java-domain-planning/SKILL.md
[enterprise-java]: ./enterprise-java-writer/SKILL.md
[java-style]: ./java-style-guide/SKILL.md
[java-architecture]: ./java-architecture-guide/SKILL.md
[java-tooling]: ./java-tooling-guide/SKILL.md
[java-testing]: ./java-testing-guide/SKILL.md
