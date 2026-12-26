# Pull Requests, Releases, Secrets, And Actions

Conventions for non-interactive `gh` operations beyond initial repository setup, usable
with `generic-executor` or `generic-audit`.

## Non-Interactive Environment Baseline

Prefix automated `gh` commands (or export in the shell) with:

```sh
export GH_PROMPT_DISABLED=1
export GH_PAGER=cat
export NO_COLOR=1
export GH_NO_UPDATE_NOTIFIER=1
```

Use `--json <fields>` paired with `--jq <expr>` for deterministic machine-readable reads
(except `gh auth status`, where `--json` masks non-zero exit codes).

## Pull Requests (`gh pr`)

- **Avoid interactive prompts:** Push the feature branch first
  (`git push -u origin <branch>`), then pass `--title` and `--body` / `--body-file` (or
  `--fill`) plus `--base` and `--head` explicitly when ambiguous.
- **`--dry-run` side-effect trap:** `gh pr create --dry-run` skips creating the PR on
  GitHub, **but may still push local git commits** if the branch is unpushed. Never
  assume `--dry-run` is completely network-read-only on an unpushed branch.
- **`--attach` partial failure behavior:** If some attachments upload and others fail,
  `gh pr create` still creates the PR and prints its URL on stdout while exiting
  non-zero. Check stdout before retrying to avoid duplicate PRs.
- **Organization `--head` limitation:** `--head <user>:<branch>` targets a user fork;
  passing an organization as `<user>` is not supported by `gh pr create`.

## Releases (`gh release`)

- **Safer non-interactive release creation:** Supply `--title` and `--notes` /
  `--notes-file` / `--generate-notes` explicitly:

```sh
gh release create v1.2.3 \
  --verify-tag \
  --fail-on-no-commits \
  --generate-notes \
  ./dist/*.tar.gz
```

  `--verify-tag` aborts if the git tag does not already exist on the remote (preventing
  accidental tagging of `HEAD`), and `--fail-on-no-commits` prevents duplicate releases
  when no new commits exist since the previous release.
- **Immutable Releases caveat:** When repository release immutability is enabled,
  published release tags and assets cannot be modified or deleted. Uploading assets via
  `gh release create` executes separate non-atomic API requests (create draft -> upload
  assets -> publish); prefer `--draft` for multi-asset CI pipelines and publish only
  after verifying every asset upload succeeded.

## Secrets And Variables (`gh secret` / `gh variable`)

- **Pass secret values via stdin, not argv:** Omit `--body` so `gh secret set` reads from
  standard input (or use `-f -` for dotenv streams). Passing secret values via
  `--body "$SECRET"` exposes them in local process tables (`ps`):

```sh
printf '%s' "$API_KEY" | gh secret set API_KEY --repo OWNER/REPO
gh secret set -f - --repo OWNER/REPO < secrets.env
```

- **Scope explicitly:** Use `--env <name>` for deployment environment secrets,
  `--app dependabot` when targeting Dependabot, and `--org <org> --visibility selected --repos ...`
  instead of `--visibility all` for organization secrets.

## GitHub Actions Workflow Hygiene

- **Least-privilege `GITHUB_TOKEN`:** Declare an explicit top-level or job-level
  `permissions:` block granting only the scopes required (for example,
  `contents: read` by default, elevating `contents: write` or `pull-requests: write`
  only on the single job that needs it).
- **Immutable action pinning:** Pin third-party GitHub Actions to full 40-character
  commit SHAs with a trailing version comment rather than mutable tags (`@v4`):

```yaml
- uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
```

- **Prefer ephemeral `GITHUB_TOKEN` over PATs:** Use fine-grained PATs only when
  cross-repository access or triggering downstream workflows requires it.
