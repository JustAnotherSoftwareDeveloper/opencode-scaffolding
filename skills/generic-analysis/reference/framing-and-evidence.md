# Framing And Evidence

Most weak analyses fail before reasoning even starts: they accept a leading question, blur observations with guesses, or defend the first plausible hypothesis instead of trying to break it.

## Frame A Testable Question

Strip embedded solutions and vague goals out of the request until the question can be answered with evidence:

- **Leading (fix this):** "Why should we switch from cron to systemd timers?"
- **Testable:** "For our 12 nightly backup jobs on Debian 12, does migrating from cron to systemd timers reduce missed-run failures and operational overhead enough to justify migration risk?"

Define four framing elements before gathering evidence:

- **Target question or decision:** What exact answer or choice does the reader need?
- **Decision criterion:** What threshold, constraint, or outcome separates a good answer from a bad one?
- **Boundaries and baseline:** What system, environment, timeframe, or current state is in scope—and what is explicitly excluded?
- **Materiality test:** What facts could actually change the conclusion? Ignore interesting side details that cannot alter the verdict.

## Epistemic Evidence Tiers

Label evidence cleanly so readers can separate verified reality from reasoning:

- **Observed (strongest):** Directly inspected in this session—an exact file path and line range, a command and its observed output/exit code, a log excerpt with timestamp, a config value, or a reproducible measurement.
- **Reported (primary/secondary):** Stated in a supplied document, upstream manual, incident report, or external research bundle (cite the exact source and note whether it was independently verified).
- **Inferred:** A causal link, extrapolation, or interpretation connecting observed/reported facts. State the chain of reasoning explicitly so a reader can challenge a step.
- **Assumed:** An unverified premise required to move forward (e.g., "assuming peak traffic stays under 2× current volume"). Keep assumptions visible and testable.
- **Unknown:** A material fact not available in supplied inputs or accessible environments. Name it plainly instead of papering over it with confident prose.

## Active Disconfirmation (Steelmanning)

Before locking in a conclusion, run a deliberate disconfirmation check:

1. **State the strongest competing hypothesis or option** in its best form, not as a strawman.
2. **Ask what evidence would be present if the competitor were right**—then check whether you actually looked for that evidence.
3. **Check base rates and boundary conditions:** Does your explanation still hold under peak load, cold start, partial failure, different permissions, or non-ASCII/empty inputs?
4. **Name the flip condition:** Write one concrete sentence stating what observation or measurement would weaken or reverse your conclusion.

## Calibrated Confidence Levels

Tie confidence to evidence quality and surviving alternatives rather than gut feel:

- **High:** Multiple direct or primary observations support the conclusion, the mechanism is verified (or reproducible), and credible alternative explanations are ruled out by evidence.
- **Moderate:** Available evidence clearly favors the conclusion, but one or more material assumptions remain untested or direct verification was only partial (e.g., log evidence without reproduction).
- **Low:** Evidence is sparse, indirect, conflicting, stale, or relies on unverified assumptions. Pair low confidence with a reversible next step or targeted diagnostic measurement rather than an irreversible commitment.

## Common Analytical Traps

- **Solution-first framing:** Evaluating only how to implement a requested tool/change without checking whether the underlying problem actually exists or has a simpler fix.
- **Correlation as causation:** Treating "deploy happened at 14:00 and errors started at 14:05" as proof without inspecting logs, diffs, or resource metrics for the actual mechanism.
- **Missing baseline:** Saying something is "slow", "risky", or "expensive" without stating the current measured state or status-quo cost.
- **False precision:** Inventing numeric scores or weighted matrices (e.g., "Option A scores 8.4/10") when the weights and inputs are subjective guesses. Prefer explicit qualitative criteria and concrete measured ranges.
