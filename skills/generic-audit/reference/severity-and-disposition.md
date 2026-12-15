# Severity And Disposition

Assign every finding one severity level based on **real operational/business impact**, **plausibility/exploitability**, and **reversibility**, then derive the overall report disposition mechanically from the verified findings and coverage state.

## Severity Rubric

- **`Critical`:** Immediate, severe, or irreversible failure or exposure—active data loss/corruption, unauthenticated remote compromise or credential leak, broken production service/pipeline with no workaround, or direct violation of a hard safety/compliance invariant. Blocks release or sign-off unconditionally.
- **`High`:** Material defect or violation of a binding requirement that causes frequent failures, significant blast radius, privilege/boundary weakness, silent bad output, or broken recovery path under realistic conditions. Blocks sign-off unless explicitly waived by the owner.
- **`Medium`:** Real defect or non-trivial gap under bounded or edge conditions, degraded maintainability/observability, incomplete error handling, or partial requirement drift with a viable workaround. Should be fixed, though may not block depending on risk tolerance.
- **`Low`:** Minor defect, stale non-critical documentation, small inconsistency, or hardening improvement with minimal operational impact.
- **`Informational`:** Non-defect observation, verified caveat, or optional improvement note. Does not indicate a failure.

## Severity Calibration Checks

Before finalizing a finding's severity, check two adjustments:

- **Silent failure upgrade:** A bug or misconfiguration that corrupts data or drops work *silently* (returning exit 0 or no alert) is usually one tier more severe than an equivalent bug that fails loudly and stops.
- **Mitigated exposure downgrade:** If an independent, verified control reliably prevents exploitation or impact (for example, an unauthenticated service bound strictly to `127.0.0.1` on a single-user host), note the mitigating control explicitly and calibrate severity to the *residual* exposure—never rate theoretical worst-case impact while ignoring verified controls.

## Overall Disposition Rules

Apply precedence strictly (`INCOMPLETE` > `FAIL` > `PASS WITH FINDINGS` > `PASS`):

- **`INCOMPLETE`:** Required target artifacts, hosts, or criteria were inaccessible, missing, or drifted mid-audit so material audit criteria could not be verified. Never mask incomplete coverage as `PASS`.
- **`FAIL`:** One or more confirmed `Critical` or `High` findings exist (or multiple `Medium` findings combine to violate a core binding requirement).
- **`PASS WITH FINDINGS`:** No `Critical` or `High` findings exist, core criteria are verified, and one or more `Medium`, `Low`, or `Informational` findings or non-blocking caveats are recorded.
- **`PASS`:** All in-scope binding criteria were directly verified with zero confirmed defects (`Critical`, `High`, `Medium`, or `Low`), and no material verification blind spot undermines the verdict.

*(Note: An audit disposition records the verified state of the audited snapshot only. It does not execute remediation or grant separate deployment/change approval.)*
