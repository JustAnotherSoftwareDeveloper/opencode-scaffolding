# Verification Patterns

Never rubber-stamp a task as "verified by reading" when an objective post-condition check can run. Always run every check declared in `verification`, plus the concrete domain checks below whenever they apply.

## Post-Condition Playbooks By Task Domain

### Linux, Shell, And System Operations

- **Exit codes and output:** Verify command exit status (`0` or expected code) and inspect both stdout and stderr—some tools print fatal warnings to stderr while exiting `0`.
- **Live post-condition probe:** Verify the actual resulting system state, not just that a setup command returned `0`—for example, `stat` for permissions/ownership/symlinks, `ls`/`find` for created or moved files, `systemctl is-active` / `systemctl status` for services, `ss -tlnp` for listening sockets, or `crontab -l` / `systemctl list-timers` for schedules.
- **Idempotency check (when safe):** For provisioning, symlink, or config-sync scripts, confirm a second run succeeds cleanly without duplicating entries or failing on already-present targets.
- **Shell script safety:** Run `bash -n <script>` (or `sh -n`) for syntax checks and `shellcheck <script>` when installed.

### Configuration And Structured Data

- **Parse and schema validation:** Validate JSON (`jq empty` or `python3 -m json.tool`), YAML (`python3 -c 'import yaml...'`), TOML (`tomllib`), INI, XML, or CSV structure after editing—never leave broken syntax behind.
- **Native service config validators:** Run the owning tool's built-in check when available (`nginx -t`, `sshd -t`, `systemd-analyze verify`, `apachectl configtest`, `haproxy -c`, `docker compose config`, `visudo -cf`).
- **Data transformation integrity:** Verify row/record counts, expected headers/keys, sample transformed rows, non-empty output, encoding, and absence of unintended nulls or truncation. Compare before/after diffs (`diff -u`, checksums, or summary stats).

### Code, Scripts, And Builds

- **Compile, typecheck, and lint:** Run the repository's native build, typecheck, and linter scoped to touched files.
- **Targeted + regression tests:** Run tests covering the changed behavior *and* directly adjacent modules/contracts to catch unintended breakage.
- **Working-tree hygiene:** Check `git status` and `git diff` (in git repos) to verify no stray temporary files, debug logs, or unintended edits remain.

### Documentation, Runbooks, And Text Artifacts

- **Contract and link checks:** Verify required headings, frontmatter, file paths, and internal links resolve accurately.
- **Command accuracy:** Verify any commands, paths, or flags cited in updated docs match actual files or tool `--help` output.
- **Diff review:** Re-read the final diff against every requirement in `purpose`, `details`, and `expectedOutput`.

## In-Scope Failure Recovery Loop

When a verification check fails after your change:

1. **Read the exact error and diagnose root cause**—do not guess or apply random patches.
2. **Fix the underlying defect within scope** (never silence a failure by deleting assertions, loosening schemas, or swallowing non-zero exit codes).
3. **Re-run the full verification set** on the final state (a check run before your last edit is stale and invalid).
4. **Know when to stop:** If 2–3 focused fix attempts reveal a deeper out-of-scope defect, missing dependency, or conflicting requirement, stop thrashing and return honest `PARTIAL` or `BLOCKED` status with exact diagnostic evidence.

## Accurate Status Reporting

- **`COMPLETE`:** Deliverable matches `expectedOutput`, all applicable verification checks ran against the final state and passed, and `blocker` / `unblockCondition` are `null`.
- **`PARTIAL`:** Substantive deliverable produced, but a non-critical check could not run (for example, an optional tool not installed in this environment) or a bounded non-critical gap remains—clearly documented in `verification` and `deviations`.
- **`BLOCKED`:** Required input, prerequisite, safety boundary, or critical verification failure prevented completing the bounded outcome—set `blocker` and `unblockCondition` to concrete non-empty strings and `## Deliverable` to `None`.
