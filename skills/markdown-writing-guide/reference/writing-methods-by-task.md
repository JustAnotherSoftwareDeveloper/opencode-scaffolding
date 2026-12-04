# Writing Methods By Task

The [canonical writing-quality reference](./writing-quality.md) owns the cross-cutting method: lead with the decision, make plain claims, state each obligation once, use structure only when it does real work, and revise in one pass. This page applies that method to four document forms. Cases are hypothetical illustrations, not factual claims, required templates, or additions to make mechanically. Publisher guidance linked below describes those publishers' practices, not proven effects or universal rules.

## Procedures

Google's [developer-procedure guidance](https://developers.google.com/style/procedures) describes choices for its technical documentation, not general Markdown requirements. Apply the canonical decision and structure guidance to what belongs at the point of action.

**Hypothetical how-to, before:**

> To export a report, follow these steps. Step 1: Consider whether you need a CSV copy. Step 2: Run `tool export --format csv`. Step 3: The command writes `report.csv` in the current directory. Step 4: This step is optional if you only need the on-screen report.

**After:**

> To save a CSV copy, run `tool export --format csv`. The command writes `report.csv` in the current directory. Skip this step if you only need the on-screen report.

The revision states the goal and expected result before the action, removes a four-step scaffold that carried no real sequence, and states the optional condition once at the point of use. It keeps the command and output location. A real procedure should use its actual command and behavior; do not infer output or prerequisites from the example.

## Policies And README Instructions

Google's distinctions among requirements, recommendations, and options reflect its [prescriptive developer-documentation guidance](https://developers.google.com/style/prescriptive-documentation); SMART criteria and audit-specific wording belong to their respective evaluation and audit settings. Apply the canonical plain-claim and single-obligation guidance to the force and placement of each statement.

**Hypothetical README policy, before:**

> Our onboarding process delivers a seamless, world-class experience. All contributors must run the setup check before opening a pull request. First complete the setup check. Next open the pull request. Remember: you must run the setup check before opening a pull request. Before opening a pull request, always run the setup check.

**After:**

> Run the setup check before opening a pull request. It verifies the local toolchain and reports missing dependencies. The pull request may proceed when the check passes.

The revision replaces evaluative framing with the concrete requirement and its purpose, states the obligation once at the point of action, and removes the introduction, checklist, and closing restatements. The safety reason stays next to the requirement, and the canonical safety-repetition exception applies if the rule must appear in more than one place.

## Reports And Proposals

Government analysis and report-writing guidance offers examples for data and report settings ([Government Analysis Function](https://analysisfunction.civilservice.gov.uk/policy-store/writing-about-data/), [Department for Education](https://assets.publishing.service.gov.uk/media/67489b9d5ba46550018cebd8/Research_reports_guidance.pdf), and [GOV.UK evaluation guidance](https://www.gov.uk/guidance/use-your-results-evaluating-digital-health-products)); it does not prescribe one report structure for all prose. Apply the canonical decision, analysis, and option-comparison guidance in [Writing quality](./writing-quality.md#support-the-point).

**Hypothetical proposal, before:**

> Phase 1: Context. Phase 2: Observations. Phase 3: Analysis. Phase 4: Recommendation. The pilot was a transformative success that significantly improved the workflow. In the sampled teams, completion time fell from 14 days to 11 days.

**After:**

> Adopt the pilot for the next quarter. In the sampled teams, median completion time fell from 14 days to 11 days. The sample measured speed, not quality, so the recommendation covers speed only.

The revision puts the recommendation first, replaces phase scaffolding and an evaluative claim with the observed comparison, and names the limit that qualifies the decision. The figures are hypothetical; a real report should use its inspected evidence and keep findings, interpretations, and recommendations distinct.

## Reference And Explanation

Microsoft's [reference-documentation guidance](https://learn.microsoft.com/en-us/style-guide/developer-content/reference-documentation) and Google's [API-reference guidance](https://developers.google.com/style/api-reference-comments) concern software and API material; their fields are not a template for unrelated prose. Apply the canonical plain-claim and structure guidance to whether a lookup needs steps.

**Hypothetical field reference, before:**

> Step 1: Understand `retryLimit`. Step 2: Note that it is an integer. Step 3: Values range from 0 to 5. Step 4: The default is 0, which disables retries.

**After:**

> `retryLimit` is an integer from 0 to 5. The default is 0, which disables retries. A positive value allows that many retries after a timeout. Permission errors are not retried.

The revision removes steps that describe a lookup rather than a sequence, states behavior and boundaries directly, and keeps the exception findable. Include only behavior verified for the actual API; link to a tutorial for broader conceptual or procedural explanation when that better serves the reader.

## Placement And Layered Detail

Placement and layering are supporting concerns. The binding keep-or-split rule lives in [Writing quality](./writing-quality.md#keep-or-split-deliberately); this page does not restate it. Use that rule only after the main point is visible and the substance is complete.

**Hypothetical choice:** A public summary might state the principal finding and its material limitation, while a linked technical appendix explains sampling and calculations needed by specialist readers. If the added layer would not answer a distinct reader need, or would make a key qualification harder to find, keep the explanation together instead.
