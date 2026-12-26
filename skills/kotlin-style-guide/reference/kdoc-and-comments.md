# KDoc And Comments

Write KDoc for public contracts and comments for non-obvious invariants; cut comments
that merely narrate what the Kotlin code already says.

## Public API KDoc (`/** ... */`)

- Document every `public` class, interface, function, and property in published
  libraries, shared `:core:*` modules, and public domain contracts.
- Lead with a concise single-sentence summary of what the declaration guarantees, not
  how it is implemented internally.
- Use standard KDoc tags selectively:
  - `[SymbolName]` square-bracket references for types, parameters, and related functions
    (Dokka resolves and validates them).
  - `@param` only when a parameter's units, nullability semantics, or constraints are not
    obvious from its name and type.
  - `@return` only when return semantics (empty vs. `null`, ordering, snapshot vs. view)
    need clarification.
  - `@throws` for documented domain or boundary exceptions callers are expected to handle.
- Skip redundant boilerplate KDoc on self-explanatory `data class` properties, `override`
  members that inherit their contract unchanged, and private helpers.

## Inline Comments And Invariants

- **Explain why, not what:** Document non-obvious concurrency assumptions, protocol
  quirks, R8/ProGuard reflection dependencies, Exposed/Hibernate transaction boundaries,
  or Android process-death constraints.
- **Refactor before commenting:** If a block needs a paragraph to explain what it does,
  extract a well-named helper function or sealed type first.
- **Structured `TODO`s:** Include an owner or ticket reference and actionable scope
  (`// TODO(payments-412): remove legacy v0 webhook fallback after Q3 cutover`). Never
  leave undated orphan `// TODO: fix` comments in merged code.
- **No commented-out dead code:** Delete obsolete code and rely on Git history.
