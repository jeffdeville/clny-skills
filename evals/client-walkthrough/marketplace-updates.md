# Test an update through the installed marketplace

**2026-12-03, source revision `79dd4c3`.** The Codex desktop app-server picked up a second plugin version on startup. Claude Code installed the first version. Its interactive update check is pending. These observations cover disposable profiles on one Mac.

| Boundary | Codex desktop | Claude Code |
| --- | --- | --- |
| Installation | CLI 0.153.4 installed package 0.1.0. The desktop app-server 0.173.0-alpha.4.1 returned six enabled skills from that cache. | CLI 2.1.330 installed package 0.1.0. All six skill directories and the first marker were present in the installed cache. |
| Ordinary use after publishing 0.2.0 | A new bundled app-server process initially returned 0.1.0. Two seconds later the same process returned six paths in 0.2.0. The configure instruction and its sibling file both contained marker B. | The disposable interactive profile reached sign-in. Activation, invocation names and timing remain to be observed. |
| Scope | Discovery returned names such as `clny:clny-configure`. The probe read the files at the returned paths. An already-open GUI chat and model execution were outside this observation. | Marketplace registration and initial installation ran independently of interactive sign-in. A cache listing alone cannot establish what the session loads. |

## Repeat the comparison

1. Create a disposable Git marketplace with the six sibling skill directories under `plugins/clny/skills/`. Declare plugin name `clny` and version `0.1.0` in both host manifests. In the Claude marketplace list `./plugins/clny` as a relative plugin source. In the Codex marketplace declare a local source at that relative path. Add a distinguishable line to the configure instructions referring to a sibling reference containing marker A.
2. Serve the marketplace as a Git remote, using smart HTTP for shallow clones. Use separate temporary Codex and Claude configuration directories and an empty working directory. Add the remote and install `clny@clny-proof` once in each client. Enable Claude’s marketplace auto-update. Check that version A is discoverable before advancing the remote.
3. Change the two manifest versions to `0.2.0`, change both markers to B, commit and push to the same marketplace ref. Leave the client settings and installed caches alone.
4. Start the desktop-bundled Codex app-server with its disposable configuration. Initialize its normal JSON-RPC connection and call `skills/list` for the empty working directory. Check the six enabled paths under the disposable marketplace cache, then read the configure instruction and reference from that exact directory. Record the first discovery response as well as the first changed response. A globally installed copy can have the same short skill name.
5. In a signed-in interactive Claude Code session for the disposable profile, send a first message and allow the background update window. Record the installed version and the command that resolves to the plugin. Start a fresh session through ordinary use and verify the instruction and reference it actually reads. Distinguish a marketplace ref advance, installed package advance and a change in the active session. A forced update or reload does not test this guarantee.

The version numbers above identify disposable plugin packages. The shipped suite remains at its reviewed version. The [release and migration initiative](https://github.com/jeffdeville/clny-skills/issues/17) tracks the outstanding client proof, release automation and consumer cutover.
