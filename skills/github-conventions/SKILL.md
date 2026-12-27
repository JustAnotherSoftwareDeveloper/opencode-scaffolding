---
name: github-conventions
description: "Use as passive reference when GitHub CLI (gh), repository visibility, default licensing, SSH remotes or signing, rulesets, secret scanning, community health files/templates, docs CI, pull requests, releases, or Actions conventions materially affect correctness."
selection:
  role: reference
  tags:
    topics:
      - GitHub CLI pitfalls
      - repository visibility and licensing
      - GitHub SSH remotes and commit signing
      - GitHub repository rulesets and security
      - GitHub community health files and docs CI
      - pull requests releases and Actions hygiene
    environments: [GitHub, Git, gh CLI]
    constraints: [passive reference, no execution authority]
  use_when:
    - configuring, auditing, or automating GitHub repos, rulesets, community health files, PRs, releases, or Actions via gh
    - planning or analyzing GitHub plan-tier security limits, visibility trade-offs, community profile files, or gh CLI semantics
  not_for:
    - routine local staging and multi-line committing (use commit-work)
    - bootstrapping a repository end to end directly (use setup-github-repo)
    - host-agnostic README storefront craft, anti-slop prose, or Diataxis docs splitting (use repo-docs-guide)
    - executing or mutating a repository without an owning operation (use setup-github-repo or generic-executor)
  supports: [setup-github-repo, generic-executor, generic-analysis, generic-audit]
class: documentation
---

# GitHub CLI And Repository Conventions

Passive reference for GitHub.com, GitHub CLI (`gh` 2.x), and Git repository conventions.
It provides standards, flag semantics, and starter templates only; verify live local Git
and GitHub account state before acting, and never treat examples here as execution or
account-mutation authority.

## High-Frequency Gotchas

- **Force non-interactive `gh` execution:** Set `GH_PROMPT_DISABLED=1`, `GH_PAGER=cat`,
  and `NO_COLOR=1` (or pass all required flags explicitly) so automation never hangs on
  prompts or pagers. `GH_TOKEN` takes precedence over `GITHUB_TOKEN` and stored logins.
- **Gate auth with plain `gh auth status --active`:** `gh auth status --json` exits `0`
  even when credentials are broken. Never kill `gh auth status` on a short timeout
  because it rotates expiring refresh tokens automatically unless `--no-refresh` is set.
- **Avoid `gh repo create --source` flag collisions:** `--source` uploads an existing
  local repository and fails if combined with `--add-readme`, `--gitignore`, `--license`,
  or `--template`. Populate those files locally first (using `gh repo gitignore view`,
  `gh repo license view`, or the personal-use template), commit, then push with
  `--source=. --remote=origin --push`.
- **Default to SSH remotes and private visibility:** Check `gh config get git_protocol`
  before creating or wiring remotes so `origin` uses `git@github.com:OWNER/REPO.git`.
  Default new repositories to `--private` unless public release is explicitly requested
  and secrets/licensing are audited.
- **Respect GitHub plan-tier boundaries on private repos:** Dependabot alerts and
  security updates are free on private repositories, whereas repo-level secret scanning,
  push protection, and private-repo rulesets require paid tiers (Pro/Team/Enterprise or
  Secret Protection). Handle HTTP `403`/`422` responses gracefully instead of aborting.
- **Follow strict sequencing for remotes and security flags:** Push at least one commit
  before applying `~DEFAULT_BRANCH` rulesets via `gh api` (empty remotes have no default
  branch), and enable `--enable-secret-scanning` before
  `--enable-secret-scanning-push-protection`.
- **Keep secrets out of argv and git history:** Pipe secrets into `gh secret set` via
  stdin rather than `--body`, and never rely on deleting or gitignoring a committed
  secret—rotate the credential immediately and purge history with `git filter-repo`.
- **Follow GitHub `.github/` precedence and avoid empty stubs:** GitHub resolves
  `README.md`, `SECURITY.md`, extensionless `CODEOWNERS`, and
  `pull_request_template.md` across `.github/` > root > `docs/` (first match wins) and
  requires issue templates/forms strictly under `.github/ISSUE_TEMPLATE/`. Keep day-1
  private repos lean (`README.md` + `LICENSE`) and render community health templates
  only for public/team repos or when requested; pair with `repo-docs-guide` for
  host-agnostic `README.md` and supplementary guide craft.

## Reference Files

- [Visibility And Licensing](reference/visibility-and-licensing.md) — Public vs. private
  vs. internal decision rules, plan-tier feature boundaries, visibility-change hazards,
  default Personal Use Only license rendering, OSS license lookup, and
  `.gitignore`/`.gitattributes` baselines.
- [Auth, SSH, And Remotes](reference/auth-ssh-and-remotes.md) — Active-account checks,
  multi-account switching, SSH-first remote wiring, SSH authentication vs. signing key
  separation on GitHub, `gpg.format ssh`, `allowed_signers`, and ID-prefixed GitHub
  noreply email verification.
- [Rulesets And Security](reference/rulesets-and-security.md) — `gh repo edit` presets
  for solo and team repos, modern `gh api` `~DEFAULT_BRANCH` Repository Ruleset payloads
  (`active` vs. `evaluate`), read-only `gh ruleset` inspection, and secret-leak
  remediation.
- [PRs, Releases, And Actions](reference/prs-releases-and-actions.md) — Non-interactive
  `gh pr create` (`--dry-run` push caveat, `--attach` exit behavior), `gh release create`
  (Immutable Releases, `--verify-tag`, `--fail-on-no-commits`), stdin `gh secret set`,
  and GitHub Actions minimal `permissions:` plus full-SHA pinning.
- [Community Health Files And Docs CI](reference/community-health-and-docs-ci.md) —
  Phased private vs. public Community Profile rollout, `.github/` > root > `docs/`
  discovery precedence, account `.github` inheritance, template rendering rules, and
  Docs-as-Code GitHub Actions (`markdownlint-cli2`, `lychee`, non-blocking `Vale`).
- [Personal Use Only License Template](templates/LICENSE.personal-use.tmpl) — Starter
  license template parameterized with year, copyright holder (git user or org), and
  contact email for repositories without an explicit OSS license.
- [Security Policy Template](templates/SECURITY.md.tmpl) — Starter `.github/SECURITY.md`
  vulnerability disclosure policy template.
- [Pull Request Template](templates/pull_request_template.md.tmpl) — Concise
  `.github/pull_request_template.md` checklist linking verification and docs-with-code
  updates.
- [Bug Report Issue Form Template](templates/bug_report.yml.tmpl) — Structured YAML
  issue form template for `.github/ISSUE_TEMPLATE/bug_report.yml`.
- [Issue Chooser Config Template](templates/issue_template_config.yml.tmpl) — Starter
  `.github/ISSUE_TEMPLATE/config.yml` controlling blank issues and optional external
  support or discussion contact links.
