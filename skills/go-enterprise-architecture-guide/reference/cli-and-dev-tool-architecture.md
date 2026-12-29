# CLI And Dev-Tool Architecture

Build cross-platform, single-binary Go CLIs around constructor-injected **Cobra v1.10+**
command trees, lightweight typed **`koanf` v2** configuration layering, deterministic
`clig.dev` UX, and strict `stdout`/`stderr` separation.

For static cross-compilation, DCE binary-size auditing, `GoReleaser` v2, package
managers, SBOMs, Cosign v3, and SLSA provenance, load `go-tooling-guide` and consult
`go-tooling-guide -> reference/cross-compilation-goreleaser-and-supply-chain.md`. For
in-process CLI unit tests, golden files, and subprocess smoke tests, load
`go-testing-guide` and consult
`go-testing-guide -> reference/enterprise-http-rpc-db-and-cli-testing.md`.

## Cobra V1.10+ Flagship Architecture

Default to `github.com/spf13/cobra` (`v1.10+`) for multi-command CLIs and developer
tools, enforcing strict global-free construction instead of `cobra-cli`'s legacy
global-variable scaffold:

- **Constructor-injected command trees:** Build every command in a constructor
  (`NewRootCmd(deps Deps) *cobra.Command`, `newDeployCmd(deps Deps) *cobra.Command`)
  that receives its dependencies (API clients, filesystem roots, clock, version info)
  and binds flags to local option structs. Eliminate package-level `var rootCmd`,
  package-level flag variables, and `init()` flag registration completely.
- **Use `RunE` with `SilenceUsage: true` and `SilenceErrors: true`:** Set both
  booleans on the root command so operational errors never print a wall of usage text
  and Cobra never prints duplicate error lines before `main.go` maps the exit code.
- **Use explicit Cobra I/O streams:** Read input from `cmd.InOrStdin()`, write
  primary output to `cmd.OutOrStdout()`, and write diagnostics/errors to
  `cmd.ErrOrStderr()`. Never write directly to `os.Stdout` or call `fmt.Println` inside
  command handlers.
- **Thin `main.go` with `signal.NotifyContext` and centralized exit codes:** Keep
  `main()` responsible solely for OS signal trapping, executing the root command via
  `ExecuteContext(ctx)`, formatting the final error once, and mapping error types to
  exit codes (`0` success, `1` operational/domain failure, `2` usage/flag error,
  `130` `SIGINT` cancellation).

```go
// cmd/myctl/main.go
func main() {
	os.Exit(run())
}

func run() int {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	cmd := cli.NewRootCmd(cli.Deps{
		Version: buildVersion(),
		Now:     time.Now,
	})
	cmd.SetIn(os.Stdin)
	cmd.SetOut(os.Stdout)
	cmd.SetErr(os.Stderr)

	if err := cmd.ExecuteContext(ctx); err != nil {
		if errors.Is(err, context.Canceled) {
			return 130
		}
		var usageErr *cli.UsageError
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		if errors.As(err, &usageErr) {
			return 2
		}
		return 1
	}
	return 0
}
```

```go
// internal/cli/root.go
func NewRootCmd(deps Deps) *cobra.Command {
	var globalOpts GlobalOptions

	root := &cobra.Command{
		Use:           "myctl",
		Short:         "Manage deployment workflows",
		SilenceUsage:  true,
		SilenceErrors: true,
	}
	root.SetFlagErrorFunc(func(_ *cobra.Command, err error) error {
		return &UsageError{Err: err}
	})
	root.PersistentFlags().StringVar(&globalOpts.ConfigPath, "config", "", "path to config file")
	root.PersistentFlags().BoolVar(&globalOpts.JSON, "json", false, "emit machine-readable JSON")

	root.AddCommand(newDeployCmd(deps, &globalOpts))
	return root
}
```

## Lightweight Config Layering With `koanf` V2

Avoid pulling `spf13/viper` into CLIs by default—its transitive dependency graph
bloats binary size and its package-level global instance fights test isolation. Pair
Cobra with **`github.com/knadh/koanf/v2`** (`Go 1.23+`; `v2.3+` adds internal mutex
safety) using only the modular provider/parser packages you need:

- `github.com/knadh/koanf/providers/file` + `github.com/knadh/koanf/parsers/yaml` for
  optional YAML config files (`$XDG_CONFIG_HOME/<app>/config.yaml` or `--config`).
- `github.com/knadh/koanf/providers/env/v2` for prefixed environment variables
  (for example, `MYCTL_API_TIMEOUT`).
- `github.com/knadh/koanf/providers/posflag` to overlay explicitly set `spf13/pflag`
  CLI flags directly onto the `koanf.Koanf` instance.

Load sources in deterministic ascending precedence: **typed struct defaults -> config
file -> environment variables -> explicit CLI flags**, then unmarshal once into a
validated struct inside `PersistentPreRunE` or a command-scoped loader. For small CLIs
with 3–5 flags and env vars, skip `koanf` altogether and map `os.LookupEnv` directly
into flag defaults.

## Dynamic Shell Completions And `clig.dev` UX

- **Dynamic completions:** Attach `ValidArgsFunction` for positional resource names
  and `cmd.RegisterFlagCompletionFunc` for dynamic flag values. Always return an
  explicit `cobra.ShellCompDirective` (`cobra.ShellCompDirectiveNoFileComp` for
  non-path tokens, `cobra.ShellCompDirectiveError` on lookup failure) and enforce a
  short completion timeout (`<= 2s`) so shell tab-completion never hangs.
- **Strict stream contract (`clig.dev`):** Emit primary command output (tables, JSON,
  IDs, piped payloads) exclusively to `OutOrStdout()`. Route logs, progress spinners,
  deprecation notices, and errors exclusively to `ErrOrStderr()`.
- **Machine mode and terminal awareness:** Support `--json` (or `--output json`) for
  scriptable commands; respect `NO_COLOR` and check whether `OutOrStdout()` is a TTY
  (via `golang.org/x/term.IsTerminal` when backed by `*os.File`) before rendering ANSI
  colors, spinners, or interactive prompts.
- **Non-interactive CI safety:** Fail fast with a clear remediation hint if a
  destructive or interactive prompt would block when `stdin` is not a TTY; provide
  explicit `--yes` / `--force` flags for automation.

## Alternative CLI Frameworks And Bubble Tea V2 TUIs

Preserve existing CLI frameworks in brownfield repositories or pick a lighter option
when Cobra's command tree is unnecessary:

- **`Kong` (`github.com/alecthomas/kong`, `v1.x`):** Struct-tag declarative CLI parser
  that binds flags, subcommands, environment variables, and validation directly onto Go
  structs with minimal boilerplate.
- **`urfave/cli` (`github.com/urfave/cli`):** Zero-external-dependency CLI framework
  suitable for ultra-small binaries. When custom help templates or shell completion are
  unused, compile with `-tags=urfave_cli_no_template,urfave_cli_no_completion` to keep
  `text/template` from disabling linker dead-code elimination.
- **Interactive TUIs with Bubble Tea v2 (`charm.land/bubbletea/v2`):** Use Bubble Tea
  v2 for rich full-screen or inline interactive terminal UIs, upgrading companion
  packages in lockstep (`charm.land/bubbles/v2` and pure `charm.land/lipgloss/v2`).
  Bubble Tea v2 replaces legacy v1 `github.com/charmbracelet/bubbletea` imperative
  options (`tea.WithAltScreen()`, `tea.EnterAltScreen`) with a **declarative `tea.View`
  struct** returned by the model's `View()` method and progressive `tea.KeyMsg` fields
  (`ShiftedCode`, `BaseCode`, `IsRepeat`, `Keystroke()`):

```go
func (m model) View() tea.View {
	v := tea.NewView(m.renderDashboard())
	v.AltScreen = true
	return v
}
```

Gate interactive TUI launches behind TTY detection and `--no-tui` / `--json` fallbacks
so the binary remains scriptable in CI pipelines.
