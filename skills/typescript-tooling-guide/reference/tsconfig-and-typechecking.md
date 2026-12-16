# Tsconfig And Typechecking

Configure `tsconfig.json` strictly so static checking matches runtime module resolution,
covers both `src/` and `tests/`, and guarantees erasable, transpiler-safe TypeScript.

## Enterprise Strictness Baseline

Every new TypeScript project should enable these safety flags together:

- `"strict": true` — baseline (`strictNullChecks`, `noImplicitAny`, `useUnknownInCatchVariables`, etc.).
- `"noUncheckedIndexedAccess": true` — array/record indexing returns `T | undefined`,
  catching the #1 source of runtime `TypeError: Cannot read properties of undefined`.
- `"exactOptionalPropertyTypes": true` — separates missing keys from explicit `undefined`.
- `"noImplicitOverride": true` — catches orphaned subclass methods when base APIs change.
- `"verbatimModuleSyntax": true` — enforces explicit `import type` / `export type` so
  single-file transpilers (Bun, `oxc`, Node type stripping) never mis-elide imports.
- `"erasableSyntaxOnly": true` (TS 5.8+) — bans `enum`, runtime `namespace`, class
  parameter properties, and `import =`/`export =`, guaranteeing native Node 22/24 type
  stripping and clean ECMAScript semantics.

## Production `tsconfig.json` Blueprints

### 1. Bun-First Application / Service / CLI (`noEmit: true`)

```json
{
  "compilerOptions": {
    "target": "ESNext",
    "lib": ["ESNext"],
    "module": "Preserve",
    "moduleResolution": "bundler",
    "types": ["bun"],
    "allowImportingTsExtensions": true,
    "noEmit": true,
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "verbatimModuleSyntax": true,
    "erasableSyntaxOnly": true,
    "resolveJsonModule": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true
  },
  "include": ["src/**/*.ts", "tests/**/*.ts"]
}
```

### 2. Node.js 22/24 LTS Service Or Compiled Library (`NodeNext`)

Use `"module": "NodeNext"` and `"moduleResolution": "NodeNext"` whenever code runs on
Node ESM directly so `tsc` enforces Node's exact extension and `package.json` `exports`
rules. Add `"isolatedDeclarations": true` and `"declarationMap": true` for publishable
libraries (unlocking `oxc-transform` parallel `.d.ts` emit in `tsdown`):

```json
{
  "compilerOptions": {
    "target": "ES2024",
    "lib": ["ES2024"],
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "types": ["node"],
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "verbatimModuleSyntax": true,
    "erasableSyntaxOnly": true,
    "isolatedDeclarations": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "outDir": "./dist",
    "rootDir": "./src",
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true
  },
  "include": ["src/**/*.ts"]
}
```

*(Keep a separate `tsconfig.typecheck.json` extending `tsconfig.json` with `"noEmit": true`
and `"include": ["src/**/*.ts", "tests/**/*.ts"]` so tests are type-checked without being
emitted into `dist/`.)*

## Scope Traps And Verification Commands

- **Never assume a green `tsc --noEmit` checked every file:** Misconfigured `include`/
  `exclude` or missing `tests/` globs silently skip files. Verify actual compiler config
  and program membership with:

```bash
bunx tsc --showConfig
bunx tsc --noEmit --listFilesOnly | grep -E '^(src|tests)/'
```

- **Never set `allowJs` or `checkJs` in TypeScript-only projects.**
- **Do not rely on `paths` aliases in Node native execution or emitted libraries:** `tsc`
  does not rewrite `paths` in emitted JS, and Node native type stripping ignores
  `tsconfig.json`. Prefer standard relative imports or `package.json` `#imports` subpath
  imports (`"#lib/*": "./src/lib/*"`) which Node and Bun both resolve natively.
- **Monorepos (`tsc -b`):** Use TypeScript Project References (`"composite": true`,
  `"references": [...]`) for incremental multi-package builds, or evaluate native
  TypeScript compiler previews (`tsgo`) strictly as an opt-in CI accelerator while keeping
  standard `tsc` parity verified.
- **TS 6.0+ awareness:** Note that `types: []` (explicit `@types/*` opt-in rather than
  auto-loading every `@types/*` in `node_modules`) and `strict: true` are modern defaults;
  always declare `"types": ["bun"]` or `"types": ["node"]` explicitly.
