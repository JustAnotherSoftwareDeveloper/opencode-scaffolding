# Trigger And Effectiveness Evaluation

Evaluate both **selection accuracy** (does the right skill fire?) and **task
effectiveness** (does the skill improve execution without bloating context or causing
false blocks?).

## Selection Discrimination Tests

Test the complete frontmatter profile against concrete prompts:

- **Positive + paraphrase:** An owned request and a natural paraphrase select this skill.
- **Neighbor boundary:** Swap the distinguishing input or output to match a nearest
  neighbor; expect the neighbor, not this skill.
- **Misleading path / low overlap:** Test a misleading file path and a low-overlap
  paraphrase; intent must beat filename or shared nouns.
- **Role boundary:** Verify a `planning` or `documentation` profile does not trigger as
  an execution owner.
- **Negative / no-skill:** Test an unrelated request; expect no forced match.

When a test fails, adjust the smallest `description`, tag, `use_when`, or `not_for` line
that caused confusion, then re-test neighboring cases.

## Task-Level Effectiveness Check

Before declaring a new or rewritten skill done, verify it against 1–2 realistic tasks:

- Confirm the skill fixes an observed agent failure or enforces a real repo contract.
- Confirm no instruction causes a `worker` to block unnecessarily (e.g., asking the user
  on routine inputs or halting on a benign tool version difference).
- Cut any section that was never needed during execution or repeats baseline knowledge.
