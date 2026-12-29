# Data Modeling And Boundaries

Validate untrusted inputs at package edges, preserve invariants with immutable or
defensively copied values, and match serialization behavior to your Go version floor.

## Zero-Value Usability

- Design structs so the zero value (`var b bytes.Buffer`, `var cfg RetryConfig`) is
  valid and safe to use whenever possible, interpreting zero fields as sensible defaults.
- When a type cannot have a useful zero value (for example, a client holding an open
  connection pool or required credentials), enforce construction via `New*`, validate
  required arguments eagerly, and document the requirement in GoDoc.

## JSON Boundaries (`encoding/json/v2` And `jsontext`)

- **Greenfield Go 1.27+:** Prefer `encoding/json/v2` and `encoding/json/jsontext` for
  new services and libraries. Compared to v1, v2 enforces stricter, safer defaults:
  - Rejects invalid UTF-8 sequences and duplicate JSON object member names by default.
  - Matches struct fields case-sensitively unless explicitly opted into case-insensitive
    matching.
  - Supports `omitzero` for clean zero-value omission and zero-overhead streaming via
    `jsontext.Decoder` / `jsontext.Encoder` for large payloads.
  - Still ignores unknown JSON object members by default—pass
    `json.RejectUnknownMembers(true)` on untrusted ingress DTOs when strict schema
    rejection is required.
- **Brownfield Go 1.24–1.26:** Keep `encoding/json` v1 when constrained by `go.mod` or
  existing wire compatibility. On Go 1.24+, prefer the `omitzero` tag over `omitempty`
  for struct fields like `time.Time` that `omitempty` does not treat as empty. On
  untrusted HTTP/RPC inputs in v1, decode with `dec.DisallowUnknownFields()` and verify
  no trailing garbage follows the first JSON value.
- **Separate wire DTOs from domain structs:** Keep `json:"..."` tags on dedicated
  request/response DTO structs at transport boundaries so internal domain types remain
  free to evolve without accidentally breaking wire contracts.

```go
// Go 1.27+: streaming JSON boundary rejecting unknown members on untrusted ingress.
func decodeEvent(r io.Reader) (EventDTO, error) {
	var dto EventDTO
	if err := json.UnmarshalRead(r, &dto, json.RejectUnknownMembers(true)); err != nil {
		return EventDTO{}, fmt.Errorf("decode event: %w", err)
	}
	return dto, nil
}
```

## Optional Pointers With Go 1.26+ `new(expr)`

In Go 1.26+, construct pointer-typed optional configuration or PATCH fields directly
with `new(expr)` instead of declaring temporary variables or generic `ptr` helper
functions:

```go
// Go 1.26+: concise optional pointer literals.
patch := UpdateUserRequest{
	DisplayName: new("Ada Lovelace"),
	MaxRetries:  new(3),
	Enabled:     new(true),
}
```

For Go 1.24–1.25 repositories, keep a single unexported helper or explicit local
variable. At JSON PATCH boundaries where absent, explicit `null`, and zero value carry
distinct meanings, model the tri-state explicitly (for example, a small `Optional`
wrapper tracking `Set` and `Valid`) instead of overloading `*T`.

## Defensive Copies At Boundaries

Slices and maps are reference headers over shared backing storage. Copy them at API
boundaries so external callers cannot mutate internal state after construction or
through a getter:

```go
func NewAllowlist(hosts []string) *Allowlist {
	return &Allowlist{hosts: slices.Clone(hosts)}
}

func (a *Allowlist) Hosts() []string {
	return slices.Clone(a.hosts)
}
```

Apply `maps.Clone` identically for maps passed into or returned from long-lived types.

## `time` Discipline And Exact Numerics

- Represent instants with `time.Time` (normalized to `.UTC()` at storage and wire
  boundaries) and intervals with `time.Duration`. Avoid bare `int` or `int64` duration
  parameters unless a wire schema mandates them, in which case suffix the field name
  with the unit (`TimeoutMillis`, `TTLSeconds`).
- Compare instants with `t1.Equal(t2)`, `t1.Before(t2)`, or `t1.After(t2)` — never
  `t1 == t2`, which compares location pointers and monotonic clock readings and produces
  false negatives across parsed vs. live timestamps.
- Reject `float64` for money, billing rates, or exact financial balances; represent
  currency amounts in integer minor units (`int64` cents plus currency code) or a
  dedicated decimal type.
