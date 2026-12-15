# Risk And Failure Modes Analysis

Use this lens for pre-mortems, rollout readiness checks, architecture or operational risk assessments, reliability planning, and security/trust-boundary analysis.

## Enumerate Concrete Failure Paths

Generic risks ("there could be bugs", "network might fail") are useless. Frame every risk as a concrete scenario: **trigger/cause -> failure mechanism -> observable impact**.

- **Vague:** "Risk of data loss during migration."
- **Concrete:** "If the export script is interrupted mid-batch without atomic temp-file rename, the target CSV is left truncated, and the downstream loader overwrites yesterday's table with partial rows silently."

Scan systematically across five failure surfaces relevant to the domain:

- **Input & boundary failures:** Malformed inputs, empty sets, encoding/whitespace/quoting bugs, oversized payloads, partial files, or schema drift.
- **Dependency & environment failures:** Upstream timeouts, DNS/network partitions, disk/inode exhaustion, expired credentials/certs, permission mismatches, missing binaries, or version skew.
- **Concurrency & state failures:** Overlapping runs (cron/jobs), race conditions, partial writes, non-idempotent retries, stale caches, or split-brain state.
- **Security & trust-boundary failures:** Untrusted input crossing into shell/SQL/path execution, overly broad privileges or secrets exposure, symlink/path traversal, unauthenticated local or network listeners, or supply-chain/package integrity gaps.
- **Human & operational failures:** Unsafe defaults, missing dry-run/confirmation on destructive commands, silent errors swallowed by scripts, unclear rollback steps, or undocumented manual prerequisites.

## Prioritize By Real Exposure (Including Detectability)

Three dimensions determine whether a failure mode actually matters:

- **Severity / blast radius:** What breaks, how many users/systems/datasets are affected, and is the damage reversible or permanent (e.g., silent data corruption vs. a clean crash)?
- **Plausibility / likelihood:** How often do the triggering conditions occur in real operation?
- **Detectability (often overlooked):** Does it fail loudly and immediately, or fail *silently* and corrupt downstream state for days before anyone notices? Silent failures deserve higher priority than loud, fast-failing ones of equal severity.

Call out **single points of failure** and **correlated failures** (where a backup or fallback depends on the same host, credential, network, or disk as the primary).

## Match Controls To Failure Mechanisms

For each material risk, propose concrete, proportionate controls across the right layer:

- **Preventive (preferred for high-severity/irreversible risks):** Eliminate the failure path by design (atomic write-and-rename, strict quoting/parameterization, lockfiles against overlapping runs, least-privilege permissions, schema validation before mutation).
- **Detective (essential for silent failures):** Make failures surface quickly and unambiguously (checksums/row-count assertions, non-zero exit propagation, dead-man's-switch alerts on missed jobs, structured logs).
- **Corrective / recovery:** Bound damage and speed recovery (tested backups/snapshots, idempotent replay, automated rollback, circuit breakers, rate limits).

Always state **residual risk**—what remains unmitigated after applying the proposed controls and whether that remaining exposure is acceptable for the stated scope.
