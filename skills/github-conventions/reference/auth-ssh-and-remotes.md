# Auth, SSH Remotes, And Commit Signing

Verify GitHub CLI authentication, active account ownership, SSH transport protocol, and
local Git identity before creating remotes or pushing commits.

## Active Account And Token Precedence

- **Check auth without `--json`:** Run `gh auth status --active` to confirm the active
  GitHub account, hostname, token validity, and configured Git protocol. Do not gate
  pass/fail on `gh auth status --json` because `--json` always exits `0` even when
  credentials are broken.
- **Do not kill token refreshes:** `gh auth status` automatically refreshes expiring
  tokens unless `--no-refresh` is passed. Interrupting it mid-refresh can invalidate
  stored credentials.
- **Multi-account safety:** When multiple accounts are logged in on `github.com`, verify
  the active account matches the target owner before running `gh repo create` (which
  defaults `OWNER/` to the active user). Switch accounts explicitly via
  `gh auth switch --user <login>` or pass `OWNER/REPO` explicitly.
- **Environment precedence:** `GH_TOKEN` overrides `GITHUB_TOKEN`, which overrides
  stored `gh` credentials. For GitHub Enterprise Server hosts, `GH_ENTERPRISE_TOKEN`
  overrides `GITHUB_ENTERPRISE_TOKEN`.

## SSH-First Remote Wiring

Prefer SSH remotes (`git@github.com:OWNER/REPO.git`) over HTTPS for developer
repositories:

- **Inspect configured protocol:** Run `gh config get git_protocol` (or
  `gh config get -h github.com git_protocol`).
- **Configure SSH default when authorized:** `gh config set git_protocol ssh` ensures
  `gh repo create --source=. --remote=origin` and `gh repo clone` wire SSH URLs.
- **Normalize an HTTPS remote to SSH:** If `origin` was created as HTTPS, switch it
  directly:

```sh
git remote set-url origin "git@github.com:OWNER/REPO.git"
```

- **Verify SSH connectivity cleanly (non-interactive):** Test host authentication
  without hanging on prompts:

```sh
ssh -T -o BatchMode=yes -o ConnectTimeout=10 git@github.com
```

  GitHub exits with status `1` even on successful SSH authentication while printing
  `Hi <username>! You've successfully authenticated, but GitHub does not provide shell access.`
  Treat that greeting as authenticated; treat `Permission denied (publickey)` or a
  timeout as a real failure.

## SSH Commit Signing And Noreply Email Alignment

Modern Git supports commit signing with `Ed25519` SSH keys (`gpg.format ssh`) without
managing GPG keyrings. Avoid four recurring traps when enabling or troubleshooting it:

- **Authentication key vs. Signing key on GitHub:** Uploading an SSH public key to
  GitHub for `git push` authentication does **not** authorize it for commit signature
  verification. The key must be explicitly registered on GitHub as a **Signing** key
  (the same public key may be added twice—once as Authentication and once as Signing).
- **Required Git configuration:**

```sh
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global gpg.ssh.allowedSignersFile ~/.config/git/allowed_signers
```

- **Local `allowed_signers` syntax:** Without a valid `allowed_signers` entry,
  `git log --show-signature` reports `No principal matched` even for valid signatures.
  Include the `git` namespace explicitly:

```text
12345678+username@users.noreply.github.com namespaces="git" ssh-ed25519 AAAAC3NzaC...
```

- **ID-prefixed GitHub noreply email:** When GitHub email privacy ("Keep my email
  addresses private" / "Block command line pushes that expose my email") is enabled,
  local `git config user.email` must match the account's current ID-prefixed noreply
  address (`<ID>+<username>@users.noreply.github.com`). Legacy
  `<username>@users.noreply.github.com` or unmasked personal emails cause either
  `Unverified` badges or rejected pushes.
