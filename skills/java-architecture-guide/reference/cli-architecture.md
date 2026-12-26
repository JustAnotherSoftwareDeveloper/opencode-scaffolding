# CLI Architecture

Build enterprise Java CLIs aligned with `clig.dev` using **Picocli** as the default
command adapter, keeping business logic pure and CLI-free, and optionally compiling to
instant-startup **GraalVM Native Images** or `jlink` runtimes.

## Separation Of Concerns (Thin Picocli Adapter)

- Keep domain logic, file processing, and API clients inside CLI-free capability packages.
  Domain code must never import Picocli, read `System.in`/`System.console()`, or call
  `System.exit()`.
- Implement Picocli commands as thin `Callable<Integer>` adapters delegating to injected
  services:
  ```java
  @Command(name = "reconcile", mixinStandardHelpOptions = true, description = "Reconcile ledger entries.")
  public final class ReconcileCommand implements Callable<Integer> {
      @Option(names = "--output", defaultValue = "text")
      OutputFormat outputFormat;

      @Option(names = "--dry-run")
      boolean dryRun;

      private final ReconcileService service;

      public ReconcileCommand(ReconcileService service) {
          this.service = service;
      }

      @Override
      public Integer call() { ... return CommandLine.ExitCode.OK; }
  }
  ```
- Confine `System.exit(exitCode)` strictly to `public static void main(String[] args)`:
  ```java
  public static void main(String[] args) {
      int exitCode = createCommandLine().execute(args);
      System.exit(exitCode);
  }
  ```
  Keeping `createCommandLine()` separate makes the entire CLI unit-testable in-process
  without terminating the JUnit JVM.

## Streams, Exit Codes, And Ergonomics (`clig.dev`)

- **Stdout vs. stderr purity:** Write primary machine-readable output (such as `--output json`
  serialized via Jackson) strictly to `CommandLine.getOut()` (`stdout`); route progress
  bars, warnings, SLF4J diagnostics, and errors to `CommandLine.getErr()` (`stderr`).
- **Centralized exception mapping:** Register a custom `IExecutionExceptionHandler` on
  `CommandLine` to translate domain exceptions into concise user-facing error messages on
  `stderr` and deterministic exit codes (`0` success, `1` runtime failure, `2` usage/CLI
  parse error) — never dump raw stack traces unless `--verbose` / `--debug` is set.
- **TTY, `NO_COLOR`, and non-interactive safety:** Respect `NO_COLOR` and `TERM=dumb`,
  disable ANSI styling when `System.console() == null`, and provide `--yes` / `--non-interactive`
  flags for CI automation.
- **4-tier config precedence:** CLI flags → environment variables → project/user config
  file → built-in defaults.

## GraalVM Native Image Best Practices

When instant startup (<50 ms) or single-binary distribution matters:

- **Compile-time metadata via `picocli-codegen`:** Add `info.picocli:picocli-codegen` to
  `maven-compiler-plugin` `<annotationProcessorPaths>` so Picocli generates GraalVM
  reflection/resource metadata at compile time rather than relying on fragile manual JSON.
- **Third-party reflection metadata:** Run integration tests under the GraalVM tracing
  agent (`-agentlib:native-image-agent=config-output-dir=src/main/resources/META-INF/native-image/<group>/<artifact>/`)
  for Jackson/HTTP/SSL metadata, then audit and commit the generated files.
- **Fail closed with `--no-fallback`:** Pass `--no-fallback` to `native-maven-plugin`
  (`mvn -Pnative package`) so GraalVM fails the build instead of silently producing a
  JVM-dependent fallback wrapper.
- **Native-image trade-offs:** Prefer standard JVM + `jlink` or Leyden AOT Cache for
  long-running services where peak C2 JIT throughput matters; reserve GraalVM Native Image
  for CLIs and short-lived serverless/scale-to-zero processes.

## Distribution (`jlink` And JReleaser)

- For multi-platform native binaries or `jlink` custom runtime archives, automate GitHub
  Releases, Homebrew taps, SDKMAN!, Scoop, and checksums/signatures via **JReleaser** on a
  CI OS/arch matrix (Linux x86_64/arm64, macOS arm64, Windows x86_64).
