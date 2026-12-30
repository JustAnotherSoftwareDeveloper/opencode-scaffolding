# Class Decision Flow

Default to `operation` unless a more specific class contract clearly fits.

## Choose The Skill Class

Answer three questions in order:

1. **Does it perform actions, edit files, or run tools?**
   - **No:** Choose `planning` for domain structure, ownership maps, and lifecycle
     context; choose `documentation` for reusable conventions, schemas, templates, and
     reference stores consumed by multiple skills.
   - **Yes:** Continue to step 2.
2. **Is it invoked via a structured delegation packet inside a pipeline?**
   - **Yes:** Choose `delegated`.
3. **Is it an ephemeral single-pass reasoning step run directly by a primary agent?**
   - **Yes:** Choose `inline`.
   - **No:** Choose `operation` (bounded, self-validating procedure with no
     sub-delegation).

Multi-phase orchestration belongs to the `orchestrator` agent (`agents/orchestrator.md`)
and bounded workers, not a hybrid skill class.

## Choose Script Offloading And Runtime

Before finalizing any active skill's steps, audit each step for deterministic,
well-understood, repeatable work where a script eliminates LLM drift and cuts token use.
Script offloading does not change the skill's class.

1. **Python (`skill-script-python-writer`, default):** General parsing, validation,
   filesystem, state, and CLI-wrapping work.
2. **Bun/TypeScript (`skill-script-node-writer`, ecosystem-only):** Tasks requiring npm/JS
   ecosystem libraries with no clean Python equivalent.
3. **Bash (`skill-script-bash-writer`, last resort):** Thin `Makefile`/shell hooks or
   bare-shell probes (macOS Bash 3.2-compatible) where Python and Bun/TypeScript cannot fit.

See [Script Offloading And Ownership](script-offloading-and-ownership.md) for the
authoritative escalation ladder, offloading criteria, hybrid gate-plus-judgment patterns,
and task slicing rules.
