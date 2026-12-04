# Workspace Contract

## Inputs

- Require a topic or summary and at least one source-document path. Block when neither a
  topic nor a summary is supplied, or when no source path is supplied.

- Accept source categories of `analysis`, `research`, `requirements`, `design`, `notes`,
  and `other`.

- Resolve each path and reject a missing path, a non-file path, a target outside `$CWD`,
  or a target inside the new plan workspace.

- Follow a symbolic link only when its resolved target is a regular file inside `$CWD`.

- Support optional proposal linkage. When `PROPOSAL.md` is in the source set, require
  either a recorded accepted lifecycle state or `readiness: decision-ready` plus explicit
  planning authorization from its `decision-owner` before creating the workspace. Do not
  treat a stable file, successful validation, `review-ready`, recency, or invocation as
  satisfying this gate.

- A standalone plan has no proposal and is not subject to the proposal gate. Proposal
  linkage supplies decision and content context; it does not authorize execution.

## Workspace Layout

- Create this workspace structure:

  ```text
  .plans/<epoch-ms>-<summary-slug>/
    tasks.json
    tasks.md
    analysis/
    research/
    requirements/
    design/
    notes/
    other/
  ```

- Create category directories only when they contain copied source documents.

- Copy each source file unchanged and never modify a source document. Preserve the source
  filename unless a deterministic suffix preserves a collision distinctly.

- Treat `tasks.json` as the authoritative, editable plan artifact. A draft or planning
  file is authoring history, not an alternate source.

- Treat `tasks.md` as generated from `tasks.json`, not as an independently authored
  document.

## Generated Projection

- Require regeneration of `tasks.md` from `tasks.json` after every edit to the JSON.
  Validate the revised JSON, regenerate the projection, then check the projection. Do not
  hand-edit `tasks.md`; apply the change to the authoritative JSON and regenerate.

- The generated projection must contain every final task purpose in order and expose each
  task's stable `taskId` and declared `dependencies`. Preserve dependency edges by their
  stable task IDs so a reader can trace ordering and handoffs.

- Treat a projection that omits, reorders, or drifts from the JSON's task IDs,
  dependencies, or purposes as invalid. Regenerate it from the authoritative JSON rather
  than repairing the Markdown.

## Validation

- Require an epoch-millisecond prefix and lowercase kebab-case summary slug.

- Require `tasks.json` to validate through `validate-task-structure` against the shared
  task-packet schema.

- Require `tasks.md` to contain every final task purpose in order, with task IDs and
  dependencies matching `tasks.json`.

- Use relative source links only.

- Preserve copied sources when selection or publication fails.

- Leave no partial output.

## Correction And Review

- Correct an existing workspace in place and write only its `tasks.json` and `tasks.md`.
  Never modify copied sources or an optional proposal.

- Authorize a correction from the request or the exact finding IDs it identifies. A
  proposal baseline, an audit report, and a fresh audit are not preconditions; use any
  supplied report or finding extract as context without treating it as approval.

- A review checks the workspace's document integrity against the authoritative
  `tasks.json` and its intact copied sources. It does not require a proposal baseline or a
  fresh audit, and it does not authorize execution.

- After correction, validate the revised `tasks.json`, regenerate `tasks.md`, and confirm
  that task IDs, dependencies, and purposes remain aligned and that copied sources are
  unchanged.
