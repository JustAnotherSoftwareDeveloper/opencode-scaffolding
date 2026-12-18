---
name: commit-work
description: "Use when committing scoped logical changes in a Git repository with structured multi-line commit messages (imperative subject, context when needed, and concise bulleted body) following repository conventions."
selection:
  role: owner
  tags:
    actions: [commit, stage changes, write commit message]
    inputs: [working-tree diff, repository commit convention]
    outputs: [Git commit]
    topics: [commit messages, multi-line commits, Git]
    environments: [Git repository]
    constraints: [atomic logical commits, no interactive editor, no push]
  use_when:
    - committing scoped changes in a Git repository with a structured multi-line commit message
    - splitting multiple in-scope logical changes into separate atomic commits
  not_for:
    - pushing commits, opening pull requests, or rewriting published history
    - Git inspection or staging-only operations that create no commit
class: operation
---

# Committing Changes

Stage and commit scoped logical changes in a Git repository using structured
multi-line commit messages (imperative subject, brief context when helpful, and a
concise bulleted body) that honor the repository's convention. Never push or invoke an
interactive editor.

## Scope And Preconditions

Identify from the request or delegation packet:

- **In-scope changes** — explicit paths or logical changes named by the request; default
  to the working-tree edits produced by the current task, leaving unrelated pre-existing
  modifications and untracked files untouched.
- **Message context** — optional subject, rationale, issue reference, or requested
  trailers; derive the rest from the actual staged diff.
- **Repository root** — the target Git repository and its active commit convention.

Return `BLOCKED` before staging or committing if any precondition fails:

- Target directory is not a Git repository, or has nothing in scope to commit.
- Repository is in a detached `HEAD` state, has unresolved conflicts, or has an
  in-progress merge, rebase, cherry-pick, or revert.
- Unrelated pre-existing staged changes already occupy the index and cannot be safely
  isolated without user direction.
- Staged content contains credentials, secrets, or sensitive keys.
- Required Git identity (`user.name` / `user.email`) or required commit signing is
  unavailable.

## Procedure

1. **Inspect repository state and convention.** Run `git status --short` and
   `git diff --cached --stat` to verify clean preconditions and detect any pre-existing
   staged changes. Check commit conventions in precedence order: written policy or
   configured template (`CONTRIBUTING.md`, `git config commit.template`); active tooling
   or hooks (`commitlint`, `gitlint`, `.git/hooks/commit-msg`, `.pre-commit-config.yaml`
   — inspect commitlint via `npx --no-install commitlint --print-config json` when
   installed); recent history (`git log -n 15 --no-merges -- <paths>`); then the
   Multi-Line Message Style below as default.
2. **Stage one logical change by explicit path.** Keep unrelated logical changes in
   separate atomic commits; when multiple distinct logical changes are in scope, execute
   steps 2–6 once per logical commit. Stage explicitly with `git add -- <path>...` (this
   also stages deletions and renames cleanly) rather than `git add -A` or `git add .`.
   Leave unrelated pre-existing working-tree changes unstaged and report them. If one
   file mixes in-scope and unrelated hunks, split only when a clean patch can be
   extracted from `git diff` and applied with `git apply --cached` (removing any temp
   patch file immediately); otherwise return `BLOCKED`.
3. **Review the full staged diff.** Inspect `git diff --cached` (not only `--stat`) and
   run `git diff --check`. Verify scope boundaries and confirm no accidental debug logs,
   temporary files, or secrets are staged.
4. **Draft the multi-line commit message from the staged diff.** Apply the detected
   convention and the Multi-Line Message Style below. Read
   [Message Conventions Reference](reference/message-format.md) when the repository uses
   Conventional Commits, `commitlint`/`gitlint`, or when calibrating bulleted examples.
   When `commitlint` is installed locally, validate via a quoted heredoc before
   committing (`npx --no-install commitlint <<'EOF' ... EOF`).
5. **Commit non-interactively with hooks enabled.** Pass the message via a quoted
   heredoc to `git commit -F -`. Never pass `--no-verify`, never invoke interactive
   editing (`-e`), and never `--amend` unless explicitly requested or fixing an unpushed
   commit created in this same run. If a hook rejects the commit after auto-formatting
   in-scope files, inspect the hook's edits, re-stage the affected in-scope files, and
   retry once; if a hook still fails or requires out-of-scope fixes, return `BLOCKED`.
6. **Verify the stored commit and report.** Inspect `git log -1 --stat`,
   `git log -1 --format=%B`, and `git status --short`. Confirm the stored subject, blank
   separator, wrapping (respecting the active limit and URL exceptions), and bullet
   formatting match the convention, and confirm no unintended changes remain staged.

## Multi-Line Message Style

Use this industry-standard 50/72 multi-line layout by default, adapting prefix, casing,
and line-length limits when repository policy or tooling specifies otherwise:

```text
<Imperative subject, <= 50 chars target (72 max), no trailing period>

<Optional 1-2 sentence context paragraph stating the problem in present
tense and why this change is needed, wrapped at 72 columns.>

- <Concrete change and its intent or effect, wrapped at 72 columns with
  a 2-space hanging indent>
- <Second logical change grouped by component or behavior, not filename>

<Optional Trailer: value>
```

- **Subject line:** Use imperative mood completing *"If applied, this commit will ..."*.
  Aim for 50 characters and cap at 72 unless repo tooling sets another limit. Omit
  trailing punctuation (`.`, `!`, `,`, `;`, `?`). Capitalize bare subjects; use
  lowercase after a `type(scope):` prefix except proper nouns, acronyms, and
  identifiers.
- **Blank separator:** Always place one blank line after the subject, between the
  context paragraph and the bullet list, and before any trailer block.
- **Context paragraph:** Keep to 1–2 sentences explaining *why* the change is needed
  when motivation is not already obvious from the subject and bullets. Skip it when the
  bullets alone carry the rationale; never pad commits with filler prose.
- **Bulleted body:** Default to a `- ` bullet list with a 2-space hanging indent,
  wrapped at 72 columns (URLs exempt; repo tooling limits override). Start each bullet
  with an imperative verb or `<component>: <action>` prefix, and state *what changed
  and why*—never mechanically list edited filenames or restate diff lines. Keep concise
  bullets compact (no blank lines between); separate multi-sentence bullets with blank
  lines only when readability requires it. Omit the body only for genuinely trivial
  single-purpose fixes where the subject says everything (unless repo tooling requires a
  body).
- **Trailers and attribution:** Add trailers (`Closes #123`, `BREAKING CHANGE: ...`,
  `Co-authored-by: ...`) only when requested or required by repository policy. Never add
  `Signed-off-by:` or AI-attribution trailers unless explicitly requested or mandated by
  the repository's written policy.

## Gotchas

- **Pre-existing index state:** Checking `git diff --cached --stat` before `git add`
  prevents silently bundling unrelated already-staged changes into your commit.
- **Broad staging flags:** `git add -A` and `git add .` sweep untracked temp files,
  local configs, and unrelated edits; always stage explicit paths.
- **Commit templates ignored by `-F -`:** `commit.template` is not applied to `-F -` or
  `-m`; read the template file explicitly when configured.
- **Hook mutations:** `pre-commit` hooks may reformat files and `prepare-commit-msg` or
  `commit-msg` hooks may rewrite the message; always verify `git log -1 --format=%B` and
  `git status --short` after committing.
- **Shell quoting and `npx`:** Never pass commit messages inside double-quoted `printf`
  strings (backticks, `$vars`, and quotes break them), and always pass `--no-install` to
  `npx` so missing tools fail fast instead of downloading packages.

## Self-Validation

- [ ] Preconditions checked (`git status --short`, pre-existing index, no detached
  `HEAD` or in-progress merge/rebase) and repository conventions checked in precedence
  order.
- [ ] Each logical change was staged by explicit path, full `git diff --cached` was
  reviewed for scope and secrets, and unrelated pre-existing changes were left intact.
- [ ] Stored message matches the active convention and multi-line bulleted style without
  filler prose or unauthorized trailers.
- [ ] Commit ran non-interactively with hooks enabled; any hook formatting change was
  reviewed, re-staged, and recorded.
- [ ] Final state verified via `git log -1 --stat`, `git log -1 --format=%B`, and
  `git status --short`.

## Expected Output

One verified commit per in-scope logical change.

When invoked via a `worker` task packet, emit the canonical JSON envelope conforming to
`~/.config/opencode/schemas/worker-result.schema.json` followed by `## Deliverable`:

- **`summary`:** Repository root, each commit's full hash and subject, commit scope and
  included files, hooks that ran (plus any hook-modified files), and any unrelated
  uncommitted paths left out.
- **`fileChanges`:** Empty array for a commit-only run; record any file modified by a
  hook or an in-scope hook fix with its action and reason.
- **`## Deliverable`:** One line per created commit in the exact form
  `<full-hash> <subject>`, or `None` when `status` is `BLOCKED`.

## References

- [Message Conventions Reference](reference/message-format.md) — Read for good vs. bad
  multi-line bulleted examples, Conventional Commits formatting, and `commitlint` or
  `gitlint` default overrides.
