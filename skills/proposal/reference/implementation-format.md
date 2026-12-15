# Implementation Details Format

`## Implementation Details` gives `plan-writer` and `decomposer` a concrete engineering boundary — exact targets, interface agreements, invariants, compatibility/migration behavior, and failure handling — without turning the proposal into a command-by-command execution runbook.

## Structure

- Group by **affected area** using H3 headings (component, interface, schema, CLI, workflow, or tightly coupled module set). Use H4 when one area has several independently reviewable changes.
- Name the concrete target and behavior change right in the heading (e.g., ``### `scripts/node/src/lib/lint-md/proposal.ts` — Drop `decision-owner` Requirement``).
- Never group by generic lifecycle phases (`Phase 1: Prepare`, `Phase 2: Implement`, `Phase 3: Deploy`).
- For each target, state only the concerns that actually apply:
  - **Change:** Exact behavior, signature, schema field, CLI option, or state transition added/modified/removed.
  - **Invariant:** Behavior, backward compatibility, or safety boundary that must remain true.
  - **Compatibility and migration:** Impact on existing files, callers, configs, or stored data (omit when unaffected).
  - **Failure behavior:** Exact error mode, exit code, fail-closed rule, or rollback behavior (omit when trivial).
  - **Verification dependency:** Specific test module, fixture, linter, or observable check that proves this change works.

## Optional Operational Depth

Include security/trust boundaries, performance budgets, observability, rollout, or rollback details **inside the affected component subsection** whenever the change touches production behavior, auth/permissions, persistence, or migrations. Omit empty headings when those concerns do not apply.

## Good vs. Weak Examples

### Weak (too vague for planning)
> Update `lint-md` and `plan-writer` to handle the new proposal format cleanly and update tests accordingly.

### Weak (runbook instead of boundary)
> 1. Run `cd scripts/node && bun test`.
> 2. Open `proposal.ts` line 37, delete line 44, save file, then run `git diff`.

### Strong (concrete planning boundary)
> #### `scripts/node/src/lib/lint-md/proposal.ts` — Remove `decision-owner` Frontmatter Requirement
> - **Change:** Remove `"decision-owner"` from `REQUIRED_FRONTMATTER_FIELDS`, keeping `title`, `slug`, `created`, `created-at`, `status`, `readiness`, and `source-documents` required.
> - **Invariant:** Existing proposals that still carry a `decision-owner` field remain valid (extra frontmatter keys are ignored, not rejected).
> - **Failure behavior:** Missing any of the seven remaining required fields still emits `proposal/missing-frontmatter-field` with exit code `1`.
> - **Verification dependency:** Update `valid-short` and `valid-complex` fixtures under `scripts/node/tests/fixtures/proposal-workspaces/` and confirm `bun run --cwd scripts/node test` passes.
