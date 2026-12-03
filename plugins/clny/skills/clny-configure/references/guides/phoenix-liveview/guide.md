# Phoenix LiveView

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Choose a function component for rendering and a stateful component or LiveView only when it owns events, identity or lifecycle. Decide which state must survive reconnect or navigation and whether its owner is the URL, database or session. On mount, handle disconnected and connected phases, including subscription cleanup and duplicate notifications.

Trace events through server-side validation and authorization. For forms and uploads test a failed submission, stale state and a successful retry. Use the project's established markup and accessibility conventions. Prefer LiveView tests exercising rendered DOM and events; add a browser check when browser-only behavior such as a JavaScript hook or focus change carries the requirement.

Check route parameters and handle_params when back/forward navigation or deep links must restore state. Guard connected-only subscriptions and distinguish a PubSub notification from authorization to fetch or display the record. Test submit validation through the same event as the real form. For uploads, verify rejected entries and cleanup after cancellation. Local component libraries and UI frameworks carry their own version-specific contracts.
