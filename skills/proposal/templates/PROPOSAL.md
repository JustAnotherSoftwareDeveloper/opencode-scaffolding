---
title: "{{title}}"
slug: "{{slug}}"
created: "{{epoch_milliseconds}}"
created-at: "{{utc_timestamp}}"
status: draft
readiness: not-ready
source-documents:
  - "{{source_document}}"
---

# {{title}}

## Table of Contents

- [Recommendation](#recommendation)
- [Technical Rationale](#technical-rationale)
- [Questions](#questions)
- [Options Considered](#options-considered)
- [Implementation Details](#implementation-details)
- [Verification Criteria](#verification-criteria)
- [Sources](#sources)

<!-- Remove all HTML comments and replace all {{placeholders}} before running lint-md. -->

## Recommendation

{{selected_architecture_or_behavior_and_affected_boundary}}

## Technical Rationale

{{evidence_constraints_invariants_and_tradeoffs}}

## Questions

- Assumption: {{unverified_decision_dependency_or_none}}
- Evidence Gap: {{unavailable_material_evidence_and_readiness_impact_or_none}}
- Open Question: {{residual_engineering_decision_choices_and_deferral_or_none}}

## Options Considered

### {{credible_option}}

- **Differentiator:** {{material_difference}}
- **Consequence:** {{benefit_cost_or_risk}}
- **Disposition:** {{selected_rejected_or_deferred_and_why}}

## Implementation Details

### `{{affected_component_interface_or_path}}` — {{required_behavior_change}}

- **Change:** {{concrete_modification}}
- **Invariant:** {{behavior_or_boundary_that_must_remain_true}}
- **Compatibility and migration:** {{effect_or_omit_if_not_applicable}}
- **Failure behavior:** {{material_failure_mode_or_omit_if_not_applicable}}
- **Verification dependency:** {{test_inspection_or_observation}}

## Verification Criteria

- **{{intended_result}}** — {{observable_test_inspection_or_metric}}

## Sources

- [{{descriptive_copied_source_name}}](./{{source_document}})
