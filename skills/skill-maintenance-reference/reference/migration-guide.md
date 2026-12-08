# Migration Guide

Migrate each active skill directly to the current profile. Do not preserve the
old metadata shape as compatibility data.

1. Inventory active skill `SKILL.md` files and identify historical artifacts that
   must remain unchanged.
2. Replace obsolete frontmatter with `name`, `description`, `selection`, and
   `class`.
3. Set the role and smallest sufficient grouped tags from the skill's owned
   request, inputs, and outputs.
4. Rewrite conditions and support targets in direct-selection vocabulary.
5. Remove old routing, registry, scoring, location, version, and compatibility
   migration advice. Do not migrate template-library content in this workflow.
6. Run the completion gate in [Validation checklist](validation-checklist.md) for each
   migrated skill after that workspace's last write. When the whole migration is
   complete, run the retained shell sweep for the full active inventory.
7. Inspect for stale obsolete-field or facet references and complete the separate
   human review.

The metadata and shape compatibility commands remain available until their projections
switch. They do not replace the gate.

Historical analyses and reports may be preserved as historical artifacts, but
they are not active guidance and must not be used to construct profiles.

## Disposition of the Former Migration Archive

The former monolithic-skill decomposition narrative and section mapping, partial-
migration instructions, old-layout creation/removal checklist, legacy-path checks,
and old cross-reference list describe a completed historical migration. They are
retired, not procedures for migrating active skills to the current profile, and are
intentionally not reproduced here. No legacy migration steps or paths are reactivated.
