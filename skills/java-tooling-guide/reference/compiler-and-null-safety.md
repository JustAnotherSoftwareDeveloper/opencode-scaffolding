# Compiler And Null Safety

Turn `javac` into a strict static verification gate using `--release`, `-Xlint:all
-Werror`, and **JSpecify 1.0 + Error Prone + NullAway** (`JSpecifyMode=true`).

## Strict `javac` Configuration

- **Always use `<release>` (`--release 25`), never `<source>`/`<target>`:** `--release`
  compiles against the target JDK's exact standard-library API symbols, preventing code
  compiled on a newer JDK from accidentally calling newer stdlib methods that crash with
  `NoSuchMethodError` on the declared target runtime.
- **Pass `-parameters`:** Preserves method/constructor parameter names in bytecode,
  required by Spring MVC/Data parameter binding and Jackson record/creator resolution.
- **Enable `-Xlint:all,-processing,-serial` and `-Werror`:** Turns unchecked casts, raw
  types, deprecated API usage, and fall-through switch cases into hard build failures
  (suppress `-processing` only when annotation processors do not claim every annotation,
  and `-serial` when non-`Serializable` classes inherit `Serializable` framework types).

## JSpecify 1.0 + Error Prone + NullAway + Picnic Support (Maven Blueprint)

NullAway and **Picnic `error-prone-support`** run inside `javac` as Error Prone plugins
with low compile-time overhead, giving Java its closest equivalent to a compile-time
`ruff check --fix` loop. `JSpecifyMode=true` and Error Prone 2.36+ require a modern JDK
toolchain (**JDK 21+ / Java 25 LTS** recommended for full generic type-use nullness).

1. Add `org.jspecify:jspecify` (`compile` scope) in `<dependencies>`.
2. Add JDK compiler module exports to **`.mvn/jvm.config`** (required on JDK 17+ so Error
   Prone can access internal `jdk.compiler` APIs cleanly without per-POM `-J` duplication):
   ```text
   --add-exports=jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.file=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.main=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.model=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.parser=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.processing=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.tree=ALL-UNNAMED
   --add-exports=jdk.compiler/com.sun.tools.javac.util=ALL-UNNAMED
   --add-opens=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED
   --add-opens=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED
   ```
3. Wire `maven-compiler-plugin` with `error_prone_core`, `nullaway`, and (recommended for
   broad idiomatic coverage) Picnic `error-prone-contrib` + `refaster-runner` in
   `<annotationProcessorPaths>`:
   ```xml
   <plugin>
     <groupId>org.apache.maven.plugins</groupId>
     <artifactId>maven-compiler-plugin</artifactId>
     <configuration>
       <release>${maven.compiler.release}</release>
       <parameters>true</parameters>
       <compilerArgs>
         <arg>-Xlint:all,-processing,-serial</arg>
         <arg>-Werror</arg>
         <arg>-XDcompilePolicy=simple</arg>
         <arg>--should-stop=ifError=FLOW</arg>
         <arg>-XDaddTypeAnnotationsToSymbol=true</arg>
         <arg>-Xplugin:ErrorProne -Xep:NullAway:ERROR -XepOpt:NullAway:AnnotatedPackages=com.acme -XepOpt:NullAway:OnlyNullMarked=true -XepOpt:NullAway:JSpecifyMode=true -XepOpt:NullAway:AcknowledgeRestrictiveAnnotations=true</arg>
       </compilerArgs>
       <annotationProcessorPaths>
         <path><groupId>com.google.errorprone</groupId><artifactId>error_prone_core</artifactId><version>${error-prone.version}</version></path>
         <path><groupId>com.uber.nullaway</groupId><artifactId>nullaway</artifactId><version>${nullaway.version}</version></path>
         <path><groupId>tech.picnic.error-prone-support</groupId><artifactId>error-prone-contrib</artifactId><version>${error-prone-support.version}</version></path>
         <path><groupId>tech.picnic.error-prone-support</groupId><artifactId>refaster-runner</artifactId><version>${error-prone-support.version}</version></path>
       </annotationProcessorPaths>
     </configuration>
   </plugin>
   ```

- **Important Maven quirk:** Declaring `<annotationProcessorPaths>` overrides automatic
  classpath annotation-processor discovery; if the project also uses MapStruct,
  `picocli-codegen`, or JPA metamodel generation, list those processors in
  `<annotationProcessorPaths>` too.
- **In-place Refaster auto-patching:** Picnic's `refaster-runner` ships hundreds of
  idiomatic Java rewrite templates (Streams, `Optional`, `java.time`, SLF4J, AssertJ,
  JUnit, collections). Apply safe mechanical rewrites in place via Error Prone's patcher
  flags (`-XepPatchChecks:Refaster -XepPatchLocation:IN_PLACE`) in a dedicated profile,
  then inspect the diff and run `./mvnw spotless:apply verify`.
- **Gradle 9 parity:** Apply `net.ltgt.errorprone` (or Palantir's `gradle-baseline`
  `com.palantir.baseline-error-prone` in organizations already standardized on it), add
  `errorprone(...)` dependencies for `error_prone_core`, `nullaway`, and Picnic
  `error-prone-support`, and configure `options.errorprone.option(...)` inside
  `tasks.withType<JavaCompile>().configureEach`.

## Incremental Brownfield Rollout (`OnlyNullMarked=true`)

Keep `NullAway:OnlyNullMarked=true` enabled on existing repositories. NullAway checks only
packages whose `package-info.java` carries `@NullMarked`, allowing teams to adopt strict
compile-time null safety one package at a time without breaking untouched legacy modules.
For Spring/Hibernate entity fields initialized by reflection, configure
`NullAway:ExcludedFieldAnnotations` (e.g., `jakarta.persistence.Id`, `org.springframework.beans.factory.annotation.Autowired` in legacy tests).
