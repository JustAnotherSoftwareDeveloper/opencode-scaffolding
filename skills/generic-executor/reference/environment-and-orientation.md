# Environment And Orientation

Before changing a file, editing a config, or running a state-changing command in any domain, spend 30 seconds verifying ground truth. Most execution failures in general-purpose tasks come from assuming paths, tool flags, permissions, or active state without checking.

## Pre-Flight Checklist By Domain

Check only the items that affect your task:

- **Working directory and paths:** Confirm `pwd`, target paths, symlinks, and whether relative paths resolve from repo root, `$HOME`, or a subdirectory. Never assume a target file or directory exists until checked.
- **Tools, versions, and flags:** Verify required binaries exist (`command -v <tool>`) and check implementation/version when flags diverge across platforms (for example, GNU vs. BSD `sed`/`tar`/`date`/`find`, Python 3 vs. `uv`, `rg` vs. `grep`, `jq` vs. `yq`). Load `linux-cli-conventions` when shell or utility semantics materially affect correctness.
- **Permissions and execution context:** Check current user/uid (`id`), file ownership/mode (`stat`), mount read-only status, and sandbox/network boundaries before running commands that need write access, elevated privileges, or external endpoints.
- **Declared vs. live state (for system/config work):** Check whether a target config is actively loaded by a daemon, overridden by a drop-in directory (`*.d/`), or managed by a template/generator (in which case editing the generated file directly will be overwritten).
- **Existing conventions (for repo/doc/data work):** Inspect neighboring files, schemas, Makefiles, linters, or formatting conventions so new edits match surrounding structure without introducing unrelated diffs.

## Safe Execution Habits

- **Probe read-only first:** Inspect current state (`ls`, `stat`, `git status`, `systemctl status`, `head`, `jq keys`) before mutating.
- **Use dry-run and check modes whenever available:** Prefer `rsync -n`, `tar -tf`, `patch --dry-run`, `terraform plan`, `nginx -t`, `sshd -t`, `visudo -c`, or printing target paths before executing bulk operations (`rm`, `mv`, `chmod`, `find -exec`).
- **Make writes atomic and idempotent where practical:** Write transformed files or configs to a sibling temp file, validate them, and `mv` into place rather than truncating live targets mid-command (especially never `cmd file > file`, which truncates `file` before `cmd` reads it).
- **Quote shell expansions strictly:** Always double-quote variable expansions (`"$path"`) and pass `--` before dynamic filenames/patterns (`rm -- "$f"`, `grep -- "$pat"`) so spaces, leading dashes, or glob characters cannot corrupt commands.
- **Preserve rollback safety:** When modifying an existing untracked config or non-git system file where failure could disrupt the host, note the exact prior state (or backup path if authorized) so you can restore cleanly on failure.
