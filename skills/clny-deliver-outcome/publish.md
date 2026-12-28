# Publish pages to private storage

With a storage address in its environment, a run uploads its work map at every recorded checkpoint, plus any HTML report in its records folder that is new or changed. A phone or desktop with access to that storage can then read any run, from any machine, after the agent's computer is off. With no address set, nothing is uploaded.

**The published map is complete.** It includes work that the local map shows as status only, because it is withheld or held. Only set an address where every project on that machine may publish everything to that storage and all its readers. Leave it unset on a machine whose work must stay elsewhere.

## Set the destination

Any storage that accepts the S3 protocol works. Give each agent's environment these variables. Keep the values out of repositories, chats and journals.

| Variable | Value |
| --- | --- |
| `CLNY_PUBLISH_URL` | HTTPS address including the bucket, such as `https://storage.example/runs` |
| `CLNY_PUBLISH_ID`, `CLNY_PUBLISH_SECRET` | A key that can write to this bucket and cannot read it |
| `CLNY_PUBLISH_REGION` | The storage region. Defaults to `us-east-1` |
| `CLNY_PUBLISH_PROXY` | Optional HTTP proxy that reaches the storage, such as `http://127.0.0.1:1055` |
| `CLNY_PUBLISH_ADDRESS` | Optional IP address to connect to when the name cannot be used. The certificate must still match the name in the URL |

Claude Code reads variables from `env` in its user settings. Codex takes them from `shell_environment_policy.set` in its configuration and blocks network access in its default workspace sandbox. Turn on `sandbox_workspace_write.network_access` together with `features.network_proxy`, and allow only the storage in its `domains`. For storage on a private network Codex refuses the name, so allow the exact IP address and set `CLNY_PUBLISH_ADDRESS` to it. Leave `allow_local_binding` off. It would also open every service on that computer. A cloud session needs its own route to private storage. For Tailscale without a network device, run `tailscaled` with `--tun=userspace-networking --outbound-http-proxy-listen=127.0.0.1:1055` and use that proxy.

## Read the status

After saving a checkpoint and printing its receipt, the command prints `Published pages:` on standard error with one of these:

- `2 sent` counts the uploaded pages. `0 sent` means that this storage already has the current pages.
- `failed: …` gives the reason. The checkpoint and local map are safe, even if the command is stopped during the upload. Carry on with the work and tell the owner that the published copy is behind. The next checkpoint sends the then-current map and any missing report. `--refresh-map` retries at once. Never repeat an operation to repair an upload.

An upload can keep the command running for up to 45 more seconds. The run is already unlocked by then. Reviews and inspections never upload.

## What is stored

```text
<repository>/<date>-<title>-<id>/maps/<countdown>-<UTC time>.html
<repository>/<date>-<title>-<id>/reports/<countdown>-<UTC time>-<report>.html
```

Each upload gets a new name, and nothing is updated or deleted. Set an expiry rule on the bucket to limit its size. The countdown makes a listing start with the newest page. A run keeps the folder named at its first upload, recorded in `.published.json` beside its journal. An unchanged report is sent again after seven days so that it outlasts the expiry of an active run. Pages are compressed.

The title in the `x-amz-meta-title` header is the chat's current name when the client keeps one on that machine, otherwise the run title. Both clients store that name in undocumented files, so a client update can silently bring back the run title. Reports use their own page title. The replay is never uploaded. It repeats the entire history at each checkpoint.

Explanations that need review stay out of the published map too. They are out of date, not private.

## Front page

The [front page](https://github.com/jeffdeville/clny-skills/blob/main/site/index.html) lists runs with the latest update first, then every map and report of a run by time. It reads the bucket listing itself, so a run never updates it. The clny-skills release process deploys it. [Set up a deployment](https://github.com/jeffdeville/clny-skills/blob/main/CONTRIBUTING.md#deploy-the-front-page)
