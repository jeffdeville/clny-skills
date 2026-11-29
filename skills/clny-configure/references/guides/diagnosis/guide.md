# Diagnose a reported failure

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

**Default on adoption.** Recover the actual failing input, state and environment with the project's disclosure controls. Reproduce the symptom at a real boundary and choose a nearby working control. State at least one credible alternative explanation for a consequential failure, then obtain evidence that distinguishes it. Trace the first invalid state and why the existing check allowed it. Record unknowns and sources you could not inspect.

After a repair, verify the original path and control and check whether earlier data, partially completed jobs or cached state still need recovery. Preserve the difference between confirmed cause, observed user impact and proposed product behavior. An intermittent failure may need an instrumented observation before a reliable reproduction exists.

**Review question.** What evidence would disprove the explanation and what would a recurrence look like? A threshold increase, added retry or ignored exception needs evidence about the underlying failure and effect on users.
