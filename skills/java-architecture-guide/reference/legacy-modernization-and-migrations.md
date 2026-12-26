# Legacy Modernization And Migrations

Enterprise Java estates routinely span Java 8, 11, 17, 21, and 25 alongside Spring Boot
2/3, Jakarta EE, and decade-old transitive dependencies. Sequence upgrades into small,
independently verifiable stages rather than attempting one giant jump.

## Phased Upgrade Roadmap (Java 8 → 11 → 17 → 21 → 25)

Never combine a JDK jump, `javax.*` → `jakarta.*` rename, and Spring Boot major version
upgrade in one unverified commit:

- **Stage 1 — Baseline & dependency inventory:** Run `./mvnw dependency:tree` (or
  `./gradlew dependencies`) to surface abandoned libraries, duplicate classes, zombie
  `javax.*` transitive JARs, and conflicting SLF4J bindings before touching source code.
- **Stage 2 — JDK & build-tool upgrade first:** Upgrade Maven (3.9+) or Gradle (8/9),
  plugins (Compiler, Surefire, Failsafe, JaCoCo, Spotless), and target JDK LTS while
  keeping existing framework versions working. Resolve removed JDK modules (`JEP 320`)
  and strong-encapsulation (`--add-opens`) errors until the full test suite passes.
- **Stage 3 — Automated namespace & framework migration (OpenRewrite):** Run type-aware
  OpenRewrite recipes for `javax` → `jakarta`, JUnit 4 → 5/6, and Spring Boot 2 → 3 → 4.
- **Stage 4 — Runtime & source modernization:** Migrate Jackson 2 → 3 customizers, swap
  `@MockBean` → `@MockitoBean`, enable Java 25 virtual threads (`JEP 491`), and ratchet
  Spotless + `@NullMarked` NullAway package by package.

## Critical Legacy Traps

- **The non-blanket `javax.*` → `jakarta.*` trap:** Never run a global regex replacing
  `javax.` with `jakarta.`. Core JDK packages — **`javax.crypto.*`, `javax.sql.*`,
  `javax.net.*`, `javax.security.auth.*`, `javax.xml.*`, `javax.naming.*`, `javax.management.*`**
  — remain `javax` permanently. Always use OpenRewrite's semantic AST recipes
  (`org.openrewrite.java.migrate.jakarta.JavaxMigrationToJakarta`), and verify with
  `git diff` that no JDK crypto/SQL/SSL imports were touched.
- **JDK 11 removed Java EE modules (`JEP 320`):** Java 8 bundled `javax.xml.bind` (JAXB),
  `javax.xml.ws` (JAX-WS), `javax.activation` (JAF), and `javax.annotation` (JSR-250) in
  the JDK. On Java 11+, declare explicit Jakarta artifacts (`jakarta.xml.bind-api` +
  `jaxb-runtime`, `jakarta.annotation-api`).
- **Strong encapsulation & removed APIs:** JDK 17+ encapsulates `sun.*` and internal
  `java.base` packages; replace reflection hacks against JDK internals with public APIs,
  confining temporary `--add-opens` strictly to `.mvn/jvm.config` or explicit test
  `argLine`s. Note `SecurityManager` is permanently disabled/removed (Java 24 `JEP 486`).
- **Zombie transitive JARs:** One legacy reporting, SOAP, or security dependency pulling
  in `javax.servlet-api` or `javax.persistence-api` breaks Tomcat 10+/11 and Hibernate 6/7
  at runtime. Replace unmaintained artifacts or apply Eclipse Transformer only as an
  explicit, tracked stop-gap.
- **SLF4J bridge infinite loops:** Purge native `commons-logging` and `log4j:log4j`
  transitives before adding `jcl-over-slf4j` / `log4j-over-slf4j`, and never leave
  `slf4j-jcl` or `slf4j-log4j12` on the classpath alongside them.

## Spring Boot 3 → 4 And Jackson 2 → 3 Staged Rollout

- **Jackson 3 (`tools.jackson.*`) audit:** Inventory every custom serializer,
  deserializer, mix-in, and `ObjectMapper` bean before upgrading. Keep wire-format
  snapshot tests green across the jump; use `spring-boot-jackson2` or
  `spring.jackson.use-jackson2-defaults=true` as a temporary bridge only until customizers
  move to `tools.jackson` `JsonMapper`.
- **Servlet container check:** Migrate embedded Undertow apps to Tomcat 11 or Jetty 12.1
  before cutting over to Spring Boot 4 (Undertow is dropped).
- **Testing migrations:** Replace removed `@MockBean`/`@SpyBean` with `@MockitoBean`/
  `@MockitoSpyBean`, add Mockito's static `-javaagent` under `@{argLine}`, and migrate
  legacy JUnit 4 tests off JUnit Vintage via OpenRewrite (`JUnit4to5Migration`).

## Legacy API Replacement Quick Map

- `java.util.Date` / `Calendar` / `SimpleDateFormat` → `java.time` (`Instant`, `LocalDate`, `DateTimeFormatter`)
- `RestTemplate` → Spring `RestClient` / `@HttpExchange` (or JDK `java.net.http.HttpClient`)
- `Vector` / `Hashtable` / `Stack` / `StringBuffer` → `ArrayList` / `ConcurrentHashMap` / `ArrayDeque` / `StringBuilder`
- `File` / `FileInputStream` → `Path.of(...)` / `Files` with explicit `StandardCharsets.UTF_8`
- `javax.annotation.Nullable` (JSR-305) → JSpecify `org.jspecify.annotations.Nullable` + `@NullMarked`
