# Naming and caller complexity

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Use when reviewing a public contract, positional arguments, a callback, a returned capability or an operation with materially different callers. **Review question.** Ask **what relationship the caller has to remember**. Read one caller through the result. Name adjacent same-typed values by role when swapping them changes the operation. Derive a storage key from the same identity its contents describe when both must agree.

For a retry, point to the effect that can repeat, the state actually committed, the reply, and the point of authorization. An operation name must describe an outcome true for both its read and write callers. Keep the explicit retry counter or row constructor whose inputs are straightforward to trace. A passing check can still report a length or arity advisory. Trace the changed call through its callback and result to see whether a caller must remember a relationship that the signature hides. The review result should identify the relationship that became easier to see, or explain why the original call reads clearly.

## Read a whole function

For every new or materially changed function, read the entire body, including unchanged lines. Can you describe its steps in order at a single level of abstraction? When a coordinator switches from a domain action to interpreting a storage result or resetting bookkeeping state, find the operation that owns that detail. Extract it if doing so makes the sequence clearer. Keep a short calculation or branch inline when it already reads at the same level as its neighbors. Wrapping each conditional in a helper only moves the reading effort.

Check locals and parameters in that same pass. When two concepts in scope could both be called an “execution”, name the specific one, such as `job_execution` in a function managing a scope execution. Use a role such as `handled_job` when it tells the reader which lifecycle stage matters. A short name is enough when its meaning is unambiguous. In review, identify the precise shift in abstraction or the two meanings a reader could confuse.

## Introducing a term

When naming a concept in code, look for the words its callers and maintainers already use. If a familiar phrase accurately describes it, use that phrase. For example, a worker that saves a download temporarily can call the location its download directory and the contents its downloaded files. Calling both a “spool” leaves the reader to infer which one an operation affects.

When a new term earns its place, say what distinction it captures at the first durable place a reader meets it, such as the public interface or component guide. Use the same term for the same concept in code, tests and operator-facing guidance. Keep established domain terms when they convey that distinction precisely.
