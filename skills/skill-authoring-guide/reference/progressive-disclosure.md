# Progressive Disclosure And Conformance Evidence

This reference is the operative skill-authoring policy for deciding what stays in a
skill's `SKILL.md` and what moves to a local reference. It applies the general method in
`markdown-writing-guide -> reference/writing-quality.md` to skill workspaces; it does not
restate that general prose method.

This policy states the accepted rule conditions, severities, exclusions, and owners. The
owning CLIs state the checking mechanics; do not duplicate their parsing or resolution
logic here.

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
not split it to meet a line or section budget, to imitate a larger skill, or to build an
index for its own sake.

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
placement. Placement alone never establishes that a document is operative or incidental;
its role in the reader's task does. Avoid reference sprawl, deep chains, hidden mandatory
rules, and duplicated canonical rules. `ROUTE-001` states the binding route forms. State
each binding rule once, in the one place that owns it.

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

## Rule Status And Scope

The canonical skill gate is `make -C <effective-repo-root> check-skill
SKILL=<skill-path> [REQUIRE=<a:b>]`. It composes two owners over one selected document
set. The Python adapter owns `FM-001`, `BODY-001`, `STEP-001`, `ROLE-001`, `LINK-001`,
`REF-001`, and `ROUTE-001`. The Bun skill profile owns `PLACE-001` and `TABLE-001`. The
root Make target forwards to both owners and contains no rule logic. An error fails the
gate; a warning is advisory. A clean or warning-only result exits zero.

Scope is one skill workspace: its `SKILL.md`, applicable nonexcluded disclosure Markdown
including unlinked and nested documents, and linked in-skill documents at any location.
Templates, schemas, fixtures, generated files, assets, examples, and vendor internals are
excluded from the checked document set. A live link to an excluded file still closes
under `LINK-001`, and a non-Markdown target is not a route candidate.

The gate establishes only what its rules state. It is not runtime loader proof,
heading-anchor proof, or a quality result. A human reviewer still judges meaning,
clarity, and whether a rule is adequate.

### FM-001 — Frontmatter And Profile

**Status.** Error; Python-owned.

**Condition.** `SKILL.md` exists, and its frontmatter supplies the required top-level
fields with supported types and bounds. `selection` uses the documented fields and
grouped tags. `name` is canonical and matches the directory; `class` is supported. The
field contract belongs to [Frontmatter rules](frontmatter-rules.md) and the
[Tagging guide](tagging-guide.md).

### BODY-001 — Nonempty Body

**Status.** Error; Python-owned.

**Condition.** The entrypoint has a nonempty body after the frontmatter.

### STEP-001 — Class Step Shape

**Status.** Error; Python-owned.

**Condition.** Operation, delegated, and inline workspaces contain numbered steps outside
code and comments. Planning and documentation workspaces contain none. A reference may
use an explanatory ordered list. A step marker's starting value and gaps are review-only.

### ROLE-001 — Passive Reference Role

**Status.** Error; Python-owned.

**Condition.** Planning and documentation workspaces use the passive `reference`
selection role.

### LINK-001 — Linked File Closure

**Status.** Error; Python-owned.

**Condition.** A relative linked target resolves to an existing file that is contained by
realpath in the repository. Exact non-Markdown targets close. Plain, no-dot, nested, and
reference-definition forms close when contained; `../detail.md` and `../SKILL.md` pass
when contained. Missing, sibling-skill, and symlink-escaping targets fail. URI, absolute,
home, image, and fenced targets are ignored.

Within a skill workspace, link only to that skill's own files. For shared reference
content owned by another skill, name and load the relevant documentation or planning
skill through the skill tool and use the syntax in [Skill cross-references](cross-references.md),
rather than linking into its directory. Reading that skill's `SKILL.md` cannot substitute
for loading it. The top-level `skills/README.md` index may link to skill entry points; it
is not a skill workspace.

### REF-001 — Cross-Skill References

**Status.** Error; Python-owned.

**Condition.** A canonical skill reference uses the grammar in
[Skill cross-references](cross-references.md): a canonical skill name, then `->`, then a
document path or heading fragment. The named skill is an existing passive planning or
documentation target. A document path stays contained in that target's workspace and
exists. `REF-001` ignores unrecognized inline code and does not test an anchor or a
runtime load.

### ROUTE-001 — Disclosure Routes

**Status.** Warning for a candidate route; error only for an invocation-scoped required
detail; Python-owned.

**Condition.** Route evidence is separate from `LINK-001` closure. An operative detail is
reachable from `SKILL.md` by a direct live local document link, or by two distinct live
local permitted document edges through a populated index. A direct link is valid without
a heading, filename, section label, or index; a two-hop route uses a populated index.
Self, backlink, and cycle edges are not shortcuts, and a linked stub or empty document
cannot prove a second hop. Every other unrouted disclosure document is a warning. A missing route fails only for a detail that
the final writer explicitly declared as required; file presence never creates that
requirement. Route evidence is not runtime loader or heading-anchor proof.

### PLACE-001 — Live Placeholders

**Status.** Error; Bun-owned.

**Condition.** Live prose contains no literal `<<...>>` marker. Frontmatter, code, inline
code, HTML comments, link destinations, reference definitions, and excluded documents do
not count as live prose. Other placeholder spellings are outside this rule and are not
gate failures.

### TABLE-001 — No Tables

**Status.** Error; Bun-owned. No path exemption applies.

**Condition.** A live Markdown table in a selected document fails. A fenced table sample
passes, and renderer output is not file lint, so a required runtime table does not
authorize a live table in the file. Use bullets, ordered lists, paragraphs, definition
lists, or subsection headings according to their semantic purpose.

## Review-Only Dispositions

The following are review dispositions, not gate rules.

### H1-001 — One H1

**Status.** Review-only.

**Condition.** The file contains exactly one level-one heading. ATX (`# `) and Setext H1
headings both count.

### HEAD-001 — Headings And Anchors

**Status.** Review-only.

**Condition.** Headings use ATX syntax, levels do not jump by more than one, and headings
other than the H1 use Title Case. A heading must not restate the skill name. Any heading
fragment a document cites resolves.

### STEP-002 — Sibling Numbering

**Status.** Review-only.

**Condition.** Sibling ordered-list items use unique consecutive numbers. Repeated `2.`
markers are a defect even when Markdown renders them acceptably.

### DISC-001 — Disclosure Budget

**Status.** Retired legacy budget; length is review-only. No line or section budget or
fixed numeric threshold applies, and no count is a conformance gate. Keep the ID so
existing references resolve; use the keep-or-split policy above instead of counting
lines. A simple skill may remain in one file. If an entry point grows hard to scan,
re-check what stays on the main path rather than treating it as a budget failure.

### DISC-002 — Duplication

**Status.** Review-only.

**Condition.** A reference must not repeat a contiguous prose block of three or more
normalized sentences from its entry point. Normalize whitespace and Markdown punctuation
before comparison. A deliberate repetition required for safety is marked and consistent.

Semantic discoverability, link labels, and whether every operative condition is reachable
are review-only judgments. A passing `ROUTE-001` witness does not prove them.

## Evidence And Human Review

For each changed skill workspace, retain the canonical gate output and a human review
note covering the review-only items that apply. A review-only item is a review
disposition, not a pass. Record human dispositions as `PASS`, `FAIL`, or `MANUAL` with
source links, and do not infer selector quality, scoring, or trigger-manifest coverage
from structural conformance. No trigger manifests are required by this policy.

The gate establishes only its stated conditions. It does not establish that a split
serves a distinct reader, that a qualification is complete, that a heading anchor
resolves, or that the prose is clear.
