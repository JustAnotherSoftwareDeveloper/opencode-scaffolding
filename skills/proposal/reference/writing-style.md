# Proposal Writing Style

Write dense, direct engineering prose tailored to reviewers who need to understand the decision, verify its constraints, and turn it into a task plan. Pair this with `markdown-writing-guide -> reference/writing-quality.md` for general Markdown craft.

## Core Habits

- **Lead with the decision:** Put the chosen architecture, affected boundary, and decisive constraint in the opening sentences of `Recommendation` before background or history.
- **Name actors, symbols, and failure modes:** Prefer *"The validator rejects symlinks escaping `$CWD`"* over *"Symlink validation will be performed for safety."* Format file paths, commands, schema keys, and symbols in inline code.
- **Keep claims calibrated:** Distinguish observed codebase/source facts, cross-source synthesis, engineering inference, and local design preference. Place caveats and contrary evidence right beside the claim they qualify.
- **Cut process narration and repetition:** Remove *"In order to ensure..."*, *"This section explains..."*, and restating the same rationale in `Recommendation`, `Technical Rationale`, and `Options Considered`.
- **No Markdown tables:** Use parallel bullet lists or subsections (`Options Considered`) so `lint-md`'s `no-tables` check passes and diffs stay readable.
- **Preserve stable headings and labels:** Keep the eight core H2 labels exact, use Title Case for non-core headings, and keep `Assumption:`, `Evidence Gap:`, and `Open Question:` exact.

## Contrastive Before and After

**Vague passive prose → Actor + boundary + failure mode**
- Before: *"Validation of source path correctness will be performed by the validator."*
- After: *"The proposal validator rejects source paths that traverse outside `$CWD` or resolve to non-regular files."*

**Abstract implementation note → Planning-ready boundary**
- Before: *"Update proposal handling to support the new frontmatter."*
- After: *"`lint-md` parses `PROPOSAL.md` YAML frontmatter with `yaml` and reports syntax errors as `proposal/invalid-yaml` instead of throwing an uncaught exception."*

**Misclassified uncertainty → Honest `Evidence Gap:`**
- Before: *"Open Question: Are any other callers still reading `decision-owner`?"*
- After: *"Evidence Gap: Repository search has not yet checked downstream consumers outside `scripts/`; `decision-ready` remains blocked until consumer discovery finishes."* (Better yet: run `grep` before drafting and resolve it!)
