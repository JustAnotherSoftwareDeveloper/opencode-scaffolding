# Node Script Invocation

Use Node/Bun scripts only when core logic requires a Node ecosystem library (`remark`,
`mdast`, `typescript`, `babel`) with no mature Python equivalent.

```sh
bun run --cwd ~/.config/opencode/scripts/node <script-name> [args]
```

- **`<script-name>`:** Exact key in `scripts/node/package.json` (for example, `lint:md`
  invokes `src/cli/lint-md.ts`).
- **`<file-stem>`:** Kebab-case filename stem under `src/cli/<file-stem>.ts`.
- **CLI & errors:** Parse arguments with `cleye`; import `ExitCode` (`CLEAN`,
  `VIOLATIONS`, `CONFIG_ERROR`, `INVALID_INPUT`) from `../lib/shared/exit-codes.ts` and
  `die(message, code)` from `../lib/shared/format.ts`.
- **Tests:** Add `tests/<file-stem>.test.ts` and `tests/<file-stem>.cli.test.ts`.
- **Output:** Capture stdout (JSON preferred) and treat non-zero exit as failure.
