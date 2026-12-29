# Logging And GoDoc

Write structured, low-allocation logs with `log/slog` and concise, runnable GoDoc
comments that document contracts rather than restating code.

## Structured Logging With `log/slog`

- **Inject `*slog.Logger` explicitly:** Accept `*slog.Logger` in constructors or
  options instead of calling the package-level `slog.Info` default everywhere. In
  reusable libraries, default a `nil` logger to `slog.New(slog.DiscardHandler)`
  (Go 1.24+) so library calls stay silent unless the caller opts into logging.
- **Static messages, structured attributes:** Keep the log message a fixed,
  low-cardinality string (`"order dispatch failed"`) and pass dynamic values as
  structured attributes. Never build log messages with `fmt.Sprintf`.
- **Use `LogAttrs` and typed `slog.Attr` on hot paths:** Calling `slog.Info(msg,
  "key", val)` allocates interface boxes for alternating key-value arguments. Prefer
  `logger.LogAttrs` with typed constructors (`slog.String`, `slog.Int`, `slog.Duration`,
  `slog.Bool`) in high-throughput paths:

```go
logger.LogAttrs(ctx, slog.LevelInfo, "request completed",
	slog.String("method", r.Method),
	slog.String("path", r.URL.Path),
	slog.Int("status", status),
	slog.Duration("duration", elapsed),
)
```

- **Redact secrets with `slog.LogValuer`:** Implement `LogValue() slog.Value` on
  sensitive domain types (tokens, API keys, credentials, PII) so logging the struct can
  never accidentally emit raw secrets:

```go
type SecretToken string

func (SecretToken) LogValue() slog.Value {
	return slog.StringValue("[REDACTED]")
}
```

- **Log at boundaries:** Emit error logs once at top-level boundaries (HTTP/RPC
  middleware, worker loops, `main`) rather than logging and returning the same error in
  lower-level helpers.

## GoDoc Conventions

- **Document every exported identifier:** Start every exported package, type, function,
  method, constant, and variable comment with its exact name (`// NewClient returns...`).
- **State contracts, not mechanics:** Document concurrency safety, nil or zero-value
  behavior, ownership of mutated slices or buffers, cancellation semantics, and
  sentinel errors callers are expected to inspect.
- **Use Go doc links and clean structure:** Reference sibling symbols with `[Client]`
  or `[net/http.Handler]` so `pkgsite` renders clickable links. Keep comments in plain
  GoDoc syntax (blank-line paragraphs, indented code blocks, bulleted lists) without
  Markdown wrappers.
- **Prefer runnable `Example*` tests:** Put `Example*` functions with `// Output:`
  comments in `example_test.go` (external `_test` package) so `go test` verifies that
  usage examples compile and produce the documented output.

## Inline Comment Discipline

- Explain *why* a choice exists — lock ordering, protocol quirks, subtle invariants, or
  non-obvious edge cases — rather than narrating what the next line already says.
- Write actionable `TODO(owner-or-issue): <specific follow-up>` comments; delete dead
  commented-out code instead of committing it.
