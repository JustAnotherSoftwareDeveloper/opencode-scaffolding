# Package Structure And Visibility

Design packages as encapsulation boundaries, not horizontal buckets (`controllers/`,
`services/`, `models/`). Keep every class, constructor, and member as narrow in
visibility as possible so internal refactoring stays free of downstream breakage.

## Package-By-Feature Encapsulation

Group cohesive domain types, repositories, and services inside one capability package
(e.g., `com.acme.orders.billing`) rather than splitting them across layer packages that
force every internal collaborator to be `public`:

- Expose only the capability's stable public API (service facade, public domain records,
  sealed results, domain exceptions) as `public`.
- Keep implementation helpers, Hibernate repositories, mappers, and internal collaborators
  **package-private** (no modifier) so sibling capabilities cannot reach past the facade.
- When a capability grows into sub-packages (`billing.internal`), enforce boundary rules
  with ArchUnit or Spring Modulith (see
  `java-architecture-guide -> reference/project-layout-and-composition.md`).

## Minimize Accessibility And Inheritance Surface

Follow *Effective Java* accessibility and mutability discipline:

- **Package-private by default:** Reach for `public` only for types and members that form
  an intentional cross-package or external API contract.
- **`final` by default for non-entity classes:** Mark utility classes (`final` with a
  private constructor), value classes, and service implementations `final` unless
  explicitly designed for inheritance or required to be non-final by a framework proxy
  (such as Hibernate `@Entity` classes or Spring CGLIB-proxied `@Configuration` beans).
- **Never expose mutable arrays or collections:** A `public static final` array is mutable
  even when `final`; expose `List.of(...)` instead.

## Package-Level Nullability (`package-info.java`)

Every non-test package in a greenfield project (and every modernized brownfield package)
carries a `package-info.java` annotated with JSpecify's `@NullMarked`:

```java
/// Billing domain models, invoice workflows, and persistence contracts.
@NullMarked
package com.acme.orders.billing;

import org.jspecify.annotations.NullMarked;
```

This flips every unannotated type use in the package to strictly non-null under NullAway
and modern IDEs, leaving `@Nullable` for genuine optionality.

## Small-Class Cohesion And File Hygiene

- Target **~50–250 lines** per source file; treat ~300 lines as a split trigger before a
  class turns into a god service or utility dumping ground.
- Keep one top-level public type per `.java` file matching the filename. Nested `record`s
  inside a `sealed interface` are idiomatic and keep related ADTs cohesive.
- Organize class members consistently: static constants → fields → constructors/factories →
  public methods → package-private/private helpers → nested types.

## Import Hygiene And JPMS Surface

- **No wildcard imports (`import java.util.*;` or `import static ...*;`):** Wildcard
  imports cause silent name collisions when JDK or dependency upgrades add new types (such
  as `java.util.List` vs. `java.awt.List`). Let Spotless remove unused imports and enforce
  explicit imports.
- **Avoid `import module` (`JEP 511`, Java 25) in enterprise library and service code:**
  Reserve module imports for small scripts or compact source files (`JEP 512`) so code
  reviewers can always see exact imported types without an IDE.
- **Avoid split packages:** Never place classes from two JARs/modules in the exact same
  Java package; JPMS rejects split packages at boot and obscures ownership.
