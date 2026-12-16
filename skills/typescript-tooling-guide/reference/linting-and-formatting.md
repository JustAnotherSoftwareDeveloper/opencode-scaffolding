# Linting And Formatting

Use **Biome v2** as the fast, unified greenfield default (formatting + linting + import
sorting + type-aware rules without invoking `tsc`), and **ESLint v9+ Flat Config +
`typescript-eslint` v8** when a brownfield repo or strict type-checked rule set requires
full `tsc`-backed analysis.

## Greenfield Default: Biome v2

Biome v2 adds built-in **type-aware lint rules** (via its `types` domain, catching
`noFloatingPromises` and `noUnnecessaryConditions` without launching `tsc`), automatic
ecosystem **domains** (`test`, `react`, etc.), and monorepo root inheritance via
`"extends": "//"`.

```json
{
  "$schema": "https://biomejs.dev/schemas/2.0.0/schema.json",
  "files": {
    "includes": ["src/**", "tests/**", "!**/*.d.ts"]
  },
  "assist": {
    "actions": {
      "source": {
        "organizeImports": "on"
      }
    }
  },
  "formatter": {
    "enabled": true,
    "indentStyle": "space",
    "indentWidth": 2,
    "lineWidth": 100
  },
  "linter": {
    "enabled": true,
    "domains": {
      "types": "recommended"
    },
    "rules": {
      "recommended": true,
      "correctness": {
        "noUnusedVariables": "error",
        "noUnusedImports": "error"
      },
      "style": {
        "noNonNullAssertion": "error",
        "useConst": "error",
        "useNodejsImportProtocol": "error"
      },
      "suspicious": {
        "noExplicitAny": "error"
      }
    }
  }
}
```

- **Monorepo nested configs:** Place a minimal `biome.json` inside a workspace package
  with `{ "extends": "//" }` to inherit the root config without fragile relative paths.
- **Pin Biome exact versions:** Upgrade with `bun add -d --exact @biomejs/biome` and run
  `bunx biome migrate --write` so formatter diffs never churn unexpectedly across devs.
- **Check both `src/` and `tests/`:** Run `biome check src/ tests/` in CI (read-only) and
  `biome check --write src/ tests/` locally. Remember Biome's project scanner reads files
  for type inference outside the diagnosed target set — scanning a file does not mean
  lint diagnostics ran on it unless it is in the target path/includes.

## ESLint v9+ Flat Config + `typescript-eslint` v8 (`projectService`)

Use ESLint alongside (or instead of) Biome when a repository needs full TypeScript
type-checker precision (`strictTypeChecked`, `@typescript-eslint/unbound-method`,
`@typescript-eslint/no-misused-promises`, custom AST/architecture boundary rules):

```ts
// eslint.config.mjs
import js from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      "@typescript-eslint/no-floating-promises": "error",
      "@typescript-eslint/no-misused-promises": "error",
      "@typescript-eslint/unbound-method": "error",
    },
  },
  {
    files: ["**/*.{js,mjs,cjs}"],
    ...tseslint.configs.disableTypeChecked,
  },
);
```

- **`projectService: true` scope gotcha:** `projectService` uses TypeScript's language
  service for speed and monorepo ergonomics, and `allowDefaultProject` can lint files not
  listed in `tsconfig.json` — that does **not** prove `tsc --noEmit` checked those files.
  Always run `tsc --noEmit` as a separate gate.
- **Prettier ignore-file trap (brownfield ESLint + Prettier repos):** Prettier resolves
  `.prettierrc` relative to each target file, but resolves `.prettierignore` relative to
  the **current working directory** unless `--ignore-path` is passed explicitly.

## Check Mode vs. Write Mode And Brownfield Ratcheting

- **CI is strictly check-only:** Never run `--write` or `--fix` in CI; fail the build on
  any formatting or lint drift.
- **Brownfield ratcheting:** When tightening lint rules on a legacy repository, enable
  the new rules as errors for new/modified paths or workspace packages first (or apply
  mechanical autofixes in a dedicated, standalone PR separate from feature behavior diffs).
