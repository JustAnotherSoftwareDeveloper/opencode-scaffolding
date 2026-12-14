# Grouped Selection Tags

Include a tag group only when it helps distinguish this skill from its nearest
neighbors. Never pad unused groups.

- `actions`: What does the skill do?
- `inputs`: What does it receive or inspect?
- `outputs`: What does it produce?
- `topics`: What subject or artifact does it concern?
- `environments`: Where does the request apply?
- `constraints`: What condition materially changes ownership?

Keep a tag only if changing or removing it would alter skill selection. Use user-request
wording rather than internal implementation details, with one atomic concept per value.

## Conditions, Aliases, And Supports

- `use_when`: plain-language conditions that make selecting this skill correct.
- `not_for`: concrete near-misses owned by neighboring skills (not a second tag list).
- `aliases`: concise alternate wording for the same owned request (recognition only).
- `supports`: directional list of skills this skill directly assists.

Stop adding tags once the profile cleanly separates from its nearest neighbors. Reject
tags that repeat the skill name, describe shared boilerplate, or name one-off tickets.

## Example

For a skill that creates deterministic Python CLI scripts from requirements:

```yaml
selection:
  role: owner
  tags:
    actions: [create]
    inputs: [script requirements]
    outputs: [Python CLI script]
    constraints: [deterministic]
  use_when:
    - creating or updating a Python script under scripts/python/
  not_for:
    - writing tests for an existing Python script without changing implementation
```

Do not add a generic `python` tag when neighboring test and project skills also use
Python; let the action, input, and output separate them.
