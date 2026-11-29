# Naming and caller complexity

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Use when reviewing a public contract, positional arguments, a callback, a returned capability or an operation with materially different callers. **Review question.** Ask **what relationship the caller has to remember**. Read one caller through the result. Name adjacent same-typed values by role when swapping them changes the operation. Derive a storage key from the same identity its contents describe when both must agree.

For a retry, point to the effect that can repeat, the state actually committed, the reply, and the point of authorization. An operation name must describe an outcome true for both its read and write callers. Keep the explicit retry counter or row constructor whose inputs are straightforward to trace. A passing check can still report a length or arity advisory. Trace the changed call through its callback and result to see whether a caller must remember a relationship that the signature hides. The review result should identify the relationship that became easier to see, or explain why the original call reads clearly.
