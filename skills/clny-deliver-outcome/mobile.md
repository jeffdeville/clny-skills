# Open a work map on your phone

Use the HTTPS link in a browser on a phone connected to Tailscale. Bookmark the home page. It groups runs by project, with the newest checkpoints first and the three most recent completions above **Earlier runs**. Short IDs distinguish identical names. Switch projects or sessions from the menu on any page. **All projects** returns home.

**Awaiting input** means the coordinator recorded a pending question. **Open** means an assignment has no return. A closed run with outstanding checks or findings shows **Review needed**. **Completed** describes the recorded checks and grants no merge authority. **Restricted** hides the title and counts when part of the map is withheld. A failed verification leaves that run **Unavailable**.

Inside a run, **Open** shows assignments without a return. **Latest** locates the latest visible return. Tap a block to read the goal, reported result, remaining questions and evidence. Compare the checkpoint time with the update you are following. An open assignment can be paused.

Under **Ask about this work**, edit a question or choose a review. Check the included evidence and copy the request into the authorized project chat. Select and copy the text manually if the browser blocks clipboard access. The chat can then check the cited receipt and source revisions. Nothing is sent automatically. The viewer cannot record approvals, start workers or merge changes.

## Choose visible projects with clny-configure

Ask Configure to enable, rename, check or hide a specific project on this machine. Each checkout starts hidden. Only enable after confirming the owner permits the displayed name, all visible record content and links, the audience and local retention. Keep work out of this location if its rules require a private register, prohibit HTML or prevent disclosure to the phone.

For Configure, set `DELIVERY` to the installed directory containing [mobile_registry.py](mobile_registry.py) and `PROJECT` to the original absolute canonical checkout path. Use `pwd -P` in that directory. Read the current setting first. On explicit opt-in run the second command with the approved name and verify with the first command again. Enabling the same directory updates its name without duplicating the project.

```sh
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" status --project "$PROJECT"
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" enable --project "$PROJECT" --name "Library"
```

Configure, delivery and viewer must use the same local account and private directory. The default is `~/.clny/mobile`. To choose another approved private location, give all three the same absolute `CLNY_MOBILE_HOME`. Keep that directory accessible only to its owner. It holds a SQLite registry and separate run directories. A visible setting returns the name and the dedicated `runs` path. [New local sessions](journal.md#keep-the-replay-current) register there at a successful map checkpoint. There is no directory search or import of past journals. A project appears on the phone once it has a registered run.

To hide a project, use its original canonical path even if it moved. Read back `visible: false` and verify that the project and bookmarked runs disappear on refresh. Revocation removes the registration entries and keeps the journals under their existing retention rules. Enabling again starts with a fresh directory. Old bookmarks stay invalid.

```sh
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" disable --project "$PROJECT"
```

## Start a private session

**Upgrading from the earlier preview** — Stop any previous viewer and verify its Serve route has closed before relying on Configure. Older processes keep serving their original paths until stopped.

1. Use a trusted, user-owned machine running Tailscale with HTTPS and MagicDNS enabled. Connect the phone under the same Tailscale login. Confirm the tailnet policy permits the connection on an unused HTTPS port. Check existing routes with `tailscale serve status`. Keep existing services in place. Never use Funnel.
2. Check the [recovery procedure](recovery.md) and independent receipt. Each run needs its original `records/index.json`, `decisions/`, `checkpoint.md` and any applicable review, pins and adopted controls. An exported HTML file alone cannot be verified.
3. From the installed Deliver Outcome directory, start one viewer for all enabled projects. The same URL picks up new sessions without a restart.

```sh
uv run --offline --no-project python -B mobile.py --port 14447
```

Optionally limit the viewer to named registered runs with repeated options like `--run catalog "Library catalog" /path/to/session/records`. An alias cannot add access. Keep labels and IDs safe for the phone.

On macOS, if the CLI is outside PATH, add `--tailscale /Applications/Tailscale.app/Contents/MacOS/Tailscale`. Keep the command running. Open the private URL printed by Serve on the phone. Verify the selected label and compare its checkpoint with the host. With that alias, a link ending in `/#run=catalog&block=speed` opens that block. Use `assignment` for a report. URL-encode identifiers and share links only with authorized readers.

4. Stop with Control-C, check Serve status again and verify the URL stops working. If the host sleeps or disconnects the phone loses access. Restart from the same command after checking the records. If a route remains, confirm it belongs to this session before using `tailscale serve --https=14447 off` for that port alone. Avoid resetting other services.

## What the phone can see

[Serve](https://tailscale.com/docs/features/tailscale-serve) terminates HTTPS and supplies the caller identity. The viewer listens only on a temporary loopback port and requires the expected host and the Tailscale login of the machine owner. Other processes on the same computer can forge local headers. Use a trusted host. Do not expose the backend through a second proxy. HTTPS names can appear in certificate transparency logs. Use a device name suitable for that exposure.

The viewer reads the [work map projection](work-map.md#what-status-only-protects) for each requested checkpoint. It drops hidden assignments and local report paths. It serves a fixed interface and JSON, never a journal directory or arbitrary saved HTML. This costs a running process and a verified read on refresh. Static hosting alone cannot check the current journal, suppress newly restricted entries or check the viewer's identity.

The page rechecks every 30 seconds while visible and when you return. It keeps a draft question in memory through a temporary disconnect for the same work. Changing blocks, losing access or closing the page clears it. Use **Refresh** to check sooner. The snapshot records the last checkpoint. It cannot confirm live worker activity or the latest state on the tracker. Follow [project reconciliation](tracking.md) before acting. Already seen or copied text cannot be retracted.

If access fails, check Tailscale connectivity, the signed-in account, the host and the Serve route. If a run is unavailable during a checkpoint, retry after its writer finishes. Check the run with the local recovery procedure if the problem persists. A moved or replaced run needs a new session. Never repeat work or overwrite history to fix the display.
