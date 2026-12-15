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

Multi-phase orchestration belongs to `orchestrator` and bounded workers, not a hybrid
skill class.

## Choose Script Offloading And Runtime

Before finalizing any active skill's steps, audit each step for deterministic,
well-understood, repeatable work where a script eliminates LLM drift and cuts token use.
Script offloading does not change the skill's class.

1. **Python (`skill-script-python-writer`, default):** Parsing, schema validation,
   filesystem transforms, atomic state files, external CLI orchestration via
   `subprocess.run`, and structured JSON output.
2. **Node / TypeScript / Bun (`skill-script-node-writer`, ecosystem-only):** Core logic
   requires an npm/JS ecosystem library (`remark`, `mdast`, `typescript`) with no clean
   Python equivalent.
3. **Bash (`skill-script-bash-writer`, last resort only):** Only when Python and Node
   genuinely cannot fit (thin `Makefile`/shell hooks or bare-shell environment probes
   where `uv`/Python cannot be assumed). Must maintain macOS Bash 3.2 compatibility.

See [Script Offloading And Ownership](script-offloading-and-ownership.md) for full
offloading criteria, hybrid gate-plus-judgment patterns, and task slicing rules.
