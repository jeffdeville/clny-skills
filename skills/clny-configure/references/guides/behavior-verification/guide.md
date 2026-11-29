# Verify a changed behavior

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

**Default on adoption.** For an observable behavior change, exercise the intended entry point on the old implementation. Show that the new case fails for the intended reason, make the smallest complete behavior change, then rerun both the case and a working control. When a client response can be lost, include the state after retry and the external effect count. Preserve evidence of which checks the implementer actually ran.

For a behavior-preserving refactor, establish a passing baseline. Characterize an untested consequential outcome if needed, then confirm the same observable result after restructuring. A test that passes before the proposed fix may reveal that the behavior already exists, the fixture misses the failure, or the expectation is too weak. Investigate before claiming correction. If a baseline is unavailable, record the limitation and use a discriminating comparison where feasible.

**Review question.** Which observation would change the conclusion? An existing green suite may never exercise the changed caller. If a fixture demonstrates only part of a software feature, inspect the production entry point for limits such as a single-item cap and check whether the advertised scope is reachable there. A docs-only change can be verified by following a link, a procedure or a reader decision. Project guidance determines test commands, CI requirements, costs and retained evidence.
