# Class Decision Flow

Default to `operation` unless a more specific class contract clearly fits.

## Choose The Skill Class

Answer three questions in order:

1. **Does it perform actions, edit files, or run tools?**
   - **No:** Choose `planning` for domain structure, ownership maps, and lifecycle
     context; choose `documentation` for reusable conventions, schemas, templates, and
     reference stores consumed by other skills.
   - **Yes:** Continue to step 2.
2. **Is it invoked via a structured 8-section delegation packet inside a pipeline?**
   - **Yes:** Choose `delegated`.
   - **No:** Continue to step 3.
3. **Is it an ephemeral single-pass reasoning step run directly by a primary agent?**
   - **Yes:** Choose `inline`.
   - **No:** Choose `operation` (bounded, self-validating procedure with no
     sub-delegation).

Multi-phase orchestration belongs to the orchestrator and bounded workers, not a hybrid
skill class.

## Choose Script Delegation And Runtime

Before finalizing an active skill's steps, check whether any step is deterministic,
repeatable, and has crisp I/O where a script saves tokens and eliminates LLM drift.
Script delegation does not change the skill's class.

- **Use Python (default):** Parsing/validation (YAML, JSON Schema), file transforms,
  structured error handling, or typed reusable libraries.
- **Use Node/Bun:** Core logic requires a Node ecosystem library (`remark`, `mdast`,
  `typescript`) with no mature Python equivalent.
- **Use Bash (via Make):** Primary work is wrapping external CLIs (`git`, `jq`,
  `shellcheck`), piping commands with temp files/traps, or checking tool availability
  and versions.
