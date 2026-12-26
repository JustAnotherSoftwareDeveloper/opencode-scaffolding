# Repository Settings, Rulesets, And Security

Harden new and existing repositories after the default branch exists, preferring modern
Repository Rulesets over legacy classic branch protection.

## Post-Create Settings (`gh repo edit`)

Toggle boolean settings off using `--<flag>=false`.

- **Baseline hygiene (solo and team default):**

```sh
gh repo edit OWNER/REPO \
  --delete-branch-on-merge \
  --allow-update-branch \
  --enable-wiki=false \
  --enable-projects=false
```

- **Merge strategy presets (apply only when requested or matching repo policy):**
  - Clean linear squash workflow: `--enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false --squash-merge-commit-message pr-title`
  - Preserve multi-commit history: keep `--enable-merge-commit` or `--enable-rebase-merge` enabled as required by the team.
- **Secret scanning flag ordering:** `--enable-secret-scanning-push-protection` fails
  unless `--enable-secret-scanning` is already enabled. Run in order (or handle HTTP
  `403`/`422` cleanly on free private repos without Secret Protection):

```sh
gh repo edit OWNER/REPO --enable-secret-scanning
gh repo edit OWNER/REPO --enable-secret-scanning-push-protection
```

- **Read back effective state:** Verify settings deterministically with:

```sh
gh repo view OWNER/REPO \
  --json nameWithOwner,visibility,defaultBranchRef,deleteBranchOnMerge,hasWikiEnabled,hasProjectsEnabled
```

## Repository Rulesets (`gh ruleset` And `gh api`)

Repository Rulesets replace classic branch protection: multiple rulesets stack (most
restrictive wins), readers can inspect active rules, rules can target `~DEFAULT_BRANCH`
or tags, and enforcement supports `active`, `evaluate` (dry-run audit mode), and
`disabled`.

- **Inspect existing rulesets (native CLI):** `gh ruleset` (`gh rs`) is read-only:
  - `gh ruleset list --repo OWNER/REPO --parents`
  - `gh ruleset view <id> --repo OWNER/REPO`
  - `gh ruleset check --default --repo OWNER/REPO`
- **Create a baseline `~DEFAULT_BRANCH` ruleset via `gh api`:** Run only **after** at
  least one commit has been pushed so the default branch exists. For solo or initial
  hardening, protect against branch deletion and force-pushes while allowing repository
  admins (`RepositoryRole` `actor_id: 5`) to bypass when needed:

```sh
gh api --method POST /repos/OWNER/REPO/rulesets --input - <<'EOF'
{
  "name": "Protect Default Branch",
  "target": "branch",
  "enforcement": "active",
  "conditions": {
    "ref_name": {
      "include": ["~DEFAULT_BRANCH"],
      "exclude": []
    }
  },
  "bypass_actors": [
    {
      "actor_id": 5,
      "actor_type": "RepositoryRole",
      "bypass_mode": "always"
    }
  ],
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" }
  ]
}
EOF
```

- **Team PR / status-check extensions:** Add `{ "type": "pull_request", "parameters": { "required_approving_review_count": 1, "dismiss_stale_reviews_on_push": true } }` and `{ "type": "required_status_checks", "parameters": { "strict_required_status_checks_policy": true, "required_status_checks": [{ "context": "ci/test" }] } }` when CI checks exist. Use `"enforcement": "evaluate"` first when rolling out strict rules on an active team repo.
- **Plan-gating behavior:** On free-tier private repositories, `POST /repos/OWNER/REPO/rulesets` can return HTTP `403` or `422`. Report the limitation clearly rather than treating it as a broken local repository.

## Secret-Leak Remediation

Adding a leaked file to `.gitignore` or deleting it in a follow-up commit does **not**
remove it from `.git` object history. If a secret is ever committed (especially if
pushed):

1. Revoke and rotate the exposed credential immediately (treat any pushed secret as
   already compromised).
2. Remove the secret from repository history using `git filter-repo` (never hand-edit
   `.git/` internals).
3. Force-push rewritten refs only with explicit authorization and notify collaborators
   to re-clone.
