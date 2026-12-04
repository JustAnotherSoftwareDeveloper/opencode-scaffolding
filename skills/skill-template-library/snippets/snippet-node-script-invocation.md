# Script Invocation (Node)

> **Illustrative snippet (snippet-only note; remove after instantiation):** This
> snippet is an illustrative template, not a normative description of a specific
> workspace. Replace every `<...>` placeholder with the concrete name or path
> declared by the containing skill before use. An unresolved placeholder is not a
> valid invocation.

**Script invocation (Node):**

```shell
bun run --cwd ~/.config/opencode/scripts/node <script-name> [args]
```

- **Script name** — Replace `<script-name>` with the exact key registered under
  `"scripts"` in `~/.config/opencode/scripts/node/package.json`. The key may be
  namespaced: the checked-in `lint:md` key is invoked as
  `bun run --cwd ~/.config/opencode/scripts/node lint:md -- <path>`.
- **File stem** — Replace `<file-stem>` with the kebab-case stem of the CLI file
  under `src/cli/`. The key and stem normally coincide for a new script but need
  not: key `example` uses `src/cli/example.ts`, while key `lint:md` uses
  `src/cli/lint-md.ts`. Use the stem in every `<file-stem>` path below.
- **CLI definition** — Define the CLI with `cleye`: import it and export a typed `argv` parser.
- **Exit codes** — Import the `ExitCode` enum from `src/lib/shared/exit-codes.ts`; its
  members are `CLEAN`, `VIOLATIONS`, `CONFIG_ERROR`, and `INVALID_INPUT`. From
  `src/cli/`, the relative import is `../lib/shared/exit-codes.ts`.
- **Die helper** — Import `die(message, code)` from `src/lib/shared/format.ts`; `code`
  is a required `ExitCode`, and the helper writes the message to stderr and exits
  the process.
- **Capture stdout** as structured output (JSON preferred).
- **Test file** — Add `tests/<file-stem>.test.ts` for unit tests and
  `tests/<file-stem>.cli.test.ts` for CLI integration tests that assert the exit
  code.
- **Python-primary / Node-secondary** — prefer Python scripts unless the toolchain or ecosystem (npm packages, bundlers, TypeScript) justifies Node.
