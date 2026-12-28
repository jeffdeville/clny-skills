# Open a work map on your phone

Use the HTTPS link in a browser on a phone connected to Tailscale. Bookmark the home page. It groups runs by project, with the newest checkpoints first and the three most recent completions above **Earlier runs**. Short IDs distinguish identical names. Switch projects or sessions from the menu on any page. **All projects** returns home.

**Awaiting input** means the coordinator recorded a pending question. **Open** means an assignment has no return. A closed run with outstanding checks or findings shows **Review needed**. **Completed** describes the recorded checks and grants no merge authority. **Restricted** hides the title and counts when part of the map is withheld. A failed verification leaves that run **Unavailable**. **Checking** means a large run is still being verified. The rest of the list stays usable and the page collects the result by itself.

When a run has a reviewed **Executive brief**, it appears above the timeline. When the brief includes judgment forks, weigh in on each fork (or select **Show agent recommendation & review**) before seeing the agent's choice, rationale, switch trigger, rework cost, recommendation, review verdict and timeline result summaries. Fork picks stay in memory only, survive screen lock and failed refreshes on the same checkpoint, and clear when you close the page, lose access or move to a different checkpoint. A disputed brief or one pending review keeps a closed run in **Review needed**; use `awaiting_input` when the coordinator is waiting on fork decisions. A pending brief hides the old account. Restricted runs omit the entire brief. Older runs still open on their timeline.

Tap **Evidence** below a claim, judgment fork or blind spot to read its block. **Discuss this** opens a copy-only question for that exact item, run, block and checkpoint (collapsing the block account and reports while a fork is unpicked). If the checkpoint changes, return to **Work map** and choose the item again.

Inside a run, **Open** shows assignments without a return. **Latest** locates the latest visible return. Tap a block to read the goal, reported result, remaining questions and evidence. Compare the checkpoint time with the update you are following. An open assignment can be paused.

Under **Ask about this work**, edit a question or choose a review. Check the included evidence and copy the request into the authorized project chat. Select and copy the text manually if the browser blocks clipboard access. The chat can then check the cited receipt and source revisions. Nothing is sent automatically. The viewer cannot record approvals, start workers or merge changes.

## Choose visible projects with clny-configure

Ask Configure to enable, rename, check or hide a specific project on this machine. Each checkout starts hidden. Only enable after confirming the owner permits the displayed name, all visible record content and links, the audience and local retention. Keep work out of this location if its rules require a private register, prohibit HTML or prevent disclosure to the phone.

For Configure, set `DELIVERY` to the installed directory containing [mobile_registry.py](mobile_registry.py) and `PROJECT` to the original absolute canonical checkout path. Use `pwd -P` in that directory. Preserve the exact spelling, including capitalization. If the same directory appears under another name, use the original path reported by Configure to check or revoke its setting. Read the current setting first. On explicit opt-in run the second command with the approved name and verify with the first command again. Enabling the same directory updates its name without duplicating the project.

```sh
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" status --project "$PROJECT"
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" enable --project "$PROJECT" --name "Library"
```

Configure, delivery and viewer must use the same local account and private directory. The default is `~/.clny/mobile`. To choose another approved private location, give all three the same absolute `CLNY_MOBILE_HOME`. Keep that directory accessible only to its owner. It holds a SQLite registry and separate run directories. A visible setting returns the name, a `grant` identifying this permission and a `runs` path for optional managed storage. [New local sessions](journal.md#keep-the-replay-current) can also stay in any trusted local directory outside the viewer’s private directory. There is no scan or bulk import. A project appears on the phone once it has a registered run.

To hide a project, use its original canonical path even if it moved. Read back `visible: false` and verify that the project and bookmarked runs disappear on refresh. Revocation removes the registration entries and keeps the journals under their existing retention rules. Enabling again starts with a fresh directory. Old bookmarks stay invalid.

```sh
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" disable --project "$PROJECT"
```

## Register a journal in place

Tell Deliver Outcome which approved run to show. For example, “Keep the Library trial where it is and show its work map on my phone.” The coordinator checks the current Configure setting, project rules and journal. Use a trusted directory and parent controlled by the local user. Recovery reads the original journal, its decision history, independent receipts and applicable files such as a parent checksum manifest. A saved HTML page alone is insufficient.

For a new run outside managed storage, use the normal [checkpoint command](journal.md#keep-the-replay-current) with the current grant scoped to that command. Set `GRANT` from Configure's `status` response and `RECORDS` to the canonical absolute directory containing the index. This example opens a new original journal with an index already prepared.

```sh
CLNY_PROJECT_ROOT="$PROJECT" CLNY_MOBILE_GRANT="$GRANT" \
  uv run --offline --no-project python -B "$DELIVERY/replay.py" \
  "$RECORDS/index.json" "$RECORDS/../replay.html" \
  --history "$RECORDS/decisions" --head start --record "Open the trial" --check
```

Save the printed History head in `checkpoint.md` as usual, including when open work causes exit 1. The phone can verify the run once that receipt is saved. Do not export the grant globally. Later successful checkpoints and approved map refreshes from the same checkout automatically update this pointer. Set `CLNY_PROJECT_ROOT` on those commands if running elsewhere. Read-only inspection never enrolls a run.

For an **existing** approved journal, first compare the independently saved `HEAD_RECEIPT` with [recovery](recovery.md). Then use the following command. It works with original and adopted journals without appending a decision or touching the journal.

```sh
uv run --offline --no-project python -B "$DELIVERY/mobile_registry.py" register \
  --project "$PROJECT" --grant "$GRANT" --records "$RECORDS" --head "$HEAD_RECEIPT"
```

Check the returned `mobile` ID against the home screen and compare the checkpoint. The same path keeps the same ID across updates. A moved or replaced directory requires separate verification. The registry recognizes a directory by its path and inode, and a journal also by its first checkpoint. The disk's device number is ignored because macOS can change it at restart. The viewer records the new number when it starts, so runs pinned to an older writer can register again. Disable the project to withdraw all of its pointers. Only enroll an old run under a new grant with renewed permission.

### How registration reaches the viewer

The [client](mobile_registration.py) calls `POST /v1/runs` over a Unix socket accessible only to the local account. The viewer owns the socket. The phone has no registration route. Only the canonical paths, grant, journal identity and checkpoint hash cross the socket. The [registry](mobile_registry.py) checks the project and latest decision before committing the pointer to SQLite. The reader verifies the journal again before showing content.

A single local registry also supports offline work. If the viewer is stopped, local sockets are unavailable or a reply is lost, the writer uses the same transaction directly. An explicit rejection stays rejected. A later viewer sees committed pointers on refresh. If registration fails, check the grant, checkout and receipt before retrying registration. Never replay the underlying work to fix the display.

Upgrade both the writing tools and viewer. An older viewer still reads its original managed sessions and cannot show external pointers. Use [clny-update-viewer](../clny-update-viewer/README.md) from the updated package. Rolling back the viewer leaves the new pointers dormant. Disable the project first if those permissions must be withdrawn.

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

## Run at login on a Mac

Choose this optional service when the viewer should survive closing a terminal. Install it separately on each approved Mac as the signed-in user without sudo. It starts immediately and runs while that user is logged in and the Mac is awake. On a managed laptop, first check that installing a login item and accessing work data from the phone are permitted. Use the [private session checks](#start-a-private-session) first, then stop the foreground viewer and confirm its port is free.

From the installed Deliver Outcome directory run the [service helper](mobile_service.py) with a stable Python installation. It uses the Tailscale CLI on PATH or in the standard application bundle. For another location add `--tailscale /absolute/path/to/tailscale` to install.

```sh
uv run --offline --no-project python -B mobile_service.py install --port 14447
uv run --offline --no-project python -B mobile_service.py status
```

Verify the printed address on the phone against a permitted checkpoint. Log out and back in when convenient and verify again. A loaded or running job alone cannot prove connectivity. Check the login item in macOS System Settings, `tailscale serve status`, the owner account and the phone. A delayed Tailscale start can take another minute for launchd to retry.

### Switch between laptops

Bookmark each computer's [MagicDNS address](https://tailscale.com/docs/features/magicdns) separately. For example, use `https://personal.example.ts.net:14447/` and `https://work.example.ts.net:14447/`. Both computers can use the same port. Choose another unused port on either if needed. Each bookmark opens only that machine's configured projects. The viewer never copies work between hosts. On separate tailnets, [switch accounts](https://tailscale.com/docs/features/client/fast-user-switching) on the phone to match the laptop's Tailscale login. Tagged machines are unsupported.

### Remove or update the service

Run [clny-update-viewer](../clny-update-viewer/SKILL.md) on this host after upgrading the skills. The existing login item keeps its port, interpreter, Tailscale identity and registry. Updating briefly stops the job when files differ. The helper first checks the new copy with the pinned interpreter.

```sh
uv run --offline --no-project python -B mobile_service.py status
uv run --offline --no-project python -B mobile_service.py update
uv run --offline --no-project python -B mobile_service.py status
```

Verify the original HTTPS bookmark, served assets and a permitted checkpoint on the phone. A rejected restart with confirmed shutdown attempts to restore the previous copy. If status reports an interrupted update, stop and inspect the job, receipt, Serve route and `~/Library/Application Support/CLNY/mobile-update/` with the machine owner. An active update may own that directory. Preserve any `previous` and `candidate` copies. Confirm which copy is running before further action. With the job confirmed unloaded and route closed, a verified `previous` matching the original plist can be moved back to `mobile` after setting any replacement aside. Bootstrap only the matching original plist. Verify the restored service before retiring the pending directory. Never blindly retry or uninstall during recovery.

For removal use the separate command below.

```sh
uv run --offline --no-project python -B mobile_service.py uninstall
```

Verify the job is absent with `status` and check the route is closed. Uninstall keeps project settings and journals. To change project visibility use [Configure](#choose-visible-projects-with-clny-configure). To change port, registry location, account, hostname or runtime, uninstall first. Recheck visibility and authority before installing from the desired release. The job checks the original login and address at each launch. Stop it before switching the laptop's account.

The per-user LaunchAgent `~/Library/LaunchAgents/dev.clny.work-maps.plist` supervises the same foreground proxy with throttled retries. It pins the Python and CLI paths, the private mobile directory and a copy of the viewer files in `~/Library/Application Support/CLNY/mobile/`. This keeps the running viewer independent of plugin cache cleanup. Reinstall after replacing its interpreter or CLI. Use the foreground session for temporary access or if login items are unavailable.

After an interruption, check status and Serve before retrying. A saved plist can start on the next login. A failed bootstrap can leave a loaded job or an incomplete copy. Run uninstall to reconcile the managed files, then verify shutdown. If the paths, receipt or loaded origin disagree, inspect that specific job with the machine administrator. Preserve unrelated jobs, routes and records.

## Read an interactive report

Choose a run, then tap a title under **Reports**. Filters, expandable sections and in-page links work inside the report. File links stay on the computer. Tap **Work map** to return. Bookmark the page with the run and report in its fragment. A modern browser must send same-origin iframe fetch metadata. If the frame reads **Unavailable**, check browser support, return to the map and verify the checkpoint and approval.

### Approve one report on the host

Register the journal first. A journal registration alone never publishes a report. Get permission for the specific contents, scripts and title. Review the complete file including embedded data against the intended private audience and all holds. Only approve trusted self-contained UTF-8 HTML5 with local display logic. Reject active navigation, refresh directives, remote assets, forms, external requests, WebRTC, untrusted scripts and dependencies on withheld work. Check the reviewed bytes against the SHA-256 binding in the recorded work map and the checkpoint against the independent receipt.

From the matching Deliver Outcome directory, use the registered run ID (the registration field in the run response), a plain filename in records and the verified values. The file must be a visible change source up to 8 MiB. The helper prints a bookmark fragment for the login viewer. For a foreground session use its configured run alias in the fragment.

```sh
uv run --offline --no-project python -B mobile_reports.py approve \
  --run "$REGISTRATION" --source counts.html --title "Donation counts" \
  --head "$HEAD" --sha256 "$REVIEWED_DIGEST"
```

To withdraw a report, pass the report ID from the bookmark to `uv run --offline --no-project python -B mobile_reports.py remove "$REPORT_ID"`. Disabling a project removes its approvals. A changed checkpoint requires fresh review. Restricted maps and maps with a pending brief omit reports. While judgment forks are open, the report list stays hidden until you weigh in or reveal the recommendation. A direct bookmark still opens its report. An unrelated hold does not authorize disclosing anything it covers.

The host checks the registration, checkpoint, approval and the report's own digest on every request. A large run can reuse its [last verified journal](#what-the-phone-can-see) for up to ten minutes. It adds a small adapter to disable file links in the served copy. A sandboxed frame allows inline display scripts without same-origin access. The content policy blocks external resources and ordinary connections. Embedded data images and fonts work. Browsers do not apply it to WebRTC, so a script could still contact another server that way. These precautions do not make arbitrary HTML trustworthy. The journal and original file stay unchanged.

## What the phone can see

[Serve](https://tailscale.com/docs/features/tailscale-serve) terminates HTTPS and supplies the caller identity. The viewer listens only on a temporary loopback port and requires the expected host and the Tailscale login of the machine owner. Other processes on the same computer can forge local headers. Use a trusted host. Do not expose the backend through a second proxy. HTTPS names can appear in certificate transparency logs. Use a device name suitable for that exposure.

The viewer reads the [work map projection](work-map.md#what-status-only-protects) for each requested checkpoint. It drops hidden assignments and local report paths. It serves a fixed interface, JSON and individually approved reports. Directory browsing is unavailable. This costs a running process and repeated verification. Static hosting alone cannot check the current journal, suppress newly restricted entries or check the viewer's identity.

The page rechecks every 30 seconds while visible and when you return. While a large run is being verified, an open page keeps the last verified checkpoint and says so. A slow result is kept in memory for up to ten minutes. Each request first checks project access, the registered checkpoint, the run directory and its control, index and review files, and any change starts a new verification. For a large run, a changed evidence report alone can take those ten minutes to take effect, so an account it should suppress can stay visible until then. A large run that records checkpoints faster than they can be verified keeps showing **Checking** until it slows down. It keeps a draft question in memory through a temporary disconnect for the same work. If the receipt changes while you edit an ordinary block question, check the new evidence and tap **Use question with this checkpoint** to enable copying again. Changing blocks, losing access or closing the page clears it. Use **Refresh** to check sooner. The snapshot records the last checkpoint. It cannot confirm live worker activity or the latest state on the tracker. Follow [project reconciliation](tracking.md) before acting. Already seen or copied text cannot be retracted.

If access fails, check Tailscale connectivity, the signed-in account, the host and the Serve route. The page says when the viewer itself is reachable but could not verify the work. If a run is unavailable during a checkpoint, retry after its writer finishes. Check the run with the local recovery procedure if the problem persists. A moved or replaced run needs a new session. Never repeat work or overwrite history to fix the display.
