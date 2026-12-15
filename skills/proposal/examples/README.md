# Proposal Workspace Examples

Worked fixtures demonstrating proportional engineering depth under [Proposal Format](../reference/proposal-format.md), [Workspace Contract](../reference/workspace-contract.md), [Implementation Format](../reference/implementation-format.md), and [Writing Style](../reference/writing-style.md).

## Example Workspaces

- **[Short Proposal](short-proposal/PROPOSAL.md)** — Bounded single-component change with compact implementation and verification detail and no optional domain H2s.
- **[Standard Proposal](standard-proposal/PROPOSAL.md)** — Cross-component CLI and library change with compatibility behavior, typed `Questions`, and test dependencies.
- **[Complex Proposal](complex-proposal/PROPOSAL.md)** — Systems change adding an optional domain H2 (`Security and Reliability`) between `Questions` and `Options Considered` for security, performance, migration/rollback, and failure-mode depth.

Each example workspace is a valid input to `bun ~/.config/opencode/scripts/node/src/cli/lint-md.ts <example-dir>`.
