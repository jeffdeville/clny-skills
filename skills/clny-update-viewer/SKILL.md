---
name: clny-update-viewer
description: >-
  Check or update an existing private CLNY work map viewer on this Mac after a skills upgrade. Use for an outdated Tailscale phone view, missing executive briefs after an upgrade, or a viewer update notice. Preserve the account, address, port, registry and project access.
metadata:
  version: "0.20.1"
  status: draft
---

# Update the work map viewer

**Where this fits.** A standalone maintenance step after upgrading the suite on a host that already serves work maps. [Configure](../clny-configure/SKILL.md) owns project visibility. [Deliver Outcome](../clny-deliver-outcome/mobile.md) owns installation and registration. Those operations and publishing new runs are outside this update.

## Check the host

1. Identify the requested machine and trusted installed release. Use the [sibling helper](../clny-deliver-outcome/mobile_service.py) from that same package. Check its skill version against this one and the [viewer notices](../clny-configure/references/changelog.md). Resolve stale clients, multiple installations or a possible downgrade before replacing files. A project's charter version cannot tell you which viewer is running.
2. For the signed-in macOS user, run the first command below from the installed `clny-deliver-outcome` directory. Check the original private HTTPS address, Tailscale login and any approved checkpoint available for comparison. Keep identities and records local. For a check-only question, compare the helper's `FILES` to the installed copies read-only, report any difference and stop. Missing briefs can also mean an unregistered run, an older journal or a withheld review.
3. If the job is absent, leave it absent. For a confirmed [foreground viewer](../clny-deliver-outcome/mobile.md#start-a-private-session), only restart on request and only with the known original invocation, environment, port, identity and every `--run` restriction. Stop that process cleanly, check the route has closed, and run the updated sibling `mobile.py` with those settings. If any are unknown, stop. Never convert a foreground process to a login item as part of an update.

## Refresh an existing login item

An explicit request to update this host authorizes a brief interruption. A release notice, project upgrade or status question alone grants no restart authority. Use the second command only for an authorized update of a running managed viewer. Then repeat the first command.

```sh
uv run --offline --no-project python -B mobile_service.py status
uv run --offline --no-project python -B mobile_service.py update
```

The helper checks the receipt and account, skips identical files, stages the viewer under the saved interpreter and reloads the existing job. Keep the same permissions and registry. Never use sudo, reset Serve, enable Funnel, reinstall under defaults or copy a journal to make a missing run appear.

On failure, follow [interrupted update recovery](../clny-deliver-outcome/mobile.md#remove-or-update-the-service). Preserve both copies on uncertain results. Check the actual job and route before retrying. Report a restored old viewer as a failed update.

## Verify

Compare the installed files with the release and check the original private URL with normal Tailscale authentication. Confirm it serves CLNY and the updated browser assets. Compare an already permitted run and checkpoint if available. For a current reviewed brief, check **Executive brief**, **Evidence** and **Discuss this**. Never enroll another run for testing. Report files, job, route and phone verification separately, identifying any unverified step. A running job alone cannot establish that the phone works.
