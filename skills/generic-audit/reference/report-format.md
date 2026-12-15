# Audit Report Format

Publish every generic audit report to one new UTF-8 Markdown file at:

`<repo-root>/.audit/<unix-epoch-milliseconds>-<summary-slug>.md`

(If no git repository root exists, write to `$CWD/.audit/<unix-epoch-milliseconds>-<summary-slug>.md`.)

## Path And Naming Rules

- Create `.audit/` at the repository root if it does not exist.
- Use current Unix epoch milliseconds and a concise lowercase kebab-case slug derived from the audit subject (for example, `.audit/1765805123456-nginx-tls-config-audit.md`).
- Never overwrite an existing `.audit/` report; generate a fresh timestamp if a collision occurs.
- Never place the audit report inside `.analysis/` or inside the audited target directory.

## Required Report Structure

Use stable finding IDs (`AUD-001`, `AUD-002`, ...) ordered from highest severity to lowest so follow-up remediation tasks can reference them cleanly.

```markdown
# Audit Report: <Target Subject>

## Executive Disposition
- **Disposition:** `PASS` | `PASS WITH FINDINGS` | `FAIL` | `INCOMPLETE`
- **Audited Target:** Exact paths, service/host identifier, and version/commit/timestamp snapshot.
- **Audit Date (UTC):** Observed timestamp (or `unavailable`).
- **Summary:** 2–4 sentences stating the verdict, highest-severity issues (if any), and any material coverage limit.
- **Finding Counts:** Critical: N | High: N | Medium: N | Low: N | Informational: N

## Scope And Criteria
- **In Scope:** Exact artifacts, configs, hosts, commands, or subsystems inspected.
- **Out Of Scope:** Explicit exclusions.
- **Audit Criteria:** Binding specs, policies, contracts, or stated engineering baselines checked.
- **Inspection Mode:** `Exhaustive` or `Sampled` (with exact sample details).

## Findings
(Order from highest severity to lowest. If zero findings exist, state "No findings observed within inspected scope.")

### AUD-001 — <Concise Finding Title>
- **Severity:** `Critical` | `High` | `Medium` | `Low` | `Informational`
- **Status:** `Confirmed Finding` | `Risk / Observation`
- **Criterion Violated:** Exact requirement, policy, or invariant.
- **Location:** Exact file path + lines, config key, host/service, or artifact identifier.
- **Evidence:** Exact command/output, observed value, or quoted excerpt proving the issue.
- **Impact:** Concrete operational, security, data, or correctness consequence.
- **Recommended Remediation:** Bounded, actionable fix direction (without executing it here).

## Coverage And Verification Limits
- **Checks Executed:** Concise list of read-only checks/commands/validators run and their observed outcomes.
- **Unchecked Areas / Blind Spots:** Inaccessible paths, runtime-only states, missing permissions, or skipped items and what conclusions they limit.
- **Read-Only Confirmation:** Confirm no audited files or system state were modified.
```

## Worked Example (High-Signal Vs. Vague Finding)

**Vague (avoid):**

```markdown
### AUD-001 — Backup script might lose data
- **Severity:** High
- **Evidence:** The backup script looks fragile and has no error handling.
- **Recommended Remediation:** Add better error handling and test it.
```

**Reproducible and actionable (preferred):**

```markdown
### AUD-001 — Nightly Backup Pipeline Masks `pg_dump` Failure And Overwrites Latest Snapshot
- **Severity:** `High`
- **Status:** `Confirmed Finding`
- **Criterion Violated:** Operational baseline — failed backups must exit non-zero and preserve the prior valid snapshot.
- **Location:** `/usr/local/bin/nightly-backup.sh` lines 14–19.
- **Evidence:** Script runs `set -e` without `set -o pipefail` (line 3) and pipes `pg_dump appdb | gzip > "$BACKUP_DIR/latest.sql.gz"` directly onto the live target file (line 17). Because `gzip` exits `0` on empty stdin when `pg_dump` fails, the script exits `0` and leaves a 20-byte empty `.gz` file over yesterday's valid backup.
- **Impact:** Any database connection or privilege error silently destroys the latest on-host backup while reporting job success to `systemd`.
- **Recommended Remediation:** Enable `set -euo pipefail`, write to a temp file in `"$BACKUP_DIR"`, verify `gzip -t` and non-empty size, and atomically `mv` into place only on success.
```
