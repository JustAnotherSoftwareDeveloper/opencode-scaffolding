# CLI Architecture

Build Enterprise JVM Kotlin CLIs with **Clikt 5.x** (`com.github.ajalt.clikt:clikt`)
following `clig.dev` usability, stream separation, and exit-code conventions.

## Clikt 5.x API And Command Hierarchy

Clikt 5.x introduced breaking changes from Clikt 4 — use the current 5.x API cleanly:

- **Choose the right base class under `com.github.ajalt.clikt.core`:**
  - `CliktCommand`: standard full-featured command with Mordant terminal integration.
  - `SuspendingCliktCommand`: coroutine-native command (`override suspend fun run()`)
    for CLIs calling Ktor Client, Exposed R2DBC, or async pipelines.
  - `CoreCliktCommand`: lightweight base when you do not want Mordant terminal wiring.
- **Mandatory 5.x extension imports:** `.main(args)` and `.parse(args)` are extension
  functions in `com.github.ajalt.clikt.core` — always import
  `com.github.ajalt.clikt.core.main` (or `com.github.ajalt.clikt.core.parse` in tests).
  `Context.obj` and `Context.terminal` are also extension properties.
- **Overridden members instead of Clikt 4 constructor params:** Override
  `override fun help(context: Context): String` and
  `override val invokeWithoutSubcommand: Boolean = true` instead of passing `help = ...`
  or `invokeWithoutSubcommand = ...` to the superclass constructor.

```kotlin
import com.github.ajalt.clikt.core.CliktCommand
import com.github.ajalt.clikt.core.Context
import com.github.ajalt.clikt.core.main
import com.github.ajalt.clikt.parameters.options.default
import com.github.ajalt.clikt.parameters.options.option

class MigrateCommand(
    private val runner: MigrationRunner,
) : CliktCommand(name = "migrate") {
    private val env by option("--env", help = "Target environment").default("staging")

    override fun help(context: Context): String = "Apply pending database migrations."

    override fun run() {
        val result = runner.apply(env)
        echo(result.toJson())
    }
}

fun main(args: Array<String>) = MigrateCommand(DefaultMigrationRunner()).main(args)
```

## `clig.dev` Ergonomics And Testability

- **Stream discipline:** Write primary machine-readable output (`--json`, tables,
  command results) to `stdout` via `echo(...)`; write progress, diagnostics, and errors
  to `stderr` via `echo(..., err = true)`. Honor `NO_COLOR` and non-TTY detection.
- **Explicit exit codes:** Use `throw ProgramResult(statusCode)` or `PrintMessage(...,
  statusCode = 2, printError = true)` for controlled failures. Never call `exitProcess`
  deep inside domain or service helpers — let Clikt translate `ProgramResult` cleanly so
  unit tests can call `command.test(...)` in-process.
- **Inject dependencies via constructor:** Pass HTTP clients, file systems, clocks, and
  repositories into command constructors so `command.test("--env prod")` runs fast with
  fakes and zero network or disk coupling.
- **Packaging:** Distribute via Gradle `installDist` (tar/zip + shell launcher), Shadow
  JAR, or GraalVM Native Image when sub-100ms cold startup is required (see
  `kotlin-tooling-guide -> reference/enterprise-packaging-and-maven-central.md`).
