# Community Health Files, Templates, And Docs-As-Code CI

GitHub-specific discovery paths, phased rollout rules, starter template rendering, and
optional GitHub Actions documentation checks. For host-agnostic `README.md` storefront
craft, anti-slop rules, and progressive-disclosure splitting into `SETUP.md`,
`INSTALL.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`, `CHANGELOG.md`, `docs/`, or opt-in
`AGENTS.md`, load `repo-docs-guide` explicitly and read
`repo-docs-guide -> #documentation-files`.

## Phased Community Health Rollout

Match community health files to repository visibility and collaboration stage—never
commit empty or placeholder stubs on day one:

- **Private / solo day-1 repositories:** Ship only a concise `README.md` and `LICENSE`
  (plus `.gitignore` and `.gitattributes`). Add PR templates or `CODEOWNERS` only when
  collaborators or review rules require them.
- **Public / open-source or team repositories:** Evaluate GitHub's **Community Profile
  checklist** (`README`, `LICENSE`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`,
  `SECURITY.md`, issue templates/forms, and PR template) and include the files that
  reflect real project policies.
- **Account or organization `.github` inheritance:** A public repository named `.github`
  under a user or organization account supplies fallback defaults for community health
  files (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue/PR templates)
  whenever an individual repository omits them. Check whether account defaults already
  exist (`gh repo view OWNER/.github --json name,visibility`) before duplicating
  identical policies across every repo.

## GitHub File Discovery Paths And Precedence

When multiple supported paths exist, GitHub evaluates them in strict precedence order
and uses the **first match** it finds:

- **`README.md`:** `.github/` > repository root (`/`) > `docs/`. Prefer repository
  root for universal visibility outside GitHub. GitHub truncates rendered READMEs
  beyond 500 KiB.
- **`SECURITY.md`:** `.github/SECURITY.md` > `/SECURITY.md` > `docs/SECURITY.md`.
- **`CODEOWNERS` (extensionless):** `.github/CODEOWNERS` > `/CODEOWNERS` >
  `docs/CODEOWNERS`.
- **Pull request templates:** `.github/pull_request_template.md` >
  `/pull_request_template.md` > `docs/pull_request_template.md` (case-insensitive). For
  multiple templates, place them inside a `PULL_REQUEST_TEMPLATE/` subdirectory under
  one of those three locations.
- **Issue templates and YAML issue forms:** Must live under `.github/ISSUE_TEMPLATE/`
  only:
  - Markdown templates (`.md`) require YAML frontmatter with `name:` and `about:`.
  - Structured YAML issue forms (`.yml`) require `name:` and `description:` plus a
    `body:` field list.
  - Optional `.github/ISSUE_TEMPLATE/config.yml` controls `blank_issues_enabled` and
    external contact links in the issue chooser.

Prefer `.github/` for GitHub-specific operational metadata (`ISSUE_TEMPLATE/`,
`pull_request_template.md`, `CODEOWNERS`, `SECURITY.md`) so the repository root stays
uncluttered for human-facing docs (`README.md`, `LICENSE`, `SETUP.md`, `CONTRIBUTING.md`).

## Rendering Starter Community Health Templates

Starter `.tmpl` scaffolds live under `templates/` in this skill and are intended for
public, team, or explicitly requested community health setups (never render them
unsolicited into minimal private day-1 repos):

- **`templates/SECURITY.md.tmpl` -> `.github/SECURITY.md` (or `/SECURITY.md`):**
  Replace the project name, supported version/branch scope, security contact email, and
  expected response window in days. Keep the Private Vulnerability Reporting bullet only
  when Private Vulnerability Reporting is enabled on the repository; delete it otherwise.
- **`templates/pull_request_template.md.tmpl` -> `.github/pull_request_template.md`:**
  Keep the checklist concise and match the repository's actual verification command
  (removing any lines that do not apply).
- **`templates/bug_report.yml.tmpl` -> `.github/ISSUE_TEMPLATE/bug_report.yml`:**
  Replace the default bug-report metadata, labels, and environment options to match the
  repository's real OS/runtime matrix.
- **`templates/issue_template_config.yml.tmpl` -> `.github/ISSUE_TEMPLATE/config.yml`:**
  Set `blank_issues_enabled` and populate real external support or discussion
  `contact_links:` (or omit `contact_links:` entirely when none apply—GitHub already
  renders a native Security Policy link when `SECURITY.md` or Private Vulnerability
  Reporting is configured, and `/security/advisories/new` returns 404 when PVR is off).

Before staging any rendered template, confirm zero template markers remain, verify YAML
syntax for `.yml` issue forms, and confirm every linked file or URL resolves.

## Docs-As-Code Verification In GitHub Actions

For repositories with active documentation or public contributors, guard against syntax
rot and broken links in CI using three lightweight, composable checks:

- **Markdown syntax (`markdownlint-cli2`):** Enforces consistent heading, list, and
  fenced-code syntax via `DavidAnson/markdownlint-cli2-action` and a root
  `.markdownlint-cli2.yaml` or `.markdownlint.json` config (or the repository's own
  Markdown linter when one already exists).
- **Link verification (`lychee`):** Checks internal relative paths and external URLs via
  `lycheeverse/lychee-action` and `lychee.toml`. Run fast **local/relative link checks**
  (`--offline --include-fragments --root-dir .` so `#heading` anchors and leading-`/`
  repo-root-relative links validate cleanly) as a blocking pull-request gate, and cache
  or schedule **external HTTP URL checks** on a nightly/weekly cron so third-party rate
  limits or transient outages do not block unrelated PRs.
- **Optional prose style (`Vale`):** Runs configurable style rules via
  `vale-cli/vale-action` and `.vale.ini`. Introduce non-blocking (`fail_on_error: false`
  at `suggestion` level) while teams calibrate terminology rules.

When authoring `.github/workflows/docs-ci.yml`, follow
[PRs, Releases, And Actions](prs-releases-and-actions.md): declare minimal explicit
`permissions:` (`contents: read` by default, adding `pull-requests: write` only on a
review-commenting job) and pin every third-party Action to a verified 40-character
commit SHA with a trailing version comment rather than a mutable major tag.
