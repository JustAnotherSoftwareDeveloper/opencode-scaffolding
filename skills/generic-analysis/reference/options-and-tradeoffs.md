# Options And Trade-Offs Analysis

Use this lens when evaluating competing technical designs, tool or architecture choices, operational changes, migrations, feasibility questions, or resource trade-offs.

## Establish Honest Comparison Rules

1. **Always include the baseline ("keep current state").** Every proposed option must beat doing nothing (or doing a minimal tactical patch) once migration cost, learning curve, and rollout risk are counted.
2. **Filter hard constraints first.** Identify non-negotiable requirements—hard compatibility limits, OS/runtime constraints, latency/budget ceilings, compliance or security invariants, or hard deadlines. Drop options that violate hard constraints immediately and state which constraint disqualified them; do not pad the comparison with infeasible strawmen.
3. **Define 3–6 crisp, non-overlapping criteria.** Ground criteria in the stated objective (for example: operational complexity, failure recovery, migration risk, maintenance burden, latency/throughput, cost, or lock-in). Avoid vague criteria like "scalability" or "modernity" unless tied to a concrete requirement.
4. **Compare on the same evidence bar.** Do not compare Option A's marketing promises against Option B's known production warts. Surface operational downsides and hidden costs for *every* contender, including the leading choice.

## Evaluate Reversibility, Blast Radius, And Hidden Costs

Technical and operational comparisons routinely miss lifecycle costs:

- **Reversibility (one-way vs. two-way doors):** Can you roll back cleanly in minutes if an assumption proves wrong (a config flag, wrapper script, or additive endpoint), or does it lock in a schema, storage format, vendor contract, or migration path that is expensive to unwind? Prefer reversible options when uncertainty is moderate or high.
- **Total cost across phases:** Account for build/setup effort, migration and cutover risk, ongoing maintenance/upgrades, debugging complexity under failure, and opportunity cost (what else does this delay?).
- **Downstream impact:** Trace what breaks or must adapt when this option ships—callers, scripts, cron/systemd jobs, data pipelines, monitoring, documentation, and operators.

## Run A Sensitivity Check

Before recommending a winner, identify the 1–2 assumptions that actually decide the outcome:

- Ask: *"If [key assumption] is off by 2×—or fails completely—does the ranking flip?"*
- Examples:
  - "Option A wins only if the upstream API stays free for >10k requests/day; above that tier, self-hosted Option B is cheaper within 3 months."
  - "Option B wins on simplicity unless concurrent writes exceed one host; if multi-node writes become required, SQLite breaks and Option C (Postgres) becomes necessary."
- If a single unverified assumption flips the winner, highlight it in `Conclusion` and make verifying that assumption the #1 item in `Next Actions`—rather than pretending the choice is settled.

## Deliver A Clear Verdict Without Fake Math

- Avoid arbitrary 1–10 point-scoring matrices unless the user supplied explicit weights and measurable scales.
- Present each viable option's decisive strengths, decisive weaknesses, and concrete trade-offs plainly.
- State the winning option (or the exact decision threshold between two finalists), what you are explicitly giving up by choosing it, and the smallest safe next step (such as a time-boxed spike, benchmark, or formal `proposal`).
