# Progressive Disclosure And Conformance Evidence

This reference is the operative skill-authoring policy for deciding what stays in a
skill's `SKILL.md` and what moves to a local reference. It applies the general method in
`markdown-writing-guide -> reference/writing-quality.md` to skill workspaces; it does not
restate that general prose method.

## Reader And Loader Route

The skill tool returns the `SKILL.md` body. A reader sees the entry point and any local
document it explicitly opens; loading a skill does not walk its references, and a
reference is read only when a reader opens it.

`skill-authoring-guide` is loaded by the `skill-manager` agent and by `skill-factory`,
and its entry-point index is the route to this policy. A cross-skill pointer such as
`skill-authoring-guide -> reference/progressive-disclosure.md` requires that skill to be
loaded first; reading a `SKILL.md` from the filesystem does not replace the load. Use the
syntax in [Skill cross-references](cross-references.md) for cross-skill pointers, and
ordinary relative links for a document inside this workspace.

## Keep Or Split A Skill

Keep instructions together when they are short, mandatory, and used together on the
common path. A skill that fits in one readable entry point stays in one `SKILL.md`; do
not split it to meet a line budget, to imitate a larger skill, or to build an index for
its own sake.

Split only when a distinct reader, task, depth, or maintenance need justifies the split
and keeping the material together would obscure the main path. A split is not a default
convention. No universal `## References` or `## Docs` section and no fixed placement are
required; a references index is optional and may follow the class template, which may
use its own label such as `## Cross-References`, `## Documentation Files`, or `## Docs`.

Keep on the main path:

- selection and purpose, ownership, and the owned outcome;
- the class-required structure and mandatory common-path gates or qualifications;
- the output shape or location; and
- any rule a reader must apply to start or complete the common path.

Move material a common-path reader does not need at the point of action:

- conditional branches and optional variants;
- exhaustive schemas, field lists, and extended examples;
- fixtures, history, version snapshots, and maintenance or migration procedures.

When references exist, keep operative detail findable from the entrypoint in one hop. An
incidental support or example file needs no route. A route carries non-empty link text and
a label that says what it contains and when to read it, without a fixed section label or
placement. Avoid reference sprawl, deep chains, hidden mandatory rules, and duplicated
canonical rules. LINK-001 states the binding route forms. State each binding rule once, in
the one place that owns it.

A summary is safe only when it is non-normative and links its owner, or when it contains
every condition needed to act. A summary that drops a required condition is a drift
defect, not a convenience.

## A Short Skill That Stays Together

Hypothetical: an operation with three ordered steps, one guardrail, and no branches,
examples, or history. Keep its selection, owned outcome, steps, guardrail, and output in
one `SKILL.md`. No reference is needed, no references section is required, and the skill
tool returns everything the reader needs to act.

## A Justified Split

Hypothetical: an operation with a short common path, two conditional branches, an
exhaustive field schema, and maintenance history. Keep the selection, owned outcome,
common-path start, mandatory gates and qualifications, and output shape in `SKILL.md`.
Move the branch detail, schema, and history to `reference/details.md`. Label the link
with what it contains and when to read it, for example: "Read the field schema before
writing a non-default configuration." The reference is one hop from the entry point, the
mandatory common-path gates remain in `SKILL.md`, and no canonical rule is repeated in
both places.

## Rule Status And Review Policy

The executed structure checks are the two skill validators: `scripts/validate-skills.js`
and the Python `validate-skill-md` command backed by
`scripts/python/src/lib/skill_validator/skill_md.py`. They enforce:

- frontmatter shape: the required top-level fields, their types and bounds, the allowed
  selection fields, and canonical tag groups;
- the name-to-directory match;
- class step shape: operation, delegated, and inline workspaces contain numbered steps,
  and planning and documentation workspaces contain none; and
- the passive `reference` role for planning and documentation classes.

They do not implement the rule IDs below, and no rule below is enforced merely because
it appears in this file. The separate per-file Markdown lint (`lint-md`) checks some
syntax, including a `no-tables` rule, duplicate headings, and heading punctuation. That
lint is not a skill validator, does not implement these rule IDs or their exceptions, and
does not establish meaning. A rule marked authoring policy is a review decision. A human
reviewer still judges meaning, clarity, and whether a rule is adequate; a structural pass
is not a quality result.

### H1-001 — One H1

**Status.** Authoring policy. No skill validator counts headings.

**Condition.** The file contains exactly one ATX level-one heading (`# `). Setext H1
headings also count.

### HEAD-001 — Headings

**Status.** Authoring policy. No skill validator checks heading syntax, level jumps, or
case.

**Condition.** Headings use ATX syntax, levels do not jump by more than one, and
headings other than the H1 use Title Case. A heading must not restate the skill name.

### TABLE-001 — No Tables

**Status.** Authoring policy. No skill validator implements `TABLE-001`; the separate
Markdown lint rejects tables with `no-tables` but does not encode this rule's exception.

**Condition.** No Markdown table separator row is present, except for the exact fenced
table example under `Output Format` in `skills/display-tasks/SKILL.md` and that skill's
required single Markdown table output with no surrounding commentary. This user-approved
exception exists because `display-tasks` requires both a concrete format example and a
single-table renderer output, and applies only while those requirements remain in force.
It does not permit any other table in `display-tasks`, another skill, or proposal
content. Otherwise, use bullets, ordered lists, paragraphs, definition lists, or
subsection headings according to their semantic purpose.

### PLACE-001 — Placeholders

**Status.** Authoring policy. No skill validator checks unresolved placeholders.

**Condition.** No unresolved template markers remain: `TODO`, `TBD`, `FIXME`, `<<...>>`,
`<...>`, `${...}`, `{{...}}`, or bracketed instructional placeholders such as
`[insert ...]`. When declaring a new reusable value slot, use `<<name>>` (replacing `name`
with a descriptive slot name) unless the consuming format requires another spelling.
Preserve existing required path, command, output, and template syntax verbatim: do not
replace required tokens with literal values or convert their delimiters. The delimiters
do not approve a slot: the same template or required-format definition must explicitly
declare each retained reusable slot, define the value it represents (or how that value is
supplied or generated), and require its substitution when the template or format is
instantiated. A marker that leaves instructional content unfinished or lacks any part of
this declaration remains unresolved and violates this rule.

### STEP-001 — Numbered Steps

**Status.** Validator-enforced for class step shape. The validators require numbered
steps in operation, delegated, and inline workspaces and forbid them in planning and
documentation workspaces.

**Condition.** A procedure is an ordered list. Only a class contract that requires a
procedure is checked for one; passive documentation is not forced to have one. Markers
start at 1 and increase by one as authoring policy; the validators do not check a
starting marker or a gap.

### STEP-002 — Duplicate Numbering

**Status.** Authoring policy. No skill validator checks sibling markers because
Markdown renderers renumber them.

**Condition.** Sibling ordered-list items use unique consecutive numbers. Repeated `2.`
markers are an error even when Markdown renders them acceptably.

### LINK-001 — Required Links

**Status.** Authoring policy. Two structural checks cover part of this rule.
`cross-references-exist` fails a relative Markdown link whose target file is missing.
`reference-route` requires a named route from the entrypoint when `reference/` contains
files. Both establish a structural minimum only: they do not judge link labels, section
placement, whether every reference file is operative, or semantic discoverability. A
passing check is not proof that every action-bearing condition is reachable.

**Condition.** When a skill has files under `reference/`, its entrypoint must name one
reachable local route: a relative Markdown link or inline-code path to a detail file, or a
route to `reference/README.md` whose index names the detail files it presents. An index is
optional. An orphan or empty index is not a route, so creating one does not satisfy this
rule. A file used only as incidental support or an example need not be named. Every local
reference path the entrypoint or a routed index names must resolve from the source file,
stay inside the repository, and carry non-empty link text. No fixed section label,
placement, or universal index is required.
Within a skill workspace, link only to that skill's own files. For shared reference
content owned by another skill, name and load the relevant documentation or planning
skill through the skill tool and use the syntax in [Skill cross-references](cross-references.md),
such as `task-contract -> reference/task-identity.md`, rather than linking into its
directory. Reading that skill's `SKILL.md` cannot substitute for loading it. The top-level
`skills/README.md` index may link to skill entry points; it is not a skill workspace.

### DISC-001 — Disclosure Budget

**Status.** Retired legacy guidance. The former class line maximums and advisory
thresholds are not a quality measure, were not implemented by any validator, and are no
longer a conformance check or a review gate. Keep the ID so existing references resolve;
use the keep-or-split policy above instead of counting lines. If an entry point grows
hard to scan, treat that as an ordinary prompt to re-check what stays on the main path,
not as a budget failure.

### DISC-002 — Duplication

**Status.** Authoring policy. No skill validator compares a reference with its entry
point.

**Condition.** A reference must not repeat a contiguous prose block of three or more
normalized sentences from its entry point. Normalize whitespace and Markdown punctuation
before comparison. A deliberate repetition required for safety is marked and consistent.

## Evidence And Human Review

For each changed skill workspace, retain the validator output and a human review note
covering the rules above that apply. A rule with no executed check is a review
disposition, not a pass. Record human dispositions as `PASS`, `FAIL`, or `MANUAL` with
source links, and do not infer selector quality, scoring, or trigger-manifest coverage
from structural conformance. No trigger manifests are required by this policy.

Validators and lint establish syntax, presence, and shape only. They do not establish
that a split serves a distinct reader, that a qualification is complete, or that the
prose is clear.
