# Errors And Resource Safety

Treat errors as explicit return values with clear ownership, deterministic cleanup, and
hard containment boundaries on untrusted paths.

## Handle Errors Once

Either handle and log an error at the current layer, or wrap and return it to the
caller — never do both. Logging and returning at every stack frame floods logs with
duplicate entries for one failure.

- **Wrap with operation context:** Format errors in lowercase with no trailing
  punctuation (`fmt.Errorf("fetch account %s: %w", accountID, err)`). Omit filler
  prefixes like `"failed to"` when every layer already adds its action verb.
- **Choose `%w` vs. `%v` deliberately:** Use `%w` when callers are allowed to match
  the underlying error via `errors.Is` or `errors.AsType` as part of your API contract.
  Use `%v` at package boundaries when hiding an internal implementation dependency
  (such as a specific SQL driver error).
- **Combine independent failures:** Use `errors.Join(primaryErr, cleanupErr)` when both
  a primary operation and a cleanup step fail and neither should be silently dropped.

## Sentinel Errors And Type-Safe Inspection

- Declare sentinel errors as immutable `Err`-prefixed package variables
  (`var ErrNotFound = errors.New("not found")`). Name custom error types with an
  `Error` suffix (`type QuotaExceededError struct { ... }`).
- Inspect errors through wrapping chains with `errors.Is` and `errors.AsType`
  (Go 1.26+) or `errors.As` (Go 1.24–1.25). Avoid direct `err == ErrNotFound` or bare
  type assertions (`err.(*QuotaExceededError)`), which fail once any caller wraps the
  error.

```go
// Go 1.26+: errors.AsType avoids declaring a separate target variable.
if quotaErr, ok := errors.AsType[*QuotaExceededError](err); ok {
	return retryAfter(quotaErr.ResetAt)
}

if errors.Is(err, ErrNotFound) {
	return http.StatusNotFound
}
```

## `defer` Cleanup And Write-Side Close Errors

- Register `defer` immediately after checking the acquisition error so every exit path
  releases the resource.
- Check `Close()` errors on writable resources (files, `gzip.Writer`, archive writers)
  because buffered writes may flush only during `Close()`. Combine with a named return
  error:

```go
func writeReport(root *os.Root, name string, data []byte) (retErr error) {
	f, err := root.Create(name)
	if err != nil {
		return fmt.Errorf("create report %q: %w", name, err)
	}
	defer func() {
		retErr = errors.Join(retErr, f.Close())
	}()

	if _, err := f.Write(data); err != nil {
		return fmt.Errorf("write report %q: %w", name, err)
	}
	return nil
}
```

- On HTTP clients, always close `resp.Body` after handling any request error, and drain
  any unread bytes (`io.Copy(io.Discard, io.LimitReader(resp.Body, 4096))`) before
  closing when reusing HTTP/1.1 keep-alive connections.
- Never place `defer` inside a loop; extract the loop body into a helper function so
  resources release at the end of each iteration rather than piling up until function
  return.

## Traversal-Safe Filesystem Access (`os.Root`)

Use Go 1.24+ `os.Root` (`os.OpenRoot`) whenever reading, creating, or statting files
under a base directory with user-influenced or untrusted relative paths. `os.Root`
enforces kernel-level path confinement against `..` escapes, symlinks, and TOCTOU races
that `filepath.Clean` + `strings.HasPrefix` checks miss (use `root.ReadFile` on Go
1.25+, or `root.Open` + `io.ReadAll` when supporting Go 1.24):

```go
// Go 1.25+: (*os.Root).ReadFile convenience helper (use root.Open + io.ReadAll on Go 1.24).
func readPluginConfig(pluginDir, relPath string) ([]byte, error) {
	root, err := os.OpenRoot(pluginDir)
	if err != nil {
		return nil, fmt.Errorf("open plugin root: %w", err)
	}
	defer root.Close()

	data, err := root.ReadFile(relPath)
	if err != nil {
		return nil, fmt.Errorf("read %q: %w", relPath, err)
	}
	return data, nil
}
```

## Panic Discipline

- Reserve `panic` for unrecoverable programmer bugs (impossible switch states, invalid
  hardcoded constants in `Must*` helpers). Never use `panic`/`recover` as control flow
  for operational errors such as bad input, network failures, or missing records.
- Do not let panics escape a library's public API boundary. In long-lived workers or
  HTTP middleware that spawn goroutines, recover at the top of each goroutine boundary,
  log the stack trace, and convert to an error or clean shutdown.
