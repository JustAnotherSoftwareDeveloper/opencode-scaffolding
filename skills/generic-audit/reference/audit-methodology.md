# Audit Methodology

An audit is not an open-ended brainstorm—it is a bounded, repeatable verification of a concrete target against stated criteria. Every claim in an audit report must survive independent re-checking by another engineer.

## Criteria-First Auditing

Anchor every check in an explicit benchmark before inspecting:

- **Primary criteria (binding):** Supplied specifications, security or operational policies, SLAs, schema contracts, acceptance criteria, compliance checklists, or explicit user requirements. Violations of binding criteria are **Findings**.
- **Baseline invariants (when no formal spec exists):** Concrete, widely agreed engineering or operational invariants—correctness, least-privilege permissions, input/path safety, error propagation, idempotency, backup/recovery integrity, config-vs-runtime parity, and absence of broken links/syntax. State the chosen baseline explicitly in `Scope And Criteria` so the reader knows exactly what standard was applied.
- **Advisory preferences (non-blocking):** Style or ergonomic improvements that do not violate a requirement or create operational risk belong at `Informational` severity—never inflate them into blocking findings.

## Read-Only Discipline

An audit must leave the audited system, repository, or artifact byte-for-byte unchanged:

- Use read-only commands and dry-run/check flags (`--check`, `--dry-run`, `nginx -T`, `sshd -T`, `systemd-analyze verify`, `stat`, `ls -la`, `diff`, `sha256sum`, `git status`, `jq`, read-only SQL `SELECT`/`EXPLAIN`).
- Avoid commands that silently mutate state (package installs, formatter auto-fixes, cache rebuilds inside the target tree, service reloads, or writes to target directories).
- Never "helpfully" fix a typo or broken config you discover during the audit—document it as a finding so the target snapshot stays intact and remediation stays reviewable.

## Exhaustive Vs. Sampled Inspection

Be explicit about what you actually checked:

- **Exhaustive:** Every file, unit, host, rule, or record in scope was inspected directly.
- **Sampled:** A subset was inspected due to size or time bounds—state the exact sampling method, sample size vs. total population, and why the sample was chosen (e.g., "inspected all 6 production systemd units and 2 of 14 staging units").
- **Unchecked / blocked:** Items you could not access due to missing permissions, unreachable hosts, encrypted/redacted secrets, or runtime-only state. Never extrapolate "no issues found" across unchecked surfaces.

## Reproducibility Standard

Every confirmed finding must include enough concrete evidence that another person can verify it in seconds:

- **Files/configs/code:** Exact relative path, line range or key path, and the exact offending value or snippet.
- **Linux/system/CLI targets:** Exact read-only command run, observed exit code, and decisive stdout/stderr excerpt (plus host/user context when relevant).
- **Data/logs/outputs:** Exact source path, filter/query used, observed counts or representative record (redacting secrets/PII).

## Separate Findings, Risks, And Blind Spots

- **Confirmed Finding:** Verified deviation from a binding criterion or concrete broken invariant with direct observed evidence.
- **Risk / Observation:** Real fragility or ambiguity without a directly observed violation yet (for example, an untested fallback path or missing alert). Mark it explicitly as a risk/observation rather than a proven defect.
- **Verification Limit / Blind Spot:** Something the audit could not verify (e.g., live failover behavior, credentials held in another environment, runtime load under peak traffic).

## Audit Anti-Patterns To Avoid

- **Rubber-stamping:** Declaring `PASS` after skimming headings or checking only the happy path. Always test negative cases, edge permissions, error handling, and declared-vs-active config parity.
- **Finding inflation:** Labeling cosmetic nits or personal preferences as `High`/`Medium` findings, which buries genuine defects.
- **Silent remediation:** Editing the target mid-audit, which invalidates the audit trail and masks how the defect reached the target.
- **Hiding blind spots:** Omitting failed commands, permission denials, or skipped checks from `Coverage And Verification Limits`.
