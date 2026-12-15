# Research Evidence in Proposals

`generic-research` owns how external research is conducted and persisted under `.research/<run-id>-<slug>/`. This reference defines **when** external research matters to a proposal and **how** a proposal integrates it cleanly.

## When External Research Is Material

Research is material when external, comparative, or prior-art facts not covered by supplied sources or repository inspection could reasonably change:
- which option you recommend;
- which credible alternatives belong in `Options Considered`;
- key compatibility, security, or support constraints; or
- whether the proposal can honestly reach `decision-ready`.

**Skip external research** when the decision is purely local to the repository's own code/contracts, when supplied sources already establish the external facts, or when extra background reading would not alter the recommendation or trade-offs. Never demand an empty research packet.

## Handling Missing Material Research

- **In `planner` (direct primary agent):** Load `generic-research`, gather and persist the `.research/<run-id>-<slug>/` bundle first, then include its files as proposal sources.
- **In non-interactive `proposal` execution (e.g., `worker`):** Stop before creating `.proposals/` and report the exact unanswered external questions needed. Never invent external facts from vague recall, treat bare search snippets as verified evidence, or disguise missing research as an `Open Question:`.

## Integrating a `.research/` Packet

When a caller supplies a persisted `.research/<run-id>-<slug>/` bundle:
1. Verify all four bundle files are present and readable (`README.md`, `answer.md`, `sources.md`, `claims.md`).
2. Copy all four files unchanged into the proposal's `research/` category directory and register them in frontmatter `source-documents` and `## Sources`. External URLs inside `sources.md` remain bibliographic references, not copied source files.
3. In `## Technical Rationale`, summarize (do not paste) the packet:
   - the research question, scope, and time/version boundary;
   - decision-driving findings with links to `./research/answer.md` and `./research/claims.md`;
   - material contrary evidence, caveats, or source limitations;
   - which statements reflect external facts/standards vs. local project choices.
4. Carry any documented unavailable or unresolved findings from the packet forward into `## Questions` as `Evidence Gap:` items. A complete packet can honestly report unavailable evidence; if that gap is material to the decision, do not mark the proposal `decision-ready`.
