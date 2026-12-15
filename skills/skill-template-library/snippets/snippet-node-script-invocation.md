# Node Script Invocation

Use Bun + TypeScript scripts only when core logic requires an npm/JS ecosystem library
(`remark`, `mdast`, `typescript`, JS/TS AST tooling) with no clean Python equivalent.

```sh
bun run --cwd ~/.config/opencode/scripts/node <script-name> [args]
```

- **`<script-name>`:** Exact key in `scripts/node/package.json` (for example, `lint:md`
  invokes `src/cli/lint-md.ts`).
- **`src/cli/<kebab-name>.ts`:** One thin `cleye` adapter per CLI exporting a
  unit-testable `run*()` entry guarded by `if (import.meta.main)`.
- **`src/lib/`:** Expansive, shared-by-default capability packages
  (`src/lib/<capability>/index.ts` with explicit named re-exports) plus domain-neutral
  primitives in `src/lib/shared/index.ts` (generic exit codes `0/1/2/3`, `die`/error
  formatting, safe path helpers).
- **Tests:** Mirror capability modules under `tests/` with enforced 100% unit test
  coverage (`test:unit:coverage`) plus `Bun.spawnSync` CLI tests (`tests/<cli>.cli.test.ts`).
- **Output:** Capture pure stdout (JSON preferred) and treat non-zero exit as failure.
