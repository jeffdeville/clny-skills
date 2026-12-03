# Kubernetes controllers in Go

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Start with the managed resource, desired state and ownership. Make reconcile converge on observed state after any interrupted step. Compare patch and status ownership, generation checks, finalizers, watch predicates and requeue behavior. External create and delete operations need an identity that survives retries. Record actionable Conditions without producing a write loop.

Exercise create, stable second reconcile, deletion and a transient conflict through the project's controller tests. Verify permissions cover required operations at the intended scope. Use [Go](../go/guide.md) where adopted. Operator tooling and availability tiers remain project choices.

Compute desired children and domain Conditions from the spec and observed children before applying differences. A deleted parent can yield a successful empty result. Reconcile finalizers against actual external cleanup before removing them. Include observed generation when reporting conditions so a reader can distinguish readiness for a prior spec. Use requeue timing for an expected future observation and the controller's retry behavior for a transient failure.
