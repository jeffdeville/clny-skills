# Migrate one project and keep its previous setup recoverable

Use this guide in a disposable clone first. Record which shared guides, local exceptions and review policy the project owner accepts. The [component catalog](../skills/clny-configure/references/guides/README.md) ships inside the six-skill suite. Installing a copy makes the files available. The project's engineering map selects the entries that apply. The [installation guide](../README.md#install-on-each-computer) covers the two clients.

## Capture the starting point

Record the project revision, installed CLNY suite revision, Colony plugin revision, client discovery roots, and each skill's link target or copied content. Inspect both the tracked configuration and the checkout currently in use. Compare user and project settings in each client. In particular, Colony core registers a session-start doctor and two prompt-submit commands (reminder and optional classifier). Other plugin registrations and the CLNY local guide-read hook have separate owners. Preserve them when disabling core. Record external integrations and their prior opt-in status.

Run these read-only commands in **each affected worktree**. Absent settings or notes may produce empty output or status 1.

```sh
git worktree list
git config --show-origin --show-scope --get-all core.hooksPath
git config --show-origin --show-scope --get-regexp '^(extensions\.worktreeconfig|remote\..*\.(fetch|push)|notes\.displayref|clny\.(reviewbase|trivialdocument))$'
git rev-parse --path-format=absolute --git-dir --git-common-dir --git-path hooks
git for-each-ref --format='%(refname) %(objectname)' refs/notes/
```

Inspect the effective hooks directory, every executable hook and symlink, and the Colony hook directory's `installed.json`. Its `previous` property identifies the preceding hook directory. Follow the actual pre-push script to its chained command and check other hook targets individually. An old notes ref or an inactive copy of a verifier can survive a previous migration.

Keep a private local snapshot of the selected config values with scopes and origins, relevant hook directories with links and executable modes, plugin switches, and adopted guide records. Save the previous skill directories or materialize their exact revision locally. Keep any config backup private because Git and client configuration can include credentials. Recheck the snapshot before switching or rolling back. Coordinate shared config changes with other worktrees so another editor's updates survive.

## Choose the existing review route

- **Ordinary independent PR review.** Install only the suite and adopted guides. Keep the existing review procedure and unrelated Git hooks. For a verified legacy installation, restore the previous hook selection recorded at install (including an originally absent override) and retire only its owned client commands and refspecs. If the original scope or value cannot be established, retain it and resolve ownership before editing.
- **CLNY already active.** Follow its installed pre-push command to the trusted verifier and each chained hook. Rehearse the upgrade with the existing wrapper. Keep the original executable and hook directory available. A previously issued CLNY receipt applies only to the reviewed commit. Preserve the existing project policy for documentation exceptions.
- **Colony core active, CLNY gate selected.** Stage a new trusted hooks directory outside the branch being pushed. Preserve the existing provider of every unrelated hook, including hooks added after Colony installation. Keep the original directory intact for rollback. For pre-push, call CLNY once and then call the original unrelated provider. Resolve chained providers first if more than one verifier is present. In a linked worktree, change the same scope that supplied the effective override. A local setting can affect sibling worktrees.

The following pre-push template assumes a verified executable chained provider. Replace the two paths with the inspected absolute paths, install the wrapper with executable permissions, and preserve the rest of the hook set. For a project with no chained pre-push command, omit its invocation.

```sh
#!/bin/sh
set -eu
updates=$(mktemp)
trap 'rm -f "$updates"' EXIT
cat > "$updates"
python3 '/absolute/trusted/install/review_gate.py' pre-push < "$updates"
'/absolute/previous/provider/pre-push' "$@" < "$updates"
```

For an existing worktree-scoped installation, select the staged directory with `git config --worktree core.hooksPath "$staged_hooks"`. For a repository-local installation use `--local` after checking the other worktrees. Confirm the effective setting again and test the entire wrapper with a local bare remote. Run the [gate procedure](../skills/clny-review-changes/references/local-review-gate.md) for legitimate independent receipts. The local verifier checks an exact commit and receipt format. Hosting approvals establish reviewer identity where required.

Inspect the configured Colony remote and compare every fetch and push refspec to the snapshot. At Colony `78b3c1a` the installer may add a wildcard fetch mapping. It pushes notes with an explicit refspec during verification. After confirming ownership and that no sibling worktree needs the entry, remove just the matching value. For example, for repository-local config and remote `origin` use:

```sh
git config --local --fixed-value --unset-all remote.origin.fetch '+refs/notes/colony*:refs/notes/remotes/origin/colony*'
```

Older installs may have the exact `+refs/notes/colony:refs/notes/colony` mapping. Use the actual recorded value. Apply the same ownership check to `notes.displayRef` and any explicit notes push mapping. Preserve other mappings, note history and the branch's commit history. Leave historical receipts under their original namespace. Retire an owned core plugin selection in each client separately, and verify the effective registrations on restart. When the same plugin is required by another project, scope the change to this project. Keep archived guidance outside client skill-discovery directories.

## Map copied content and upgrade pins

Compare the existing guide to the recorded source and capture the applicable local rules. Pin the proposed shared guide revision and link any local overrides from the same engineering-map entry. Walk the affected task through each client's project entry point. Keep the previous revision effective until the owner accepts materially stronger obligations, new tools or external collection. A missing source leaves coverage unverified. Preserve local docs or skills that still supply unique procedures. Move a superseded copy out of discovery only after verifying its replacement and its rollback source. Upgrade copied and linked installs independently, checking duplicate names and suite version markers.

For a versioned offline snapshot, choose a new destination under the project and run the installed utility. Here the owner has selected the architecture and Elixir components. Record the suite revision, snapshot path and local exceptions in the engineering map. Verify the entries and linked assets against the generated SHA-256 manifest before switching the map.

```sh
uv run --no-project "$suite/skills/clny-configure/scripts/install_guides.py" \
  --destination "$project/docs/guidance-pins/$revision" architecture elixir
```

## Roll back

Restore only the values changed by this migration, using their original scopes. For example, restore a worktree override with `git config --worktree core.hooksPath "$previous_hooks"`. If that override was absent, remove only the migration's matching override with `git config --worktree --fixed-value --unset-all core.hooksPath "$staged_hooks"`. Restore previously removed fetch, push and display entries in their recorded order and multiplicity. Preserve concurrent unrelated settings. Restore prior client switches, link targets, copy contents and engineering-map revision. Restart the affected client and check hook reachability. Keep both note histories.

Repeat a previously successful push to a disposable bare remote using the original verifier and approved receipt. For the old Colony route also run the original installed `colony_gate.py doctor` without `--quiet`. For a zero-verifier project repeat the ordinary PR review route and verify that the Git hook selection matches the snapshot.

## Rehearsal evidence — November 29, 2026

| Starting point | Exercise and observed result |
| --- | --- |
| Installed Colony `78b3c1a`, CLNY verifier from `ed96ac1` | The real Colony installer created a worktree override above an existing local hooks path and chained a provider. With Decisions disabled and a file-only bare remote, offline triage wrote a TRIVIAL receipt and the push succeeded. After switching verifiers, the same commit was rejected until supplied a CLNY test receipt. The exact head then passed. An amend carrying a copy of the old CLNY note was rejected. With an explicit existing glossary path and review base, a glossary-only push passed and a mixed code/docs branch failed. |
| Chained hooks and rollback | The chained pre-push received the original ref line, remote name and URL. Its own rejection blocked a push. The provider's post-checkout hook remained reachable. Unrelated fetch, push and notes-display settings survived cutover. Restoring the original configs restored the worktree and local precedence. Colony doctor reported healthy, the original TRIVIAL push passed again, and the Colony notes ref retained its original object ID. A fresh zero-verifier clone pushed a synthetic branch to the local remote with no receipt. These are hook behavior checks using synthetic records. |
| Observatory | The inspected remote-tracking main at `a7b865c2` disables core in both clients and enables architecture and Elixir. The inspected local checkout at `4a742b0a` still enables all three. Its active Git wrapper selects CLNY, while other hooks link through the old Colony directory and the pre-push chain dispatches to Lefthook. Removing the old directory would break those links. In a sparse disposable clone we rebased those absolute paths to the fixture, retained both client configs, tested missing and present receipts, swapped only the verifier and restored it. The actual copied Lefthook dispatcher forwarded the ref line and both Git arguments to a recording stand-in. We then installed an architecture/Elixir snapshot, checked its manifest and the engineering map's links to both domains and local standards, disabled only those two domain flags in both fixture clients, restored the map and flags byte-for-byte, and repeated the prior hook path. The full project checks were outside this rehearsal. |
| Tidal | At `f82bac28` the copied Elixir documentation skill names pack revision `d3fefcef`. The source tree stores the file under `packs/elixir/skills/documentation/SKILL.md`; the copy's marker omits `skills/`. Comparing the actual source shows four additional provenance fields and the same body. Tidal also owns separate refactor and quality-rails skills. In the disposable copy we installed and verified a pinned Elixir snapshot, linked it and the local documentation procedure from the README, and restored the previous README and selected scope. The local refactor, quality-rails and documentation skill files retained their original bytes. The source pin supports restoring the copied body. |

The rehearsals used disposable repositories and local fixtures. They establish Git behavior and observed consumer configuration shapes. Consumer adoption, client-wide hook discovery in other installations, live tracker round trips, release publication and upstream retirement require their own evidence and authority.

## Proposed consumer cutovers

After a reviewed CLNY revision is available, Observatory can pin its existing architecture and Elixir selections, retain the local standards and issue/ADR mapping, and switch the two client references together in an owner-reviewed change. Keep the current CLNY/Lefthook chain intact. Tidal can start with one Elixir scope, preserve its local documentation and refactoring procedures, and compare its pinned source before replacing a copied skill. Each owner can keep the prior pin or decline the cutover.

For the legacy source project, propose CLNY as the destination for new shared guidance after the release and after known consumers can recover their old pins. Preserve tagged historical content, note refs and migration instructions. The open issue-control-plane and daemon drafts have independent owners and scope. Settle their disposition and identify remaining consumers before making any repository read-only or archiving it.

## Switch an existing CLNY install to marketplace updates

1. Inventory CLNY entries in the client’s user and project skill roots, including `.agents/skills` and `.claude/skills` inside each project. Record each symlink target or copied directory, current version, any local differences, the enabled plugin and its scope. Keep a restorable copy outside every discovery root. Leave unrelated skills, hooks and pins in place.
2. Install the released marketplace at the intended scope. The [install commands](../README.md#automatic-updates) target a personal install. A shared Claude project can use `--scope project` during marketplace registration and plugin installation. A Codex project can retain its trusted project enablement setting and have contributors register the marketplace on each machine. Inspect project settings and get agreement before committing shared changes.
3. Check for both the short legacy names and the six qualified names. Inspect the installed version and resolve a sibling guide from the plugin directory. Move only confirmed old CLNY entries out of discovery after preserving them. Compare modified copies and decide where each project override belongs before switching its callers. Restart and verify each workflow resolves once at the intended scope. An update to the package leaves the project charter marker and pinned guidance at their adopted versions.
4. To roll back, disable or remove only the newly added plugin at its installed scope, restore the saved links or copies and prior settings, then repeat discovery from a fresh session. An operator can keep a separate checkout pinned to a known source tag while a corrective release is prepared.
