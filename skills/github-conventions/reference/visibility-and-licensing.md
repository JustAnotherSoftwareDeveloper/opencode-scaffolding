# Visibility, Licensing, And Local Hygiene

Choose repository visibility, license terms, and ignore/attribute baselines before
creating the first commit or provisioning a remote.

## Visibility Decision Rules

Always pass `--private`, `--public`, or `--internal` explicitly to `gh repo create`
rather than relying on account or organization defaults.

- **Private (`--private`, default):** Use for new work unless public release is
  explicitly requested—prototypes, personal configs, internal tools, client work, or
  repositories with undecided licensing. Private visibility does **not** make committed
  secrets safe (leaked tokens, over-privileged collaborators, and third-party apps still
  access private repos).
- **Public (`--public`):** Use only when the repository is intentionally meant for
  open-source distribution, public documentation, or portfolio sharing. Before pushing
  publicly, confirm zero secrets, private emails, internal hostnames, or proprietary
  assets exist in working files or commit history, and confirm an intentional `LICENSE`
  file is committed.
- **Internal (`--internal`):** Available only inside GitHub Enterprise Cloud
  organizations; fails on personal accounts and standard organizations.

## Plan-Tier Feature Boundaries

GitHub feature availability depends on both visibility and billing tier:

- **Dependabot alerts and security/version updates:** Free on both public and private
  repositories across all GitHub plans.
- **Secret scanning and push protection:** Free on public repositories across all plans.
  Repo-level enforcement on private or internal repositories requires paid GitHub Secret
  Protection / GitHub Advanced Security licensing.
- **Repository Rulesets:** Free on public repositories. Private and internal repository
  rulesets require paid tiers (Pro, Team, or Enterprise; organization-wide rulesets
  require Team or Enterprise).

When automating security or ruleset setup on private repositories, treat HTTP `403` or
`422` plan-gating errors as non-fatal skips and report them clearly.

## Visibility-Change Hazards

Treat public exposure as effectively irreversible: public pushes are rapidly indexed,
scraped, and mirrored. Changing visibility later with `gh repo edit --visibility`
requires `--accept-visibility-change-consequences` and can:

- detach public forks from the repository network,
- drop stars and watchers,
- disable push rulesets, and
- expose prior GitHub Actions history and logs when switching private to public.

## License Selection And Template Rendering

Preserve an existing `LICENSE` file unless replacement is explicitly requested. For
repositories without a `LICENSE`:

- **Default (no OSS license specified):** Render
  `templates/LICENSE.personal-use.tmpl` into root `LICENSE`, replacing:
  - the year slot with the current four-digit UTC year,
  - the holder slot with the target GitHub organization name (when creating under an
    org) or `git config user.name` (when creating under a personal account), and
  - the contact email slot with `git config user.email` (or an explicitly supplied
    contact email).
  Verify no template markers remain in the rendered `LICENSE`. If the holder name or
  contact email cannot be resolved from git config or the request, block rather than
  writing placeholder text.
- **Explicit open-source license requested (for example, `mit`, `apache-2.0`,
  `gpl-3.0`):** Fetch the canonical text locally with `gh repo license view <spdx>` (or
  inspect available keys via `gh repo license list`) and commit it before running
  `gh repo create --source=.`.

## `.gitignore`, `.gitattributes`, And Local Init Baseline

Create hygiene files before the initial `git add`:

- **Branch and object format:** Initialize with `git init -b main`. Keep the default
  SHA-1 object format unless SHA-256 (`--object-format=sha256` /
  `gh repo create --hash-algorithm sha256`) is explicitly requested; the hash algorithm
  cannot be changed after creation and must match between local and remote when using
  `--source`.
- **`.gitignore`:** Start from a language template (`gh repo gitignore view <Template>`,
  discoverable via `gh repo gitignore list`) and ensure universal rules block `.env`,
  `.env.*`, `*.pem`, `*.key`, OS metadata (`.DS_Store`, `Thumbs.db`), editor swap files,
  and dependency/build outputs.
- **`.gitattributes`:** Normalize line endings across platforms and protect binary
  assets:

```gitattributes
* text=auto eol=lf
*.png binary
*.jpg binary
*.pdf binary
```

- **Nested `.git` check:** Before staging, verify no subdirectory contains an unintended
  `.git/` directory, which causes Git to record a broken gitlink (`160000`) instead of
  tracking files.
