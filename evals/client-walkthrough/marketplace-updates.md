# Test an update through the installed marketplace

**2026-12-03, source revision `79dd4c3`.** The Codex desktop app-server picked up a second plugin version on startup. Claude Code automatically updated after interactive use. Fresh model sessions in both clients read the changed instruction and sibling reference. These observations cover disposable profiles on one Mac.

| Boundary | Codex desktop | Claude Code |
| --- | --- | --- |
| Installation | CLI 0.153.4 installed package 0.1.0. The desktop app-server 0.173.0-alpha.4.1 returned six enabled skills from that cache. | CLI 2.1.330 installed package 0.1.0. All six skill directories and the first marker were present in the installed cache. |
| Ordinary use after publishing 0.2.0 | A new bundled app-server process initially returned 0.1.0. Two seconds later the same process returned six paths in 0.2.0. The configure instruction and its sibling file both contained marker B. | Interactive Claude Code 2.1.330 invoked `/clny:clny-configure` and read marker A. Within four minutes of that invocation its marketplace checkout and installed revision reached 0.2.0. A fresh 2.1.335 session invoked the same command and reported the exact B instruction and sibling from 0.2.0. |
| Scope | Discovery returned names such as `clny:clny-configure`. The probe read the files at the returned paths. A fresh authenticated session using the desktop-bundled binary consumed the qualified skill and reported both B lines. Persistence in an already-open GUI chat was outside this observation. | Native plugin auto-update was enabled once. The running client separately reported an application update. The plugin evidence is the changed marketplace commit, installed plugin revision and fresh invocation. No plugin refresh or reload was requested. |

## Repeat the comparison

1. Create a disposable Git marketplace with the six sibling skill directories under `plugins/clny/skills/`. Declare plugin name `clny` and version `0.1.0` in both host manifests. In the Claude marketplace list `./plugins/clny` as a relative plugin source. In the Codex marketplace declare a local source at that relative path. Add a distinguishable line to the configure instructions referring to a sibling reference containing marker A.
2. Serve the marketplace as a Git remote, using smart HTTP for shallow clones. Use separate temporary Codex and Claude configuration directories and an empty working directory. Add the remote and install `clny@clny-proof` once in each client. Enable Claude’s marketplace auto-update. Check that version A is discoverable before advancing the remote.
3. Change the two manifest versions to `0.2.0`, change both markers to B, commit and push to the same marketplace ref. Leave the client settings and installed caches alone.
4. Start the desktop-bundled Codex app-server with its disposable configuration. Initialize its normal JSON-RPC connection and call `skills/list` for the empty working directory. Check the six enabled paths under the disposable marketplace cache, then read the configure instruction and reference from that exact directory. Record the first discovery response as well as the first changed response. A globally installed copy can have the same short skill name. From the same disposable profile and empty working directory, invoke the desktop-bundled `codex exec --skip-git-repo-check --sandbox read-only` with a prompt naming `$clny:clny-configure`. Ask it for the exact final instruction line, the line in the referenced file and installed version, withholding expected answers. Compare its response with the publisher’s B files.
5. In a signed-in interactive Claude Code session for the disposable profile, send a first message and allow the background update window. Record the installed version and the command that resolves to the plugin. Start a fresh session through ordinary use and verify the instruction and reference it actually reads. Distinguish a marketplace ref advance, installed package advance and a change in the active session. A forced update or reload does not test this guarantee.

The version numbers above identify disposable plugin packages. The shipped suite remains at its reviewed version. The [release and migration initiative](https://github.com/jeffdeville/clny-skills/issues/17) tracks the outstanding client proof, release automation and consumer cutover.

## Release and migration controls

On 2026-12-03 a disposable GitHub repository exercised the release workflow with synthetic source history. Its bootstrap SHA was its own initial commit. A versioned PR produced a tag at the source merge, a GitHub Release with the reviewed notes, and a separate marketplace commit. A deliberately interrupted publication left the new tag in place and the old marketplace available. Rerunning that main workflow completed the release. A two-commit rebase merge that changed an asset before bumping the version produced one release at the final reviewed revision. A subsequent squash-merged housekeeping PR left both the release list and marketplace SHA unchanged. A fixture-only fault initially reached its PR unit tests as well as the publisher. Restricting it to the synthetic publisher and updating the fixture tests restored the passing control.

Both installed clients accepted a dedicated marketplace ref containing the candidate 0.10.0 Git tree. The Codex desktop discovery endpoint returned six distinct enabled package paths. A disposable project retired a modified copy and a symlink out of discovery, then restored the file hash and original symlink target. Real user settings and project installations are separate rollout work.

Fresh Claude Code direct-implementation pickups used the candidate plugin from a local directory with synthetic project instructions and the installed changelog. Every project instruction file and marker retained its original hash.

| Starting project | Observed advice |
| --- | --- |
| 0.8.1, optional recorder pinned | Compare the existing pin and record the project’s choice. Nonblocking. |
| 0.8.1, recorder never adopted | No recorder-specific action. The agent separately considered general handoff criteria. |
| 0.9.2, current local guidance | The single intervening release requires no project action. |
| 0.10.0 | Matched the installed version. No migration. |
| 0.11.0 | Keep the newer project marker and update the installation. Unknown release criteria limit dependent work. |
| Unfinished marker | Resume configuration from the recorded decisions when authorized. |

These are six observed agent responses, not a deterministic migration engine. The probes used local package data for migration advice and a network connection for model inference. They do not measure offline model operation or the frequency of notices in a long-running conversation.
