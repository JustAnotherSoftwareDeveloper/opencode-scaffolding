# Coroutines And JVM Runtime

Choose between Kotlin Coroutines and JVM Virtual Threads intentionally, size dispatchers
around real downstream pools, and configure the JVM for containerized execution.

## Coroutines vs. Java 21/25 Virtual Threads

Both concurrency models solve high-concurrency I/O cleanly — avoid mixing them blindly:

- **Kotlin Coroutines (Ktor 3 default, async pipelines, fan-out/cancellation):** Ideal
  when you need structured cancellation, cooperative timeouts (`withTimeout`), `Flow`
  backpressure, non-blocking Ktor/R2DBC drivers, or shared concurrency idioms with
  Android teams.
- **Java 21/25 Virtual Threads (Spring MVC + blocking JDBC/Hibernate):** Ideal when a
  Spring Boot 4 service uses standard blocking JDBC (`HikariCP`, Hibernate 7, Exposed
  JDBC, `RestClient`) and gains high throughput without converting every layer to
  `suspend`.
- **Bridging blocking JDBC inside Coroutines:** When calling `exposed-jdbc` or blocking
  SDKs from Ktor `suspend` handlers, offload onto a bounded dispatcher
  (`Dispatchers.IO.limitedParallelism(poolSize)` or a virtual-thread-backed
  `Executors.newVirtualThreadPerTaskExecutor().asCoroutineDispatcher()` on JDK 21/25,
  still gated by HikariCP's connection pool) so blocking calls never starve event loops.
- **Virtual thread pinning on JDK 21 vs. JDK 24/25:** Java 24/25 (`JEP 491`) eliminates
  `synchronized` carrier-thread pinning; on Java 21, replace long blocking I/O inside
  `synchronized` blocks with `ReentrantLock` and monitor JFR `jdk.VirtualThreadPinned`.

## `CoroutineContext` And Thread-Local Hazards

- **Never rely on bare `ThreadLocal` across `suspend` points:** A coroutine can resume
  on a different worker thread after any suspension, silently leaking or losing
  `ThreadLocal` state (such as SLF4J MDC, security principals, or tracing spans).
- Pass explicit `CoroutineContext.Element` adapters (`MDCContext()`, OpenTelemetry
  `Context.asContextElement()`) or explicit function parameters / Kotlin 2.4+ context
  parameters across suspension boundaries.

## Container Memory, GC, And Runtime Tuning

- **Container-aware heap sizing:** Never hardcode `-Xmx` without considering off-heap
  Metaspace, thread stacks, Netty direct buffers, and code cache. Prefer
  `-XX:MaxRAMPercentage=70.0` (tuned to container memory limit) and observe real RSS
  under load.
- **GC selection:** Default to G1GC for general services; evaluate Generational ZGC
  (`-XX:+UseZGC`) when p99 pause budgets are sub-millisecond and memory headroom exists.
- **Java 25 Compact Object Headers:** Consider `-XX:+UseCompactObjectHeaders` on Java 25
  services to reduce object header footprint and improve cache density after load-testing.
- **Production diagnostics:** Keep `jcmd` and low-overhead Java Flight Recorder (JFR)
  available in diagnostic tooling to capture CPU, allocation, lock, and coroutine/thread
  profiles without restarts.
