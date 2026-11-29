# Kubernetes delivery

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Identify the controller, workload identity, configuration source and recovery owner. Choose the simplest workload shape that supports the required lifecycle. Review readiness during rollout, termination and in-flight requests, resource requests/limits and storage identity. Verify RBAC and secret boundaries through the exact service account.

Inspect rendered manifests and the proposed diff in the authorized environment. For a failing rollout, distinguish scheduling, image, configuration and application failures using deployment status, pod events and previous logs. Establish a rollback route before a destructive change. The delivery tool, state backend, namespace conventions and permission to deploy belong to the project.

When replacing a workload, inspect rollout surge and disruption budgets against available capacity. Check how a pre-stop hook, application drain and the grace period interact. For an image or configuration rollback, verify compatibility with persisted schema and configuration; reverting the manifest alone may not restore service. Review chart values and rendered changes before a release. Choose StatefulSets when stable identity or per-instance storage is part of the contract.
