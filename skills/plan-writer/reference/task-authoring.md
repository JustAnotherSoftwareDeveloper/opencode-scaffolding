# Task Authoring

This file defines the plan workflow's source-to-task authoring procedure.
The loaded `task-contract` documentation skill owns task identity, atomicity,
one-result and verification alignment, dependency and coupling meaning, source and
proposal traceability, and authoring metadata. Do not restate those invariants here.

## Canonical Packet And Authority

- Require the author to choose a packet slug and produce the canonical packet root with
  `summary`, `slug`, `tasks`, and `boundaryReview`. Preserve the selected slug unchanged.
  The canonical task-packet schema used by the validation workflow is authoritative for
  field types, requiredness, patterns, and allowed properties; do not validate them
  locally.
- Each `tasks` entry is a `TaskPacket`; the fields used by validation are `taskId`,
  `purpose`, `context`, `filesToRead`, `filesToWrite`, `skills`,
  `executionInstructions`, `expectedOutput`, `verificationCoverage`, `dependencies`,
  `antiPatternSignals`, and `purposeOutputAlignment`, plus the optional `verification`
  and `couplingRationale`. Author the draft without `skills`; the later assignment step
  populates it before publication.
- Treat `tasks.json` as the authoritative, editable plan artifact. `tasks.md` is
  generated from `tasks.json` and is never an independently authored source; a draft or
  planning file is authoring history, not an alternate source.
- Do not add, remove, rename, or relax packet or `TaskPacket` fields, and do not change
  the default schema to carry plan-only data. The depth guidance below fills existing
  fields; it neither adds a field nor mandates a section.

## Actionable Depth

Author each task with the worker-useful depth the source actually supports: fixed decisions,
concrete interfaces, sequencing, predecessor outputs and read paths,
runnable commands or equivalent checks, observable expected results, and thresholds where
judgment is involved.

- **Fixed decisions.** State decisions already fixed by the request, proposal, or source
  as decisions of record, and do not reopen or silently replace them. A worker should
  not have to infer a settled choice.
- **Concrete interfaces.** Name the exact paths, symbols, field names, enum values,
  signatures, formats, or produced and consumed records the task must use. Do not defer
  a named interface to worker invention.
- **Sequencing.** Give ordered, numbered steps that place the task relative to its
  predecessors and state what must already be true before each step.
- **Predecessor outputs and read paths.** For every dependency, put the consumed
  predecessor output path in `filesToRead`, say which part of it the task uses, and state
  the readiness condition. A dependency identifier or a gesture toward "prior work" is
  not a usable handoff.
- **Runnable commands or equivalent checks.** When the source or workspace supports it,
  include the exact command and its working directory. When no command is knowable, give
  a concrete equivalent check, such as an exact path inspection, equality comparison, or
  grep result, rather than "run applicable validators".
- **Observable expected results.** Make `expectedOutput` name the artifact, path, format,
  decision, or state a worker can observe, so completion is not a reinterpretation of the
  purpose.
- **Thresholds.** When acceptance depends on judgment, fix the threshold: an exact count,
  exit code, zero-diagnostic result, byte-for-byte equality, coverage percentage, or an
  explicit no-match condition.

Apply a category only when this task's material supports it. Do not invent commands,
paths, counts, interfaces, line numbers, or thresholds to fill a category, add filler
text, or force one section per category into every task. Omit an unsupported category
rather than manufacturing context, and record the uncertainty with the labels below.

## Source And Proposal Traceability

- When the request links one `PROPOSAL.md`, extract proposal-derived scope, decisions,
  implementation details, verification criteria, and questions from it and its copied
  sources. Do not require a separate implementation document; implementation detail
  lives inside `PROPOSAL.md` as `Implementation Details`.
- Use `Proposal-derived:` only when a linked `PROPOSAL.md` supplies the material. A
  standalone plan has no proposal-derived content; trace its material to the copied
  source path and section instead.
- Preserve source-derived requirements, recommendation constraints, compatibility,
  exclusions, and verification criteria in each task's `context`.
- When a worker must inspect a source document, include its copied relative path in
  `filesToRead`. Include the proposal, predecessor artifacts, or supplied evidence when
  they provide material input to the task; do not list unrelated background.

## Authoring Labels And Uncertainties

- Label unresolved material in task `context` as `Open Question:`.
- Label unverified material in task `context` as `Assumption:`.
- Label missing material evidence in task `context` as `Evidence Gap:`.
- Keep research questions labeled as researchable uncertainty. Do not convert a research
  question into an owner decision without evidence work.

## Skill Assignment

- Do not select skills by score, rank, path, threshold, or fallback. After task boundaries
  are accepted, assign skills inline from the distinct operation and documentation
  results. The passive `task-contract` record provides context only; it is never an
  executable task assignment.
