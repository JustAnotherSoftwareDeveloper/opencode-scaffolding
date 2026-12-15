# Root Cause And Systems Analysis

Use this lens for incidents, service or CLI failures, intermittent bugs, performance degradation, unexpected data outcomes, and multi-component interactions across software, Linux/OS environments, or operational workflows.

## Reconstruct The Failure Before Explaining It

Never jump straight to a favorite theory from a single error message. Establish the facts first:

1. **Define expected vs. observed behavior:** Record the exact failure signature (error text, exit code, wrong output, latency percentile, stuck process, or missing artifact) alongside what healthy behavior looks like.
2. **Build a concrete timeline:** Order relevant events chronologically with timestamps—config/package/code changes, cron/timer fires, traffic spikes, disk/memory pressure, restarts, and first symptom appearance. Note timezone mismatches and clock skew when correlating logs across systems.
3. **Bound the blast radius:** Determine what *is* affected and what *is not* (which hosts, users, inputs, tenants, endpoints, or environments fail vs. succeed). The boundary between failing and healthy cases is often the fastest clue.

## Separate Four Distinct Causal Layers

Vague postmortems lump everything under "root cause." Separate these layers explicitly:

- **Symptom:** The visible failure noticed by users or monitors (e.g., HTTP 502s, backup script exiting 1, job timing out).
- **Trigger:** The immediate event that tipped the system into failure (e.g., log volume crossing 10 GB, a certificate expiring, an upstream timeout).
- **Proximate mechanism:** The exact technical or procedural step that broke (e.g., `/var` hit 100% inodes, causing SQLite lock writes to fail with `ENOSPC`; or an unquoted shell variable split a filename containing spaces).
- **Enabling conditions (systemic root causes):** Why the trigger could cause that failure undetected (e.g., no log rotation on custom worker logs, missing disk-space alert, or `set -e` absent so an earlier mount failure proceeded silently).

## Test Causal Claims With Counterfactuals

A plausible story is not a proven root cause. Test every candidate cause against three checks:

- **Timing check:** Did the cause exist *before* the first observed symptom?
- **Mechanism check:** Can you trace an unbroken chain from the cause to the exact observed error/metric?
- **Counterfactual check:** If you remove or change *only* this factor, does the failure stop—or would it still happen via another path? If you can reproduce the failure in isolation (or observe its exact signature in logs/metrics), mark it verified; otherwise mark it as a leading hypothesis and specify the diagnostic command or experiment that confirms it.

## Performance And Systems Bottlenecks

When diagnosing slowness, resource exhaustion, or cascading failures across coupled components:

- **Measure before theorizing:** Separate latency, throughput, error rate, and saturation (CPU, memory/swap, disk I/O & inodes, file descriptors, network sockets, lock contention, queue depth). Look at tail percentiles (p95/p99) as well as medians.
- **Find the actual constraint:** Determine whether work is blocked on CPU compute, synchronous I/O, lock/mutex serialization, upstream rate limits, connection-pool exhaustion, or retry storms.
- **Trace feedback loops and second-order effects:** Watch for amplifying loops—retries multiplying load on an already-degraded dependency, slow consumers filling bounded queues and stalling producers, OOM kills causing cold-cache thundering herds, or cron jobs overlapping when one run exceeds its interval.
- **Distinguish steady-state from transition failures:** Many systems survive steady load but break during startup, failover, backfill, rotation, or deployment spikes.

## Form Corrective Actions That Match The Layer

Tie each recommended action to a validated causal layer:

- **Immediate containment (reversible):** Stop ongoing damage or restore service safely.
- **Mechanism fix:** Eliminate the broken behavior or guard the fragile invariant.
- **Systemic prevention / detection:** Fix the enabling condition (alerting before saturation, bounded retries/timeouts, atomic writes, idempotency, automated rotation, or regression checks) so the class of failure cannot recur silently.
