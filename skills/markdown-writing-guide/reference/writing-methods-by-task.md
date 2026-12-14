# Writing Methods By Task

These before-and-after examples apply [Writing Quality](writing-quality.md) across four
common document types.

## Procedures

Lead with the goal and expected output; drop step numbers when there is no real sequence.

**Before:**

> To export a report, follow these steps. Step 1: Consider whether you need a CSV copy.
> Step 2: Run `tool export --format csv`. Step 3: The command writes `report.csv` in the
> current directory. Step 4: This step is optional if you only need the on-screen report.

**After:**

> To save a CSV copy, run `tool export --format csv`. It writes `report.csv` in the
> current directory. Skip this if you only need the on-screen report.

## Policies And READMEs

State the obligation once at the point of action, with its reason attached.

**Before:**

> Our onboarding process delivers a seamless, world-class experience. All contributors
> must run the setup check before opening a pull request. First complete the setup check.
> Next open the pull request. Remember: you must always run the setup check before
> opening a pull request.

**After:**

> Run the setup check before opening a pull request. It verifies the local toolchain and
> flags missing dependencies.

## Reports And Proposals

Put the recommendation first, pair it with the decisive evidence, and name material
limits once.

**Before:**

> Phase 1: Context. Phase 2: Observations. Phase 3: Analysis. Phase 4: Recommendation.
> The pilot was a transformative success that significantly improved the workflow. In the
> sampled teams, completion time fell from 14 days to 11 days.

**After:**

> Adopt the pilot for next quarter. In sampled teams, median completion time fell from 14
> to 11 days. Because the sample measured speed only, monitor defect rates during rollout.

## Reference And Explanation

Use plain prose or bullets for lookups instead of fake steps; surface exceptions directly.

**Before:**

> Step 1: Understand `retryLimit`. Step 2: Note that it is an integer. Step 3: Values
> range from 0 to 5. Step 4: The default is 0, which disables retries.

**After:**

> `retryLimit` is an integer from `0` to `5` (default `0`, retries disabled). Positive
> values retry after timeouts only; permission errors are never retried.
