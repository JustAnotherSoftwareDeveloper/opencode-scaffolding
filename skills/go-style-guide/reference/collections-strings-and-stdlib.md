# Collections, Strings, And Stdlib

Use Go 1.24–1.27 standard library helpers to write shorter, faster, allocation-aware
code without reinventing common algorithms.

## `slices`, `maps`, And `iter`

- Reach for `slices` and `maps` before writing manual loops: `slices.Contains`,
  `slices.SortFunc`, `slices.Compact`, `slices.Clone`, `slices.Clip`, `slices.DeleteFunc`,
  `maps.Clone`, `maps.Equal`, `maps.Keys`, `maps.Values`, and `maps.Collect`.
- Use `iter.Seq` and `iter.Seq2` when exposing lazy traversal over streams, trees, or
  paginated pages without materializing an entire intermediate slice. Always stop
  immediately when `yield` returns `false`:

```go
func Lines(r io.Reader) iter.Seq2[string, error] {
	return func(yield func(string, error) bool) {
		sc := bufio.NewScanner(r)
		for sc.Scan() {
			if !yield(sc.Text(), nil) {
				return
			}
		}
		if err := sc.Err(); err != nil {
			yield("", err)
		}
	}
}
```

## Slice Allocation And Aliasing Hygiene

- Prefer a nil slice declaration (`var out []Item`) over an empty literal
  (`out := []Item{}`) when starting an empty slice — it allocates nothing and behaves
  identically for `len`, `range`, and `append`. Allocate a non-nil empty slice only
  when a JSON v1 contract explicitly requires `[]` instead of `null`.
- Preallocate when length is known or bounded:
  - `out := make([]Item, 0, len(in))` for append loops (avoid `make([]Item, len(in))`
    followed by `append`, which prepends zero elements).
  - `index := make(map[string]Item, len(in))` for maps built from known inputs.
- Detach small sub-slices taken from large buffers using `slices.Clone(buf[:n])` so the
  large backing array can be garbage-collected.
- Protect callers from `append` overwriting sibling elements by clipping capacity with
  `slices.Clip(base)` (or full slice expression `base[:len(base):len(base)]`) before
  returning a shared prefix.

## Map Determinism And Safety

- Never depend on map iteration order for output, hashing, or test assertions. Sort
  keys explicitly with `slices.Sorted(maps.Keys(m))` when deterministic ordering
  matters.
- Reading from a `nil` map safely returns the zero value; writing panics. Initialize
  maps lazily or in constructors before the first write.

## Strings, Bytes, And Formatting

- Prefer `strings.Cut`, `strings.CutPrefix`, and `strings.CutSuffix` over
  `strings.Index` + manual slicing or `strings.SplitN` when splitting around a
  delimiter.
- Use Go 1.24+ `strings.SplitSeq`, `strings.FieldsSeq`, and `bytes.SplitSeq` when
  iterating tokens without allocating a slice of substrings:

```go
for part := range strings.SplitSeq(header, ",") {
	token := strings.TrimSpace(part)
	if token != "" {
		process(token)
	}
}
```

- Build strings across loops with `strings.Builder` (calling `b.Grow(n)` when final
  size is estimable) instead of repeated `+=` concatenation.
- Prefer `strconv` (`strconv.Itoa`, `strconv.FormatInt`, `strconv.AppendInt`,
  `strconv.ParseInt`) over `fmt.Sprintf` on hot paths to avoid reflection and extra
  allocations.

## High-Value Stdlib Idioms

- Use built-ins `min`, `max`, `clear`, `for i := range n`, and `cmp.Or(a, b, fallback)`
  for clean default chains.
- Construct host-port pairs exclusively with `net.JoinHostPort(host, port)` — never
  `fmt.Sprintf("%s:%d", host, port)`, which produces invalid bracketless IPv6 literals.
- Compile constant regular expressions once at package initialization
  (`var idRE = regexp.MustCompile(...)`) rather than calling `regexp.Compile` inside
  request paths; prefer `strings` helpers whenever regex power is unnecessary.
