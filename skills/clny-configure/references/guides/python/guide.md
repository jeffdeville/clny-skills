# Python interfaces and runtime

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Apply to maintained Python components. Find the supported interpreter range, project metadata, entry point, dependency lock and CI commands before editing. Use the local packaging convention. For import failures inspect the built distribution, environment and module resolution before adding a search-path workaround.

Use a Protocol or explicit interface when a caller needs independently replaceable implementations. Keep simple private duck-typed collaborators small. Narrow incoming data at the boundary and preserve meaningful exceptions. For async tasks identify cancellation, resource cleanup and who observes background failures. Review what a retried importer persists and which effects repeat. Use a discriminated case or named record where it clarifies ambiguous data.

Run a focused public-entry-point check. For distributed packages, inspect or install the built artifact in an isolated environment. Use the project's chosen type checker, linter and package manager. An internal utility changing no packaging behavior can use its ordinary local verification route.

For a missing import, compare the failing interpreter and working directory with the installed wheel's package contents. A module present in the checkout can be absent from the wheel. For a resolver failure inspect declared dependency ranges and build isolation before changing import code. For library boundaries, document public re-exports, prefer a narrow return type and avoid leaking a vendor exception where callers depend on domain errors. Use a thin adapter for blocking I/O and check that an async caller does not silently block the event loop. Build backend, checker, coverage floor and package layout are independently adoptable project choices.
