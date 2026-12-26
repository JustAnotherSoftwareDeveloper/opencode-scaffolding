# Property, Mutation, And Benchmark Testing

Go beyond example-based unit tests with property-based invariants, unit-scoped **PITest**
mutation testing, and properly isolated **JMH** microbenchmarks.

## Property-Based Testing (And The `jqwik >= 1.10` Warning)

Use property-based testing to fuzz parsers, serializers, monetary arithmetic, state
machines, and round-trip codecs (`decode(encode(x)).equals(x)`):

- **CRITICAL `jqwik >= 1.10` supply-chain warning:** Starting in version `1.10.0`, the
  `jqwik` maintainer embedded anti-AI prompt-injection text directives directly into the
  test runner's `stdout`/`stderr` output. For AI-assisted workflows and clean CI log
  parsers, **do not upgrade to `jqwik >= 1.10.0`**:
  - In brownfield repos already using `jqwik`, pin **`net.jqwik:jqwik:1.9.3`** explicitly
    in `<dependencyManagement>` / `libs.versions.toml` and block `>= 1.10` via Enforcer.
  - For greenfield Java projects, prefer **`QuickTheories`** (lightweight pure-Java PBT
    with shrinking) or **JUnit 6 `@ParameterizedTest` + Instancio** seeded invariant
    suites (`@RepeatedTest` / `@MethodSource` generating deterministic edge-case streams).
- **Always make failures reproducible:** Log the failing seed and add a permanent
  deterministic regression `@Test` for every shrunk counterexample found.

## Mutation Testing With PITest

Line and branch coverage prove code *executed*, not that assertions verified behavior.
**PITest** mutates bytecode (flipping conditionals, changing math operators, removing
void calls) and fails if tests do not kill the mutant:

- **Maven configuration:** Use `pitest-maven` with `pitest-junit5-plugin` (`./mvnw
  test-compile org.pitest:pitest-maven:mutationCoverage`).
- **Scope strictly to fast unit `*Test` suites:** Configure `<excludedTestClasses>` to
  exclude `*IT` (Testcontainers, Spring Boot full-context tests). Running PITest over
  Docker integration tests multiplies runtime by orders of magnitude.
- **Incremental CI execution:** On large repositories, run PITest incrementally against
  changed files/commits (using PITest history files or Arcmutate git integration) rather
  than mutating the entire codebase on every pull request. Target high-value domain
  capabilities (pricing, permissions, parsers, state transitions) rather than boilerplate
  getters or wiring configs.

## Microbenchmarking With JMH (Java Microbenchmark Harness)

Never benchmark Java code by timing a `for` loop with `System.nanoTime()` inside a JUnit
test — the JIT compiler performs dead-code elimination, constant folding, loop unrolling,
and on-stack replacement (OSR) that make naive timings meaningless:

- **Always use JMH** (`jmh-core` + `jmh-generator-annprocess` in `<annotationProcessorPaths>`)
  in a **dedicated benchmark module or Maven profile** separate from unit tests.
- **Mandatory JMH hygiene:**
  - Return computed values from `@Benchmark` methods or feed them into a JMH `Blackhole`
    (`bh.consume(result)`) to prevent dead-code elimination.
  - Use explicit `@Fork(value = 2)`, `@Warmup(iterations = 5)`, and
    `@Measurement(iterations = 5)` so C2 JIT reaches steady state across clean JVMs.
  - Keep benchmark inputs in `@State(Scope.Benchmark)` fields rather than compile-time
    constants (avoids constant folding).
- **Never drive WireMock or network I/O inside JMH `@Benchmark` methods:** JMH measures
  nanosecond/microsecond CPU and allocation behavior (`-prof gc`). Running Jetty/WireMock
  or loopback sockets inside JMH measures OS TCP scheduling noise and exhausts ephemeral
  ports; use real load-testing tools (Gatling, k6) for HTTP throughput/latency testing.
