# Security, Config, And Docker

Validate configuration fail-fast at startup, apply OWASP Node/TS runtime defenses, and
build minimal, non-root, signal-safe multi-stage Docker images for Bun and Node.js.

## Fail-Fast Configuration And Env-Loader Precedence Traps

Validate `process.env` once inside `src/bootstrap.ts` with Zod v4 (`z.coerce.number()`,
explicit defaults, no fallback secrets) and pass the immutable `AppConfig` object down —
never scatter raw `process.env.FOO` reads across `src/lib/`.

Know the sharp precedence differences across env loaders so local dev, tests, and
production never silently disagree:

- **Bun:** Automatically loads `.env`, `.env.local`, and `.env.<NODE_ENV|BUN_ENV>` (`BUN_ENV`
  takes precedence over `NODE_ENV`; `bun test` forces `NODE_ENV=test` and loads `.env.test`).
  Explicit shell variables win over `.env` files; later `--env-file` flags win over
  earlier ones.
- **Node.js 22/24 native (`--env-file` / `process.loadEnvFile`):** Multiple `--env-file`
  flags follow **last-wins** for files, while pre-existing shell env wins. Note that
  `process.loadEnvFile()` does not overwrite already-set env keys (first-call-wins).
- **`dotenv` (brownfield):** First-wins by default unless `{ override: true }` is passed.
  Never import `dotenv/config` inside `src/lib/`.
- **Container secrets:** Support reading secrets from files (e.g., Docker/Kubernetes
  mounted `/run/secrets/<name>` via `*_FILE` convention) in addition to env vars, and
  never bake `.env` files into Docker images.

## OWASP TypeScript / Node / Bun Runtime Defenses

- **Prototype pollution:** Store untrusted dynamic keys in `Map`/`Set` or
  `Object.create(null)`, validate external JSON with `z.strictObject()`, never recursively
  merge untrusted keys without rejecting `__proto__`, `constructor`, and `prototype`. On
  Node.js, run with `--disable-proto=delete` as defense in depth.
- **ReDoS (Catastrophic Backtracking):** Never run nested/overlapping quantifiers
  (`(a+)+`, `(a|ab)+`) on untrusted strings; cap input length first or use linear-time
  `re2` when evaluating complex patterns.
- **SSRF:** Enforce explicit domain allowlists and `https:` scheme only; disable
  automatic redirects (`redirect: "manual"`) on user-influenced URL fetches so redirects
  cannot pivot to `169.254.169.254` or internal RFC 1918 networks.
- **Command injection:** Never call `child_process.exec()` with interpolated strings.
  Always pass argument arrays to `Bun.spawn([bin, ...args])` or `execFile(bin, args)`
  without spawning a shell.
- **Path traversal:** Resolve both base and target with `path.resolve()`, then verify
  `const rel = path.relative(base, target)` satisfies `!rel.startsWith("..") && !path.isAbsolute(rel)`
  (and `realpath()` when symlinks are possible).
- **Constant-time secret comparison & headers:** Use `crypto.timingSafeEqual()` (checking
  byte lengths first) for HMAC/webhook/token checks; enable security headers
  (`hono/secure-headers` or `@fastify/helmet`) and explicit CORS origin allowlists.
- **Node.js `--permission` model (Node 22/24):** For sandboxed batch/CLI workloads on
  Node, restrict filesystem/network/child-process access via `--permission --allow-fs-read=...`.

## Production Multi-Stage Dockerfiles

Always include a `.dockerignore` excluding `node_modules`, `.git`, `.env*`, `dist`,
`coverage`, and `Dockerfile*`. Never run as `root`, never use `:latest`, and never wrap
your entrypoint in `sh -c` or `npm start` (shells swallow `SIGTERM`).

### Bun-First Multi-Stage Dockerfile (`oven/bun:1-slim` / `1-distroless`)

```dockerfile
# syntax=docker/dockerfile:1
FROM oven/bun:1.2-slim AS base
WORKDIR /usr/src/app

FROM base AS install
RUN mkdir -p /temp/prod
COPY package.json bun.lock /temp/prod/
RUN cd /temp/prod && bun install --frozen-lockfile --production

FROM oven/bun:1.2-distroless AS release
WORKDIR /usr/src/app
ENV NODE_ENV=production
COPY --from=install --chown=bun:bun /temp/prod/node_modules ./node_modules
COPY --chown=bun:bun package.json ./
COPY --chown=bun:bun src ./src
USER bun
EXPOSE 3000/tcp
ENTRYPOINT ["bun", "run", "src/api/server.ts"]
```

- **Single-binary option:** For ultra-small scratch/distroless containers, run
  `bun build --compile --minify --sourcemap=external src/api/server.ts --outfile /app/server`
  in the build stage and copy only `/app/server` into `gcr.io/distroless/cc-debian12` or
  `oven/bun:1.2-distroless`.

### Node.js 22/24 LTS Multi-Stage Dockerfile (`node:22-slim` + `dumb-init`)

Prefer `node:22-slim` / `node:24-slim` (glibc) over `alpine` (musl libc frequently breaks
pre-built native `node-gyp` addons and DNS edge cases). Node is not designed to run as
PID 1 — wrap with `dumb-init` so `SIGTERM` reaches Node reliably:

```dockerfile
# syntax=docker/dockerfile:1
FROM node:22-slim AS builder
WORKDIR /app
RUN corepack enable && corepack prepare pnpm@10 --activate
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml* ./
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm run build && pnpm --prod deploy /prod

FROM node:22-slim AS release
RUN apt-get update && apt-get install -y --no-install-recommends dumb-init \
    && rm -rf /var/lib/apt/lists/*
ENV NODE_ENV=production
WORKDIR /app
COPY --from=builder --chown=node:node /prod ./
USER node
EXPOSE 3000/tcp
ENTRYPOINT ["dumb-init", "--"]
CMD ["node", "dist/api/server.js"]
```

- **Build-time smoke check:** Verify the built container imports/parses cleanly in CI
  before pushing (e.g., `docker run --rm --entrypoint bun <image> -e 'import "./src/api/app.ts"'`).
