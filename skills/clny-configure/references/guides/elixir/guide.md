# Elixir and OTP

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Trace the public operation, its spec and a real caller. Use a named value when several fields form one domain identity or when a callback mixes state, caller reply and execution controls. Validate external data at its owning boundary. Review concrete success and error shapes, especially public bare maps and open-ended callbacks. An explicit protocol signature and a clear pure constructor may merit their full argument list. See [naming and caller complexity](../naming/guide.md).

Introduce a process for a runtime responsibility such as serialization, resource ownership or fault isolation. Explain what survives its death. Check supervision, bounded calls and backpressure where the process crosses an application boundary. Exercise the caller-visible outcome after a crash or retry. For Mox, SQL Sandbox or other process-scoped resources, trace ownership before disabling concurrent tests. Document non-obvious expiry, replay, exceptions and side effects beside the public function.

Every Colony Elixir project uses Arena for test isolation. Declare it in the Mix project and establish case ownership before starting mutable collaborators. Keep pure functions independent of Arena. A real socket request runs outside the test process and does not inherit its Arena context. Give the listener and its dependencies an explicit per-case owner or launch an isolated application process.

Keep build-time settings in config/config.exs and launch inputs in config/runtime.exs. Select the environment with config_env(). Fetch required inputs at startup, document defaults and optional inputs, validate them at the owning boundary and pass the values to consumers. Keep real secrets out of builds and example configuration.

A team adopting the Credo arity advisory can use FunctionArity with max_arity 5 and exit_status 0. Trace a changed caller when a passing run emits the diagnostic. Multiple clauses can represent one decision. Use the project's configured threshold, formatter and test command. Coverage checks report improvements and leave tracked floors, the index and Git history untouched. Raise a floor in a separately reviewed change. Consult [boundaries](../elixir-boundaries/guide.md) for cross-owner calls and [LiveView](../phoenix-liveview/guide.md) for connected UI.

Optional source assets include checks for [function length](assets/function_length.ex), [module length](assets/module_length.ex), [nested flow](assets/no_nested_control_flow.ex) and [map params](assets/no_bare_map_params.ex), a [boundary surface task](assets/boundary_surface.ex) and a [coverage ratchet](assets/coverage-ratchet.sh). Evaluate their outputs, dependencies and costs against project requirements before adopting or installing one.
