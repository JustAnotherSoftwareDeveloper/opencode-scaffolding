# Javadoc And Comments

Javadoc and inline comments serve distinct audiences: **Javadoc** documents public API
contracts for callers and `javadoc` tooling; **comments** explain non-obvious *why*
rationale to maintainers reading the implementation.

## Markdown Javadoc (`///`, Java 23/25+ `JEP 467`) vs. Classic `/** ... */`

- **Greenfield Java 23/25+ default — Markdown Documentation Comments (`///`):** Prefer
  contiguous `///` lines using CommonMark instead of HTML (`<p>`, `<code>`, `{@code}`)
  and verbose `{@link ...}` tags. Keep every line in the block prefixed with `///` (a
  blank line without `///` terminates the Javadoc), use `[Class#member]` reference links,
  backticks for inline code, fenced blocks or `@snippet` for examples, and place standard
  block tags (`@param`, `@return`, `@throws`) at the end:
  ```java
  /// Computes bounded exponential backoff with full jitter.
  ///
  /// Safe to invoke concurrently; uses the injected [RandomGenerator].
  ///
  /// @param attempt zero-based retry index, must be `>= 0`
  /// @param baseDelay initial delay floor, must be positive
  /// @return randomized delay in `[0, min(baseDelay * 2^attempt, maxDelay)]`
  /// @throws IllegalArgumentException if `attempt < 0` or `baseDelay` is non-positive
  public Duration computeDelay(int attempt, Duration baseDelay) { ... }
  ```
- **Brownfield Java 17/21 or existing `/** ... */` repos:** Match the repository's
  existing Javadoc style. Never mix `///` and `/** ... */` in the same comment block, and
  confirm your Spotless/formatter version supports `///` before adopting it.
- **DocLint clean:** Ensure every `[Symbol]`/`{@link}` resolves and every `@param`,
  `@return`, and `@throws` matches the signature so `javac -Xdoclint` and `mvn javadoc:jar`
  pass cleanly without warnings.

## What To Document In Javadoc (And What To Skip)

Document every `public` (and published `protected`) class, interface, record, enum, and
non-trivial method with what the type system cannot express:

- **Include:** Invariants, units (`milliseconds`, `UTC`, `minor units`), nullability
  semantics (under `@NullMarked`, explain what `null` or `Optional.empty()` means when
  returned), thread-safety guarantees (immutable, thread-safe, or caller-synchronized),
  side effects, and domain `@throws` contracts callers might catch.
- **Skip:** Trivial record accessors, standard `@Override` methods that do not refine the
  supertype contract, obvious getters/setters, `@author` tags (git history owns authorship),
  and signature restatements (`@param id the id`).
- **Package contracts:** Put a concise 1–2 sentence Javadoc on `package-info.java` above
  `@NullMarked` describing the capability's responsibility.

## When To Write Inline Comments

Comments answer **why**, never **what**. Every comment must justify its maintenance cost.

Write a comment for:

- **Non-obvious design choices:** `// Use SEQUENCE over IDENTITY so Hibernate keeps JDBC insert batching enabled.`
- **External bug workarounds with tracking refs:** `// Workaround for Jackson 3 issue #123: remove once upgraded past 3.x.`
- **Concurrency, locking, or ordering invariants:** `// Acquire accountLock(minId) before accountLock(maxId) to prevent deadlock.`
- **Protocol, RFC, or security constraints:** `// Constant-time digest comparison required for HMAC verification.`
- **Tracked `TODO`s:** `// TODO(payments-team): PAY-412 — Remove Jackson 2 compatibility bridge after v4 rollout.`

Delete these comments immediately:

- Narrating obvious code (`// Increment counter`), restating signatures, commented-out
  dead code (git history preserves old code), author/date banners, and closing-brace
  annotations (`} // end if`).

## The Refactoring Litmus Test

Before adding an inline comment, ask whether clearer code removes the need: extract a
well-named private method, introduce a named constant (`MAX_POOL_ACQUIRE_TIMEOUT`), or
replace a magic boolean flag with an `enum`. Write the comment only when the code itself
cannot convey the underlying constraint.
