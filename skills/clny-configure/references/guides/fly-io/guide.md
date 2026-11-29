# Fly.io deployments

Apply the [adoption rules](../adoption.md) and the local decisions for this scope.

Trace routing to the intended Machine, process group and region. Distinguish waking a stopped Machine from provisioning a replacement. Review health checks, concurrency, shutdown and persistent volume attachment. A single regional volume does not supply failover or a verified backup.

Read the project's Fly configuration and recovery commands. Verify a cold start and the observable result of replacement when lifecycle behavior changes. Check the previous release, volume restore and routing assumptions before a rollout. Installation of credentials, billable infrastructure and deployment are separate project decisions.

Compare each health check's path and startup grace with the process that actually serves it. Check whether its dependencies reflect readiness to serve this operation. Measure graceful drain against the longest authorized in-flight operation. Distinguish traffic routing, service autoscaling and app-level work queues when diagnosing a cold request. A region failover plan needs a compatible application image, data access and a tested recovery path.
