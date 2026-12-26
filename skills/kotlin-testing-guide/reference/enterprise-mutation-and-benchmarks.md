# Enterprise Mutation And Benchmarks

Use mutation testing and microbenchmarking surgically on high-value domain logic and hot
paths — never as blanket slow gates over glue code.

## Scoped Mutation Testing With PITest

- Apply PITest (`info.solidsoft.pitest` in Gradle or `pitest-maven` with
  `pitest-junit5-plugin`) selectively to pure domain packages (pricing, eligibility
  rules, parsers, state machines, security validators) where high line coverage can still
  hide weak assertions.
- Exclude generated Kotlin synthetic helpers, DTOs, DI wiring, and integration tests
  (`targetClasses`, `targetTests`, `avoidCallsTo` for Kotlin intrinsics/logging) so
  mutation runs stay fast and free of equivalent-mutant noise.
- Run PITest on PRs touching critical domain modules or on nightly CI rather than
  blocking every trivial config edit.

## Microbenchmarking With JMH / `kotlinx-benchmark`

- **Never benchmark JVM/Kotlin code with naive `measureTimeMillis` or `System.nanoTime()`
  loops:** JIT warmup, dead-code elimination, loop hoisting, and constant folding render
  ad-hoc timing loops meaningless.
- Use **`org.jetbrains.kotlinx.benchmark`** (wrapping JMH on JVM) or standalone JMH in a
  dedicated benchmark source set/module:
  - Always consume computed results via JMH `Blackhole` (or return them from `@Benchmark`
    methods) so the JIT cannot eliminate the computation.
  - Keep benchmarks deterministic and in-memory — never run Testcontainers, WireMock, or
    real network I/O inside a JMH microbenchmark.
  - Run benchmarks on isolated, quiescent hardware and compare before/after distributions
    rather than single runs.
