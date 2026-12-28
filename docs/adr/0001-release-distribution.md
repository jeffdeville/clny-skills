# Deliver reviewed releases through a Git marketplace

Jeff approved release on merge for shipped changes on 2026-12-03. Both client probes picked up the second Git marketplace revision during ordinary use and resolved a relative skill reference. Use the clients’ own cache and update mechanisms. A scheduled checkout pull would introduce a per-machine service and could expose development changes to users.

One suite version applies to all skills and both host manifests. Git holds the reviewed instructions, manifests and migration advice. GitHub tags the source merge and publishes its changelog entry. The separate `marketplace` branch then exposes the two catalog manifests and the complete package. That extra ref lets an interrupted publication leave clients on the previously published package. It also preserves skill file modes and relative paths without storing a second copy on main.

claude.ai documents only a repository name when a person adds a marketplace to their account, and main holds the publishing sources in a subdirectory. A small catalog at the root of main therefore points to the package on the `marketplace` branch. A sync triggered by the merge can run before publication finishes and pick up the previous release. Use **Check for updates** on claude.ai after a release if the account copy lags.

Each client controls install scope, refresh and activation timing. Each project owns the marker for the last configuration it satisfied. Reconsider distribution if an ordinary fresh session stops discovering new packages, or a supported consumer requires an update deadline independent of client use. See the [client proof](../../evals/client-walkthrough/marketplace-updates.md) and [release recovery procedure](../../CONTRIBUTING.md#publish-and-recover-a-release).
