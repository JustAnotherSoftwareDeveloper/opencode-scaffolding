# Evidence Synthesis

Synthesize inspected evidence into a clear, decision-useful descriptive answer without crossing into option selection, recommendations, or proposal authoring.

## Organize Around The Question

Structure `answer.md` around the user's sub-questions and conceptual dimensions, never as a chronological diary of what you searched first.

- Lead with the direct answer to the normalized question.
- Group supporting findings by sub-question or topic so a reader can verify each point quickly.
- Put version, platform, and scope qualifications right next to the finding they bound—never hide critical caveats only in a closing footnote.

## Claim-To-Passage Traceability

Every material statement in `answer.md` must trace to an entry in `claims.md` (via stable claim IDs like `[C1]`, `[C2]`), and every source-backed claim in `claims.md` must point to one or more source IDs in `sources.md` (`S1`, `S2`) with the exact inspected section or passage location.

Separate four epistemically distinct categories explicitly:

- **Source-reported fact:** Directly stated in an inspected passage (cite claim ID + source ID + location).
- **Researcher synthesis / inference:** A connection, comparison, or implication drawn across multiple inspected sources. Label it explicitly as interpretation and cite the underlying claims/sources so a reader can check the reasoning.
- **Disagreement / qualification:** Places where credible sources conflict or where behavior depends on version, OS, flags, or workload. Preserve the tension explicitly.
- **Unknown / evidence gap:** Material parts of the question that could not be verified from accessible sources. State what was searched, why it remained unresolved (e.g., undocumented behavior, paywalled spec, conflicting accounts, no public benchmark), and what local check or experiment would settle it.

## Preserve The Descriptive Boundary

Research establishes **what is documented, observed, or disputed** in external evidence—not what the user should choose.

- **In scope (descriptive):** "Library A supports streaming responses in v3.2+ (`[C1]`), requires Node 20+ (`[C2]`), and has an open issue for backpressure drops under high concurrency (`[C3]`). Library B buffers full responses in memory (`[C4]`)."
- **Out of scope (evaluative/prescriptive):** "Therefore, adopt Library A and migrate away from Library B in Q2."

If the caller asks for trade-off scoring, root-cause diagnosis, or a recommendation, stop at the descriptive evidence here and let `generic-analysis` or `proposal` consume this `.research/` bundle downstream.
