---
trigger: always_on
description: "Default background subagents and /swarm workers to Gemini Helium (High) instead of inheriting Gemini Neon."
---

# Default Worker and Subagent Model

Dispatch background subagents and `/swarm` workers on `Gemini Helium (High)`
instead of inheriting `Gemini Neon`, unless the user requests a different model.

- **`invoke_subagent`**: Pass `Model: "Gemini Helium (High)"` by default for
  worker and implementation subagents.
- **`/swarm` (`swarm` `add`)**: Pass `model: "Gemini Helium (High)"` by default
  when spawning workers.
- **Explicit overrides**: Follow any model the user specifies in their prompt
  (for example, pinning a verifier or deep-reasoning worker to another model).
