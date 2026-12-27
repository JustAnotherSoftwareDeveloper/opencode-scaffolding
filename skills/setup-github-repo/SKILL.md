---
name: setup-github-repo
description: "Use when initializing a local Git repository and provisioning, wiring over SSH, and hardening its GitHub remote via the gh CLI (visibility, license, .gitignore, .gitattributes, repo settings, and optional rulesets)."
selection:
  role: owner
  tags:
    actions: [initialize git repository, create github repository, configure repository settings]
    inputs: [target directory, repository name, visibility, license choice]
    outputs: [initialized git repo, ssh github remote, hardened repository settings]
    topics: [git init, gh repo create, github visibility, ssh remote, repository rulesets]
    environments: [Git, GitHub, gh CLI]
    constraints: [ssh-first remote, private default, secret pre-check, no routine commits]
  use_when:
    - initializing a new or unlinked local directory as a Git repository and creating or wiring its GitHub remote via gh
    - configuring initial visibility, default license, .gitignore, .gitattributes, SSH origin, and baseline GitHub settings
  not_for:
    - staging and committing routine changes in an already-configured repository (use commit-work)
    - scaffolding language project manifests or source code (use enterprise-*-writer or android-kotlin-writer)
    - standalone README or guide overhauls without repo setup (use generic-executor with repo-docs-guide)
    - ad-hoc pull requests, releases, or repository audits (use generic-executor or generic-audit with github-conventions)
class: operation
---

# Setup GitHub Repository

Initialize a local Git repository (or prepare an existing unlinked one), apply local
hygiene, documentation, and licensing before the first commit, provision and wire an SSH
GitHub remote via `gh`, and apply baseline repository settings and optional rulesets.

## Required Loads

- `github-conventions` — required; owns visibility and plan-tier rules, SSH remote and
  signing standards, `gh repo edit` and `gh api` ruleset patterns, community health file
  paths/templates, and the default Personal Use Only license template.
- `repo-docs-guide` — conditional; load when authoring a new `README.md` or
  substantively revising or splitting repository guides (skip when preserving existing
  brownfield documentation unchanged; in canonical worker packets, use it when declared
  and loaded).
- `markdown-writing-guide` — conditional; load alongside `repo-docs-guide` when
  authoring or revising substantive prose (`markdown-writing-guide -> reference/writing-quality.md`;
  in canonical worker packets, use it when declared and loaded).

## Normalize Input

Resolve inputs from the request or delegation packet without creating separate modes:

- **Target path & entry state:** Greenfield empty directory, existing local directory
  without `.git`, or existing local `.git` repository needing a GitHub remote.
- **Remote scope:** GitHub repository (`[OWNER/]REPO`, defaulting `OWNER` to the active
  authenticated `gh` account and `REPO` to the directory basename), or **local-only**
  when the caller explicitly requests no GitHub remote.
- **Visibility:** Default to `--private` unless `--public` or `--internal` is explicitly
  requested. See `github-conventions -> reference/visibility-and-licensing.md`.
- **License:** Preserve an existing root `LICENSE` unless replacement is requested;
  otherwise default to rendering the Personal Use Only license template
  (`templates/LICENSE.personal-use.tmpl` inside `github-conventions`) using the current
  UTC year, target holder (org name if under an org, else `git config user.name`), and
  `git config user.email`. Fetch an explicit OSS license via `gh repo license view` only
  when requested.
- **Documentation scope:** Preserve an existing brownfield `README.md` unless authoring
  or updating it is requested. For private greenfield day-1 repos, author a concise,
  verified `README.md` alongside `LICENSE` with zero empty community-health stubs. For
  `--public` or general-consumption repos, split supplementary guides (`SETUP.md`,
  `INSTALL.md`, `CONTRIBUTING.md`, `docs/`) when quickstart complexity warrants and
  render applicable community health `.tmpl` scaffolds from `github-conventions` unless
  account `.github` defaults already cover them. Leave `AGENTS.md` strictly opt-in
  (create only when explicitly requested or when concrete non-obvious repo agent rules
  exist).
- **Optional hardening:** Description, homepage, `.gitignore` stack template, merge
  strategy overrides, or an explicit `~DEFAULT_BRANCH` ruleset request.

## Blocked Conditions

Return `BLOCKED:` before mutating local Git state or creating a remote when:

- `BLOCKED: Existing conflicting remote origin (<url>) — confirm whether to reuse, rename, or replace it.`
- `BLOCKED: GitHub CLI is not authenticated for target host/account — run gh auth login or gh auth switch first.`
- `BLOCKED: Potential secrets, private keys, or unintended nested .git directories detected (<paths>) — remove or exclude before initial commit.`
- `BLOCKED: Missing git user.name or user.email required to render LICENSE or author the initial commit.`
- `BLOCKED: Requested public visibility conflicts with unresolved proprietary files, missing license choice, or unconfirmed release intent.`

## Procedure

1. **Run pre-flight checks.** Export `GH_PROMPT_DISABLED=1`, `GH_PAGER=cat`, and
   `NO_COLOR=1`. Inspect target directory state, `git config user.name`,
   `git config user.email`, existing `.git` or remotes, and—when creating a GitHub
   remote—run `gh auth status --active` (never `--json` for pass/fail gating, and never
   abort mid-refresh) plus `gh config get git_protocol` following
   `github-conventions -> reference/auth-ssh-and-remotes.md`.
2. **Prepare local hygiene, repository docs, and license before staging.** Create or
   preserve root `.gitignore` (merging `gh repo gitignore view <Template>` when a stack
   is known with universal `.env*`, `*.pem`, `*.key`, OS, and build ignores),
   `.gitattributes` (`* text=auto eol=lf` plus binary rules), and `LICENSE` per
   `github-conventions -> reference/visibility-and-licensing.md`. When creating or
   revising `README.md` (and any needed supplementary guides), follow
   `repo-docs-guide -> reference/readme-storefront-and-anti-slop.md`,
   `repo-docs-guide -> reference/supplementary-guides-and-splitting.md`, and
   `markdown-writing-guide -> reference/writing-quality.md`; keep `AGENTS.md` opt-in.
   When `--public` or community health files are requested, follow
   `github-conventions -> reference/community-health-and-docs-ci.md` and render any
   needed `.tmpl` scaffolds under `.github/`. Confirm zero unresolved template markers
   remain in `LICENSE` or any rendered template, and verify every command, path, and
   relative link cited in authored docs against the local repository.
3. **Audit candidate files before the initial commit.** Inspect files to be tracked for
   `.env` files, private keys (`*.pem`, `*.key`), hardcoded tokens, large unwanted
   binaries, and nested `.git/` subdirectories (accidental gitlinks). Stop with
   `BLOCKED:` if any secret or conflicting nested `.git` is present.
4. **Initialize local Git repository and commit.** When `.git` is absent, run
   `git init -b main` (keep SHA-1 default unless `--object-format=sha256` is explicitly
   requested). If the repository has no commits yet, stage the intended bootstrap files
   by explicit path and create a clean initial commit. Stop here and run Step 7 for
   local-only requests.
5. **Provision the GitHub remote over SSH.**
   - **Local-source path (default):** Run
     `gh repo create [OWNER/]REPO --<visibility> --source=. --remote=origin --push`
     (adding `--description` / `--homepage` when supplied; never combine `--source` with
     `--add-readme`, `--gitignore`, `--license`, or `--template`).
   - **Template remote-first path (only when `--template` is requested on an empty
     target):** Run `gh repo create [OWNER/]REPO --<visibility> --template <owner/tmpl> --clone`.
   - Confirm `origin` uses SSH (`git@github.com:OWNER/REPO.git`); if `gh` wired HTTPS,
     convert it with `git remote set-url origin "git@github.com:OWNER/REPO.git"` and
     verify non-interactive SSH auth per
     `github-conventions -> reference/auth-ssh-and-remotes.md`.
6. **Apply baseline remote settings and optional rulesets.** Run `gh repo edit` with
   baseline hygiene (`--delete-branch-on-merge`, `--allow-update-branch`,
   `--enable-wiki=false`, `--enable-projects=false`, plus any requested merge strategy)
   and ordered security flags (`--enable-secret-scanning`, then
   `--enable-secret-scanning-push-protection`) per
   `github-conventions -> reference/rulesets-and-security.md`. Apply a
   `~DEFAULT_BRANCH` Repository Ruleset via `gh api POST /repos/OWNER/REPO/rulesets`
   when requested (or for public/team repos when authorized). Treat HTTP `403`/`422`
   plan-tier errors on free private repositories as non-fatal skips and record them in
   the report.
7. **Verify final state.** Run `git status -s`, `git branch -vv`, `git remote -v`, and
   (for GitHub remotes) `gh repo view --json nameWithOwner,visibility,defaultBranchRef,deleteBranchOnMerge,hasWikiEnabled,hasProjectsEnabled`
   plus `gh ruleset list` when rulesets were applied.

## Gotchas

- **`gh repo create --source` rejects template flags:** Never pass `--add-readme`,
  `--gitignore`, `--license`, or `--template` alongside `--source=.`.
- **Empty remotes fail ruleset creation:** Push at least one commit before creating
  `~DEFAULT_BRANCH` rulesets via `gh api`.
- **Free private repos gate security APIs:** Dependabot is free on private repos, but
  secret scanning, push protection, and private rulesets return `403`/`422` without paid
  plans—report cleanly rather than failing setup.
- **SSH verification exits `1` on GitHub:** `ssh -T git@github.com` prints
  `Hi <user>! You've successfully authenticated...` with exit status `1`.

## Self-Validation

- Local repository uses `main` (unless brownfield branch preserved), has `.gitignore`,
  `.gitattributes`, and rendered `LICENSE` (plus any rendered `.github/` community
  health templates) with zero placeholder markers, and passed the pre-commit secret and
  nested-`.git` check.
- Any authored or updated `README.md` or supplementary guide cites only locally verified
  commands and file paths, uses working relative links, avoids LLM-slop filler, and
  passes the repository's configured Markdown linter when one exists.
- Remote `origin` (when requested) uses SSH (`git@github.com:OWNER/REPO.git`), matches
  the requested visibility (`--private` by default), and has verified post-create
  settings with any plan-gated skips clearly reported.

## Expected Output

Return a concise summary (or canonical `schemas/worker-result.schema.json` envelope +
`## Deliverable` when invoked in `worker`) listing repository path, default branch,
license applied, docs authored or preserved (including any rendered `.github/`
templates), remote SSH URL and visibility, `gh repo edit` / ruleset settings applied or
plan-skipped, and verification command outputs.
