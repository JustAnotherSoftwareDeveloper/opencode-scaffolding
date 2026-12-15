# Artifact And Data Inspection

Use this lens when analyzing concrete artifacts—configuration files, logs, datasets, CSVs/JSON/SQL outputs, operational runbooks, specifications, policies, architecture documents, CLI outputs, or source code—to diagnose defects, gaps, drift, or fitness for purpose.

## Establish Provenance And Completeness First

Before judging what an artifact says, verify what you are actually looking at:

- **Identity and freshness:** Confirm the exact path, version/commit/timestamp, generating command or tool, and whether it represents live state, a snapshot, a template, or a stale copy.
- **Active vs. effective configuration:** In Linux/infra/app stacks, a file on disk is not always what is running. Check include chains, drop-in override directories (e.g., `/etc/systemd/system/*.d/`, `conf.d/`), environment variable overrides, and whether a service was reloaded after the last edit.
- **Completeness:** Check for truncated logs, sampled outputs, hidden pagination, ignored files, or missing companion artifacts before drawing global conclusions ("none found" only means "none found in what was inspected").

## Systematic Inspection Dimensions

Apply the checks that fit the artifact class:

- **Internal consistency and invariants:** Do declared counts, schemas, references, paths, IDs, or dependencies match actual content? Are there contradictory rules, unreachable branches, duplicate keys (where last-one-wins silently), or dead references?
- **Cross-artifact consistency:** Compare the artifact against its upstream specification, companion configs, runtime environment, or consumer expectations (e.g., nginx upstream port vs. systemd unit listen port; docs vs. actual CLI flags; producer schema vs. consumer parser).
- **Requirements and gap mapping:** When comparing current state vs. target requirements, list each requirement explicitly as **Met**, **Partially Met**, **Missing**, or **Conflicting**, citing the exact evidence location for each. Separate ambiguous requirements (requiring clarification) from verified gaps.
- **Data quality and lineage:** For datasets, logs, or extracts, inspect:
  - *Completeness:* Nulls, dropped records, truncated fields, missing time windows.
  - *Type & format integrity:* Silent type coercion, mixed date/timezone formats, encoding/delimiter errors, malformed escape sequences.
  - *Uniqueness & referential integrity:* Unexpected duplicates, orphaned foreign keys, broken joins.
  - *Representativeness & skew:* Whether the inspected sample actually reflects production distributions or edge cases.

## Separate Confirmed Defects From Patterns And Unknowns

In your findings, never blur proof with suspicion:

- **Confirmed defect / mismatch:** Directly observed contradiction, broken invariant, syntax/schema error, or reproducible failure (cite exact file/line, key path, row/record, or command output).
- **Risk / smell:** A fragile pattern that currently works but is likely to break under load, edge inputs, or future edits (explain the concrete failure condition).
- **Coverage limit:** Files, hosts, time windows, or runtime state you could not inspect—and what conclusions remain unverified because of that gap.

*(Note: If the user explicitly asked for a formal read-only audit or conformance report with severity ratings and a pass/fail disposition under `.audit/`, route that request to `generic-audit` instead of using this exploratory analysis lens.)*
