---
name: generic-research
description: "Use when external evidence discovery is needed to produce a source-grounded answer or descriptive findings synthesis persisted under .research/."
selection:
  role: owner
  tags:
    actions: [research, discover, synthesize]
    inputs: [research question, external sources]
    outputs: [source-grounded answer, research artifact bundle]
    topics: [external evidence, prior art, documentation lookup]
    constraints: [external discovery required, descriptive findings only, no subdelegation]
  use_when:
    - "answering the request requires discovering and inspecting external documentation, specs, prior art, or live sources"
    - "the caller wants a source-grounded descriptive synthesis with traceable citations persisted under .research/"
  not_for:
    - "analyzing only user-supplied or local materials without external discovery (generic-analysis owns that)"
    - "evaluating options, diagnosing root causes, or making recommendations (generic-analysis owns that)"
    - "performing a read-only conformance audit or review report (generic-audit owns that)"
    - "authoring a durable decision proposal (proposal owns that)"
class: operation
---

# Research Workflow

Discover, inspect, and synthesize external evidence to answer one bounded question. Produce descriptive, source-grounded findings and persist a durable four-file bundle under repository-root `.research/<run-id>-<slug>/`. Keep the work descriptive: surface facts, version/scope caveats, and disagreements rather than picking an option, recommending action, or writing a proposal.

## Normalize Input

Identify the question, sub-questions, intended use (when material), domain, time or version boundary, any source restrictions, and requested depth.

- **Interactive sessions (`planner` or direct use):** Ask one focused question if missing scope or target version makes external search aimless.
- **Non-interactive packets (`worker`):** Do not call `question`. If the question is bounded enough to answer with stated assumptions, proceed and state the scope explicitly; if essential scope is missing and cannot be inferred, return `BLOCKED` with the exact missing detail.
- **No external discovery needed:** If all evidence is already supplied locally or in-repo and no external lookup is asked for, route the work to `generic-analysis`.

## Procedure

1. **Frame material sub-questions.** Break the request into concrete, verifiable sub-questions and note what kind of source can authoritatively answer each one (official docs/specs, source code, release notes, standards, empirical measurements, or field reports).
2. **Select tools and execute searches.** Route each sub-question to the best available tool exposed in the current session using [Tool Routing](reference/tool-routing.md). Use search results and highlights only to pick candidates, never as proof.
3. **Inspect primary passages and appraise sources.** Open and read the actual source pages, documents, or references before citing them. Appraise relevance, freshness, authority, independence, and version fit using [Source Appraisal](reference/source-appraisal.md).
4. **Synthesize findings with explicit traceability.** Organize the answer around the sub-questions (not search chronology) using [Evidence Synthesis](reference/evidence-synthesis.md). Distinguish source-reported facts from researcher inference, preserve unresolved disagreements and version caveats, and label unanswerable gaps plainly.
   - **Prose quality:** Before drafting substantive prose, load `markdown-writing-guide` via the `skill` tool (in `worker`, record it in `skillsLoaded.documentation` and `deviations` if not pre-declared) and apply `markdown-writing-guide -> reference/writing-quality.md` while keeping all required bundle sections and citation IDs intact.
5. **Persist and verify the `.research/` bundle.** Write `README.md`, `answer.md`, `sources.md`, and `claims.md` into a new repository-root directory `.research/<run-id>-<slug>/` following [Bundle Contract](reference/bundle-contract.md). Verify every file exists, every claim ID cited in `answer.md` exists in `claims.md`, and every source ID cited in `claims.md` resolves in `sources.md`.
6. **Return the result.** Return the direct answer, key caveats or disagreements, and the relative path to the `.research/<run-id>-<slug>/` bundle (inside `## Deliverable` when running in `worker`). If evidence is insufficient or persistence fails, report the gap honestly instead of claiming completion.

## Boundaries

- Inspect the underlying source page or authoritative document before making a source-backed claim; search snippets are leads, not evidence.
- Keep research descriptive; leave trade-off verdicts and recommendations to `generic-analysis` and decisions to `proposal`.
- Never overwrite an existing `.research/` bundle or alter `.gitignore` or repository tracking rules.
- Do not subdelegate or spin up nested workflows.

## Self-Validation

- [ ] Every material claim traces to an inspected source passage (or is explicitly marked as inference, disagreement, or an evidence gap).
- [ ] Tool routing matched the source type, queries were decomposed cleanly, and unavailable metadata (dates, authors, versions) is marked unavailable rather than guessed.
- [ ] Disagreements, version/environment constraints, and coverage limits are visible rather than smoothed over.
- [ ] All four bundle files (`README.md`, `answer.md`, `sources.md`, `claims.md`) exist in a new `.research/<run-id>-<slug>/` directory with matching `S*` and `C*` IDs.

## References

- [Tool Routing](reference/tool-routing.md) — Query strategy, tool selection across available MCP/web/local tools, fallback triggers, and provenance logging.
- [Source Appraisal](reference/source-appraisal.md) — Qualitative source evaluation, version/freshness checks, circular-citation detection, and handling bias or conflict.
- [Evidence Synthesis](reference/evidence-synthesis.md) — Structuring findings by sub-question, claim-to-passage traceability, inference boundaries, and reporting gaps.
- [Bundle Contract](reference/bundle-contract.md) — Safe `.research/<run-id>-<slug>/` naming, four-file templates, ID rules, and worked claim/source examples.
