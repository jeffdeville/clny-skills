# Interactive web experiences

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Start with the user's task and the information or action they need next. Review loading, empty, error, success and interrupted states. Keep navigation, labels and keyboard focus meaningful across transitions. Use semantic controls and accessible names; exercise keyboard paths and assistive-technology behavior where relevant.

Verify actual rendered output at supported viewport sizes, including long content, errors, reduced motion and a return visit where state is expected to persist. Record the triggering sequence and what the user observed. A cosmetic change does not automatically warrant a new browser testing service or analytics vendor.

Trace one keyboard-only journey from its entry point to completion. Check the visible focus target when a dialog opens, when it closes and when a destructive action removes the focused row. For async failures preserve user input and give the user a recoverable action. Verify labels and status announcements in context. Reproduce clipping using a real long value and the narrowest supported width. Use the project's design tokens and verify text contrast and non-color error cues on the rendered surface.
