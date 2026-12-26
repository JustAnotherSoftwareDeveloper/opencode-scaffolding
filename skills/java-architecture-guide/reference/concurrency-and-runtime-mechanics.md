# Concurrency And Runtime Mechanics

Understand how the modern JVM (Java 21–25 LTS) executes virtual threads, manages heap and
native memory inside containers, optimizes startup, and exposes production diagnostics.

## Virtual Threads And The `JEP 491` Threshold

- **Java 24/25 LTS (`JEP 491` — Synchronize Virtual Threads without Pinning):** Object
  monitors (`synchronized`) unmount cleanly from carrier platform threads when blocking.
  Legacy JDBC drivers and HikariCP no longer pin carriers on Java 25 LTS.
- **Java 21 LTS (brownfield):** Blocking inside `synchronized` pins the underlying carrier
  thread; monitor with JFR event `jdk.VirtualThreadPinned` (note `-Djdk.tracePinnedThreads`
  was removed post-Java 24) and replace blocking `synchronized` sections with
  `ReentrantLock` where needed. Rare pinning from native JNI frames or class initializers
  still merits JFR monitoring on Java 25+.
- **Virtual threads are for blocking I/O, never CPU-bound crunching:** Do not pool virtual
  threads (`Executors.newVirtualThreadPerTaskExecutor()` spawns one per task); keep
  CPU-heavy parallelism on bounded platform thread pools sized to available cores.
- **Scoped Values vs. `ThreadLocal`:** Use finalized **`ScopedValue`** (Java 25
  `JEP 506`) for immutable request/tenant context across virtual threads; avoid caching
  large mutable buffers (e.g., byte arrays, `SimpleDateFormat`) in `ThreadLocal`.
- **Preview API discipline:** **`StructuredTaskScope`** (`JEP 505/525/533`) and
  **`LazyConstant`** (renamed from `StableValue` in Java 26, `JEP 526/531`) remain preview
  features through Java 25–27. Do not require `--enable-preview` in production enterprise
  services or published libraries unless explicitly approved.

## Garbage Collection, Memory Layout, And Container Accounting

- **GC selection:**
  - **G1GC (default):** Best general-purpose balance of throughput, latency, and footprint
    for most microservices.
  - **Generational ZGC (`-XX:+UseZGC`):** Sub-millisecond pauses for latency-sensitive,
    large-heap services (note non-generational ZGC was removed in Java 24).
  - **Generational Shenandoah (`JEP 521`, Java 25):** Finalized production low-pause
    generational alternative.
  - **ParallelGC:** Highest raw throughput for offline batch jobs where pause duration
    does not matter.
- **Compact Object Headers (Java 25 `JEP 519`):** Enable `-XX:+CompactObjectHeaders` in
  Java 25 production services to shrink per-object header overhead (from 12–16 bytes to 8
  bytes), lowering heap usage and improving CPU cache locality.
- **Container memory accounting (why pods get OOMKilled at 75% heap):** The JVM's total
  RSS equals **Heap + Metaspace + JIT Code Cache + Direct ByteBuffers (Netty/NIO) +
  Thread Stacks + GC structures + native JNI allocations**. Set `-XX:MaxRAMPercentage=75.0`
  (or `60–70%` for Netty/high-off-heap services) so non-heap regions have headroom below
  the cgroup limit. Always verify `-XX:+UseContainerSupport` (default on) and never rely
  on host RAM detection.

## Startup And Warmup Optimization (Project Leyden AOT Cache)

Before paying the closed-world reflection cost of GraalVM Native Image on a long-running
service, use **Java 25 Project Leyden AOT Cache (`JEP 514` / `JEP 515`)**:

- Run a short training invocation during Docker build (`java -XX:AOTCacheOutput=app.aot
  -Dspring.context.exit=onRefresh -jar ...`) to record loaded/linked classes and method
  profiles.
- Start production containers with `java -XX:AOTCache=app.aot ...` to cut startup and
  warmup time dramatically while retaining full C2 JIT peak throughput and standard
  dynamic classloading.

## Production Diagnostics (`jcmd`, JFR) And Leak Taxonomy

- **JDK Flight Recorder (JFR):** Safe for always-on production profiling (~1% overhead);
  capture CPU, allocations, GC pauses, and `jdk.VirtualThreadPinned` events.
- **`jcmd` live triage:** Use `jcmd <pid> Thread.dump_to_file -format=json threads.json`
  (captures virtual threads, unlike legacy `jstack`!), `jcmd <pid> GC.heap_dump`, and
  `jcmd <pid> VM.native_memory summary` (requires `-XX:NativeMemoryTracking=summary`).
- **Common JVM leak sources:** Unbounded `static` maps/caches, unclosed JDBC/NIO streams,
  unremoved `ThreadLocal` values on pooled threads, listener/callback registrations never
  unsubscribed, and classloader leaks in dynamic plugin/hot-redeploy containers.
- **Classloading & JPMS:** Avoid split packages across JARs; check `mvn dependency:tree`
  when diagnosing `NoSuchMethodError` or `ClassNotFoundException` from version skew.
