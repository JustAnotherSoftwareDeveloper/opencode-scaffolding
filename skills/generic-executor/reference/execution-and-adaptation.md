# Execution And Adaptation

Task packets cannot predict every path quirk, minor filename difference, or local tool detail. Use sound engineering judgment to adapt ordinary execution mechanics while strictly preserving the task's outcome, contracts, and safety boundaries.

## Concrete Adapt Vs. Block Examples

### Valid Purpose-Preserving Adaptations (Proceed And Log In `deviations`)

- **Corrected local path or tool invocation:** Packet mentions `Makefile` target `check`, but the repo defines `test` doing the same check; or a file moved from `config/app.yml` to `config/app.yaml` with the same role. Verify intent matches, execute, and record the exact adjustment in `deviations`.
- **Minor adjacent file change:** Updating a config file requires updating one companion schema, index entry, or directly coupled unit test to keep the system valid and passing checks.
- **Safe equivalent command/implementation:** Packet suggests `sed -i` for a JSON edit, but `jq` (or a small Python script) performs the same edit safely without risking malformed JSON syntax.
- **Additional read-only discovery:** Inspecting extra files, `man` pages, `--help`, logs, or system state to confirm assumptions before acting.
- **Loading a passive reference skill:** Loading `linux-cli-conventions` or `markdown-writing-guide` when shell semantics or prose quality materially improve execution, then recording it in `skillsLoaded` and `deviations`.

### Hard Blockers (Stop And Return `status: "BLOCKED"`)

- **Outcome, contract, or verification change:** Fulfilling the task cleanly would require changing `purpose`, breaking an agreed `contracts` interface, or weakening/skipping a mandatory `verification` check.
- **Unauthorized destructive or irreversible action:** The task unexpectedly requires deleting user data, dropping a database/table, force-pushing, resetting git history, killing unrelated processes, or overwriting live production state not explicitly authorized by the packet.
- **Privilege, credential, or external boundary:** Execution requires `sudo`/root privileges, secrets/tokens not provided, or network/external-host mutations outside the packet's authorized scope.
- **Wrong operation owner:** Inspection reveals the task actually requires a specialized operation's distinct lifecycle or contract (for example, authoring a formal `proposal`, running a `plan-audit`, or maintaining a skill workspace via `skill-factory`).
- **Missing prerequisite or broken environment:** A required binary, input file, target host, or upstream artifact is absent and cannot be safely worked around within scope.
- **Ambiguous user-owned decision:** Multiple incompatible interpretations exist and choosing the wrong one would produce the wrong artifact or side effect.

## Failure Containment And Cleanup

When a multi-step command or edit fails midway:

1. **Stop compounding mutations:** Do not blindly re-run non-idempotent commands on top of half-written state.
2. **Clean up temporary artifacts:** Remove scratch files or partial temp outputs you created so you do not leave junk in the working directory or system paths.
3. **Restore or report exact state:** If you modified a file/config and cannot reach a valid verified state, either cleanly revert your partial edits (when safe) or report the exact resulting state honestly under `fileChanges` and `status: "PARTIAL"` / `"BLOCKED"`.
4. **Never hide broken state:** Never claim `COMPLETE` when a side effect succeeded partially or a post-condition check failed.
