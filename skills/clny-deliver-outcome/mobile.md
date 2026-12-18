# Open a work map on your phone

Use the HTTPS link in a browser on a phone connected to Tailscale. Pick a run. **Open** shows assignments without a return. **Latest** locates the latest visible return. Tap a block to read the goal, reported result, remaining questions and evidence. Compare the checkpoint time with the update you are following. An open assignment can be paused.

Under **Ask about this work**, edit a question or choose a review. Check the included evidence and copy the request into the authorized project chat. Select and copy the text manually if the browser blocks clipboard access. The chat can then check the cited receipt and source revisions. Nothing is sent automatically. The viewer cannot record approvals, start workers or merge changes.

## Start a private session

1. Use a trusted, user-owned machine running Tailscale with HTTPS and MagicDNS enabled. Connect the phone under the same Tailscale login. Confirm the tailnet policy permits the connection on an unused HTTPS port. Check existing routes with `tailscale serve status`. Keep existing services in place. Never use Funnel.
2. Choose only runs whose **visible content**, including free text, issue links, evidence and identifiers, is permitted on those devices. Check the [recovery procedure](recovery.md) and independent receipt first. Each run needs its original `records/index.json`, `decisions/`, `checkpoint.md` and any applicable review, pins and adopted controls. An exported HTML file alone cannot be verified. Do not add any automatic directory discovery.
3. From this installed skill directory, use a unique short ID, a reader-safe label and the absolute records path. Substitute your paths. Repeat the run option for each permitted map.

```sh
uv run --offline --no-project python -B mobile.py --port 14447 \
  --run catalog "Library catalog" /path/to/catalog/records \
  --run inventory "Inventory" /path/to/inventory/records
```

On macOS, if the CLI is outside PATH, add `--tailscale /Applications/Tailscale.app/Contents/MacOS/Tailscale`. Keep the command running. Open the private URL printed by Serve on the phone. Verify the selected label and compare its checkpoint with the host. A link ending in `/#run=catalog&block=speed` opens that block. Use `assignment` for a report. URL-encode identifiers and share links only with authorized readers.

4. Stop with Control-C, check Serve status again and verify the URL stops working. If the host sleeps or disconnects the phone loses access. Restart from the same command after checking the records. If a route remains, confirm it belongs to this session before using `tailscale serve --https=14447 off` for that port alone. Avoid resetting other services.

## What the phone can see

[Serve](https://tailscale.com/docs/features/tailscale-serve) terminates HTTPS and supplies the caller identity. The viewer listens only on a temporary loopback port and requires the expected host and the Tailscale login of the machine owner. Other processes on the same computer can forge local headers. Use a trusted host. Do not expose the backend through a second proxy. HTTPS names can appear in certificate transparency logs. Use a device name suitable for that exposure.

The viewer reads the [work map projection](work-map.md#what-status-only-protects) for each requested checkpoint. It drops hidden assignments and local report paths. It serves a fixed interface and JSON, never a journal directory or arbitrary saved HTML. This costs a running process and a verified read on refresh. Static hosting alone cannot check the current journal, suppress newly restricted entries or check the viewer's identity.

The page rechecks every 30 seconds while visible and when you return. It keeps a draft question in memory through a temporary disconnect for the same work. Changing blocks, losing access or closing the page clears it. Use **Refresh** to check sooner. The snapshot records the last checkpoint. It cannot confirm live worker activity or the latest state on the tracker. Follow [project reconciliation](tracking.md) before acting. Already seen or copied text cannot be retracted.

If access fails, check Tailscale connectivity, the signed-in account, the host and the Serve route. If a run is unavailable during a checkpoint, retry after its writer finishes. Check the run with the local recovery procedure if the problem persists. A moved or replaced run needs a new session. Never repeat work or overwrite history to fix the display.
