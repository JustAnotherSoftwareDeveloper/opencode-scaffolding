# Message Conventions Reference

Read this reference after `SKILL.md` for calibrated multi-line bulleted examples,
Conventional Commits formatting, and `commitlint` or `gitlint` default rule overrides.

## Worked Multi-Line Examples

### Context Paragraph Plus Bullets

Use a short lead paragraph when the root cause or motivation spans the bullets:

```text
Fix login redirect loop after session expiry

Expired sessions currently send users back to the login route without
clearing the stale token, triggering an infinite redirect after idle
timeout.

- Refresh the access token once before retrying failed auth requests so
  single expiries recover transparently
- Clear the cached session and redirect once when refresh fails so
  revoked sessions exit cleanly
- Add integration coverage for expired and revoked token paths
```

### Compact Bulleted Body

Skip the lead paragraph when the subject and bullets already explain the *what* and
*why* clearly:

```text
Consolidate script validators into shared packages

- Extract skill metadata, catalog, and validator helpers into shared
  Python packages to remove duplicated schema loading across CLIs
- Register check-skill in pyproject.toml and enforce SCRIPT-001 against
  executable scripts inside skill directories
- Replace legacy eval harnesses with mirrored unit suites covering CLI
  entry points and error paths
```

### Conventional Commits With Bullets And Trailers

Use when repository policy or history adopts Conventional Commits:

```text
feat(auth)!: require email check on new devices

New-device logins previously granted full write access immediately,
exposing accounts when credentials were reused.

- Issue read-only session tokens for unrecognized devices until the
  verification link is confirmed
- Preserve full access for already-trusted device fingerprints
- Emit an audit event when verification upgrades a session

BREAKING CHANGE: POST /login no longer returns the legacy sessionToken
field; clients must read accessToken instead.
Closes #418
```

### Avoid vs. Prefer

Avoid mechanical diff recaps and vague subjects:

```text
Updated auth files.

- Updated src/auth.ts
- Changed src/middleware.ts
- Added test in tests/auth.test.ts
```

Prefer intent-driven bullets grouped by behavior:

```text
Reject expired refresh tokens in auth middleware

- Validate refresh token expiry before issuing replacement access tokens
- Return 401 with an explicit session_expired error code instead of 500
- Cover boundary expiry timestamps in auth middleware tests
```

## Conventional Commits Quick Reference

When a repository adopts Conventional Commits 1.0.0:

- **Header:** `<type>[optional (scope)][optional !]: <description>`
- **Standard types:** `feat` (new feature), `fix` (bug fix), `refactor`, `docs`, `test`,
  `chore`, `build`, `ci`, `perf`, `style`, `revert`.
- **Casing:** Lowercase `type` and lowercase first word of `description` (except proper
  nouns, acronyms, and identifiers).
- **Breaking changes:** Mark with `!` before `:` and/or a `BREAKING CHANGE: <detail>`
  trailer (uppercase token).
- **Atomic types:** If staged changes span two distinct types (such as a `feat` and an
  unrelated `refactor`), split into separate commits.

## Tool Default Overrides

Repository configuration always overrides these defaults; inspect local config first.

### commitlint (`@commitlint/config-conventional`)

- **Line limits:** 100 characters for header, body lines, and footer lines (URLs and
  email trailers exempt).
- **Header rules:** Enforces lowercase `type` from the 11 standard types above, forbids
  trailing `.`, and forbids sentence-case, start-case, pascal-case, or upper-case
  subjects.
- **Body and trailers:** Warns on missing leading blank lines before body and footers;
  does not require a body by default unless configured.
- **Non-interactive validation:** Check config with
  `npx --no-install commitlint --print-config json` and validate a candidate message via
  `npx --no-install commitlint <<'EOF'`.

### gitlint (Built-In Defaults)

- **Line limits:** 72-character max title (5-character min); 80-character max body line
  length.
- **Title rules:** Forbids trailing `.`, `!`, `,`, `;`, `?`, hard tabs, leading or
  trailing whitespace, and the standalone word `WIP`.
- **Body rules:** Requires an empty second line and a non-empty body of at least 20
  characters (excluding newlines) on non-merge commits.
- **Non-interactive validation:** Avoid interactive `gitlint run-hook`; use
  `gitlint --staged --msg-filename <file>` or pipe via stdin (`gitlint < <file>`).
