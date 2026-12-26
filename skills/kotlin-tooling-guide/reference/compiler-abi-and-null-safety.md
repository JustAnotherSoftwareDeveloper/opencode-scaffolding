# Compiler, ABI, And Null Safety

Modern Kotlin builds run on the **K2 compiler** (standard since Kotlin 2.0, with Kotlin
2.5+ as the current Enterprise JVM baseline and Kotlin 2.2+ as the AGP 9.0+ Android floor).

## K2 `compilerOptions` Configuration

Configure compiler flags through the typed `compilerOptions` DSL (never the deprecated
`kotlinOptions` block removed in modern KGP):

```kotlin
kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_21)
        allWarningsAsErrors.set(true)
        freeCompilerArgs.addAll(
            "-Xjsr305=strict",
            "-Xjspecify-annotations=strict",
            "-Xconsistent-data-class-copy-visibility",
        )
    }
}
```

- **Toolchain vs. `jvmTarget` alignment:** On JVM modules, `kotlin { jvmToolchain(21) }`
  already aligns the compiler JDK and default bytecode target; set `jvmTarget` explicitly
  only when targeting an older bytecode release than the toolchain JDK (or in Android
  modules where `android.compileOptions.sourceCompatibility` / `targetCompatibility` must
  match `kotlin.compilerOptions.jvmTarget`).
- **Strict Java nullability flags:** Kotlin 2.x natively honors JSpecify `@NullMarked`
  and `@Nullable` annotations (critical for Spring Framework 7 / Spring Boot 4 and modern
  Java libraries). Keep `-Xjsr305=strict` and `-Xjspecify-annotations=strict` enabled so
  annotated Java APIs never leak silent platform types (`T!`) into Kotlin call sites.
- **Consistent `data class` copy visibility:** Enable `-Xconsistent-data-class-copy-visibility`
  so private primary constructors cannot be bypassed via generated public `copy(...)`
  methods.
- **Brownfield warning posture:** Enable `allWarningsAsErrors.set(true)` in greenfield
  projects and CI; in noisy brownfield repos, suppress only narrow targeted warnings or
  ratchet module-by-module rather than globally disabling compiler diagnostics.
- **Progressive mode & opt-ins:** Declare module-wide experimental opt-ins sparingly via
  `optIn.add(...)` only for intentionally adopted stable-track APIs; keep narrowly scoped
  `@OptIn(...)` at the call site for genuinely experimental APIs.
- **Language feature floors:** Confirm the module's `languageVersion` before introducing
  newer syntax — `kotlin.time.Instant`/`Clock` stabilized in Kotlin 2.3+, and context
  parameters stabilized in Kotlin 2.4+ (still opt-in on Kotlin 2.2 Android floors).

## Explicit API Mode For Libraries

Enable Explicit API mode in every published JVM or Android library module (and optional
public API modules inside multi-module repos):

```kotlin
kotlin {
    explicitApi()
}
```

Explicit API requires explicit visibility modifiers (`public`, `internal`, `private`) and
explicit return types on public declarations, preventing accidental API leakage from
inferred types or default `public` visibility.

## Binary Compatibility Validation (`abiValidation`)

Since Kotlin 2.2+, the Kotlin Gradle Plugin includes built-in `abiValidation` (superseding
the standalone `kotlinx-binary-compatibility-validator` plugin for new modules):

```kotlin
kotlin {
    @OptIn(org.jetbrains.kotlin.gradle.dsl.abi.ExperimentalAbiValidation::class)
    abiValidation {
        enabled.set(true)
        filters {
            excluded {
                byNames.add("com.example.internal.**")
            }
        }
    }
}
```

- Generate or intentionally update committed `.api` dumps with `./gradlew updateKotlinAbi`.
- Enforce binary compatibility in CI with `./gradlew checkKotlinAbi` (wired into
  `./gradlew check`).
- Preserve existing `kotlinx-binary-compatibility-validator` (`apiDump` / `apiCheck`) in
  brownfield repos unless migration to KGP `abiValidation` is requested.
- Treat any unintentional binary ABI break on a published library as a hard stop until
  explicitly approved as a breaking release.
