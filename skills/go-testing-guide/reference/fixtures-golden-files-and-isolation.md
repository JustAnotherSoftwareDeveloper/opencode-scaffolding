# Fixtures, Golden Files, And Isolation

Keep test data deterministic, self-contained, and immune to execution order, local host
environment variables, wall-clock drift, or leftover temp files.

## `testdata/` Layout And Safe Fixture Loading

The `go` toolchain ignores directories named `testdata` during builds, making
`<pkg>/testdata/` the canonical location for static fixtures, sample payloads, SQL
dumps, and golden snapshots:

- **Working directory guarantee:** `go test` always sets the process working directory
  to the directory of the package under test, so relative paths like
  `filepath.Join("testdata", "valid.json")` work regardless of where `go test` was
  invoked.
- **Confine fixture reads cleanly:** Use `os.ReadFile(filepath.Join("testdata", name))`
  for static inputs, or `os.OpenRoot("testdata")` (Go 1.24+) when testing code that
  resolves user-supplied relative paths against a fixture tree.
- **Keep fixtures minimal and purposeful:** Store small, readable test inputs tailored
  to specific edge cases rather than multi-megabyte production dumps that bloat git
  history and hide what the test actually asserts.

## Golden File Discipline

Use golden files for structured multi-line outputs (rendered CLI help/tables, generated
manifests, serialized JSON/YAML documents, AST/SQL codegen output) where inline Go
string literals obscure diffs:

```go
var update = flag.Bool("update", false, "update golden files")

func assertGolden(t *testing.T, name string, got []byte) {
	t.Helper()
	path := filepath.Join("testdata", name+".golden")
	if *update {
		if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
			t.Fatalf("mkdir golden dir: %v", err)
		}
		if err := os.WriteFile(path, got, 0o644); err != nil {
			t.Fatalf("write golden %s: %v", path, err)
		}
		return
	}

	want, err := os.ReadFile(path)
	if err != nil {
		t.Fatalf("read golden %s (run with -update to create): %v", path, err)
	}
	if diff := cmp.Diff(string(want), string(got)); diff != "" {
		t.Errorf("golden mismatch %s (-want +got):\n%s", path, diff)
	}
}
```

- **Normalize unstable output before diffing:** Scrub or inject deterministic timestamps,
  random UUIDs, ephemeral port numbers, and OS path separators (`filepath.ToSlash`)
  before passing output to `assertGolden`. Normalize `\r\n` to `\n` if tests run on
  Windows.
- **Review every `-update` diff in git:** Running `go test ./... -update` refreshes
  golden files mechanically; inspect `git diff testdata/` carefully so regressions are
  never accidentally blessed as new goldens.
- **Avoid flag name collisions:** Declare `var update` unexported inside each package
  that needs it, or place shared golden helpers in one internal test-support package so
  `flag.Bool("update", ...)` is registered once per test binary.

## Hermetic Filesystem, Env, And Time Isolation

- **Scratch directories:** Always allocate writable scratch paths via `t.TempDir()`. Go
  removes the directory automatically after `t.Cleanup` completes, eliminating `/tmp`
  collisions across parallel runs. Combine with `os.OpenRoot(t.TempDir())` (Go 1.24+)
  when exercising `os.Root`-based production code.
- **Sequential-only process mutations:** `t.Setenv(k, v)` and Go 1.24+ `t.Chdir(dir)`
  mutate process-wide state and restore it automatically on cleanup. The `testing`
  package panics if either is called in a test or parent test that called `t.Parallel()`.
  Prefer passing config structs, `fs.FS`, or explicit paths into constructors so tests
  stay parallelizable; fall back to `t.Setenv` / `t.Chdir` only when testing env/cwd
  adapters directly.
- **Deterministic randomness and clocks:**
  - Inject `now func() time.Time` (or use `testing/synctest` fake clocks) rather than
    calling `time.Now()` inside business logic.
  - Seed `math/rand/v2` explicitly (`rand.New(rand.NewPCG(1, 2))`) when testing
    jitter, backoff, or sampling logic, and log any generated fuzz/property seed on
    failure so bugs reproduce deterministically.

## Catching Hidden State And Order Dependencies

Shared mutable state (package-level maps, `http.DefaultServeMux`, `prometheus.DefaultRegisterer`,
singleton DB handles) causes tests that pass individually to fail intermittently in CI:

- **Use isolated registries per test:** Construct fresh `chi.NewRouter()`,
  `http.NewServeMux()`, and `prometheus.NewRegistry()` instances inside each test rather
  than mutating package-level defaults.
- **Verify order independence:** Run `go test -race -shuffle=on -count=2 ./...` before
  merging changes to stateful packages. `-shuffle=on` randomizes test and benchmark
  order within each package and prints the shuffle seed (`-test.shuffle=<seed>`) so any
  exposed dependency can be replayed deterministically.
- **Isolate database tests cleanly:** Give each test either its own schema/database or a
  transaction rolled back in `t.Cleanup` (when code under test does not open independent
  connections or commit nested transactions). Never truncate shared tables across
  concurrent `t.Parallel()` tests.
