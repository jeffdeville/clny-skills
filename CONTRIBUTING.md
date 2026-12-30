# Contributing

Keep skills portable between Codex and Claude Code. Use standard SKILL.md frontmatter with name and description, relative links, and generic capabilities rather than hardcoded tool names or personal paths. Keep the suite installable together. The suite has one version: every skill frontmatter carries the same number, and every release adds an entry with acceptance criteria to the suite changelog under clny-configure. The shared intent contract lives under clny-find-requirements; reference it rather than duplicating its rules.

Keep inference, owner decisions about a change, planning, review, and documentation curation separate. The one owner interview inside curation is the repository charter, which records standing responsibilities and never a change; it reuses the interview conduct in clny-plan-requirements rather than restating it. Use the [verification guide](evals/README.md) to choose a check for the affected behavior. Do not include private company/customer examples in the distributable fixtures.

Review Markdown links and frontmatter before sharing. When repeating a client walkthrough, use a fresh context with the expected answer withheld and isolate its writes. Record client/model, skill revision, prompt, evidence available, observed outcome, and limitations. A self-review is not an independent behavioral evaluation. Structural validation is not proof of agent performance.

When a workflow changes, update its skill-directory README and visual alongside the instructions. Link the reader guide from the root workflow table. Use a flowchart for decisions and handoffs, and a state diagram when a recorded status has meaningful transitions. Documentation must describe actual behavior and distinguish planned checks from completed checks. Keep package instructions and routing aligned when responsibilities change. Implementation owns PR authoring and tracker reconciliation. Publication follows the project and user’s authorization.

Publish a project migration by adding a [versioned Configure entry](skills/clny-configure/migrations/README.md) and describing the obligation in the release notes. Run the selector through its installed path against a disposable project, including an interrupted retry.

## Check a release candidate

Edit each shared practice in its owning [component guide](skills/clny-configure/references/guides/README.md). Record its scope, a decision or failure it helps with, and the circumstances where the existing solution should stand. Tool setup, providers, stronger gates and new data transfers require project adoption. Preserve required asset modes and relative references for copied installations.

Run `uv run --no-project python scripts/check_suite.py` at the repository root with Git and Pandoc available. The local check has a 20-second budget. It checks release metadata and guidance links and runs fast tests in up to four isolated processes. It lists the slower journeys deferred to CI. The pull request candidate uses `--ci` to run the full suite, including those tests.

Both commands discover the host-specific checks. The viewer registry test checks alternate folder names on the local filesystem. The viewer test validates the property list on macOS. The Brood adapter test needs a trusted build in `CLNY_BROOD_BUILD` and uses a stand-in CLI. The optional Boundary asset regression runs a disposable Git and Mix project. Use Elixir 1.18+ for the offline fixture or set `CLNY_ELIXIR_DEPS` to a directory holding Boundary and Jason source checkouts to exercise their actual integrations. Check the test summary for skipped optional toolchains.

After running configure, complete the [project validation sequence](skills/clny-configure/references/guidance-tracing.md#after-configure). For behavioral verification of the merger, use the owner's [configured-route walkthrough](docs/plans/merge-colony-plugins.md#trace-configured-guidance-after-the-merger) and bounded evidence from actual work. For consumer changes, use the [migration and rollback procedure](docs/merger-migration.md). Record client observations and unavailable operations separately.

For changes to Configure or delegated work, run the [manual release evaluations](evals/foreman/README.md#release-checks-for-delegated-work) against the packaged candidate. Record their results separately from the automated suite.

## Deploy the front page

The [front page](site/index.html) lists runs that agents [published to private storage](skills/clny-deliver-outcome/publish.md). It ships outside the skills package. After each push to main, the release workflow fills in its settings and uploads it with [deploy_site.py](scripts/deploy_site.py). A run never touches it. The job is off until the repository variable `CLNY_FRONT_PAGE` is `on`.

1. Create a site bucket served over HTTPS and a separate pages bucket. Allow the site's origin to read the pages bucket with GET and HEAD, accept all request headers and expose `x-amz-meta-title`.
2. Create two keys. The deployment key writes only to the site bucket. The listing key only reads the pages bucket. The front page contains the listing key, so anyone who can open the page can read every published run. Restrict the site itself to its intended readers.
3. For storage behind Tailscale, create a [federated identity](https://tailscale.com/docs/integrations/github/github-action) for this repository's `clny-maps` environment with the `auth_keys` scope and the tag `tag:ci`. Add the claim `ref` with the value `refs/heads/main`. GitHub gives repositories created after July 15, 2026 a [subject that includes numeric IDs](https://docs.github.com/en/actions/reference/security/oidc): `repo:OWNER@OWNER-ID/REPO@REPO-ID:environment:clny-maps`. Grant that tag access to the storage service on port 443 and nothing else.
4. In GitHub, create the environment `clny-maps`, limit it to the main branch and add these secrets: `CLNY_SITE_URL`, `CLNY_SITE_ID`, `CLNY_SITE_SECRET`, `CLNY_PAGES_URL`, `CLNY_LIST_ID`, `CLNY_LIST_SECRET`, `CLNY_SITE_REGION`, `TS_CLIENT_ID` and `TS_AUDIENCE`. Both addresses include their bucket. Logs in this repository are public. Secrets keep the addresses masked.

If the deployment fails, the previous page stays in place and releases are unaffected. Rerun the failed job.

## Publish and recover a release

When a host needs a viewer refresh, put a separate line like this in the newest changelog entry even when no project migration is due.

> Viewer update: Run `clny-update-viewer` on each host to see executive briefs. Check the existing bookmark against a reviewed run.

The integrated candidate check requires that prefix and an explanation for changes to the [installer or any file it copies](skills/clny-deliver-outcome/mobile_service.py). Review indirect changes such as a new journal format for reader compatibility too. Include the same notice whenever they require a refresh. Exercise [the update skill](skills/clny-update-viewer/SKILL.md) with an older isolated copy and verify a second update leaves the job running.

The deliverable consists of every tracked file under `skills/` plus the two catalogs and plugin manifests under `marketplace/`. On a shipped change, bump all skill versions and both manifest versions, and add one dated entry at the top of the shipped changelog with blocking status and acceptance or explicit “No project action.” Show the version, notes and relevant migration advice in the PR. An edit entirely outside these two roots is housekeeping.

The PR workflow checks the integrated head against the target revision. Before merging, require the **candidate** check against current main (use GitHub branch protection for automatic enforcement). Recheck a stale PR if another release merged first. To reproduce the check locally, run `python3 scripts/release_suite.py check origin/main HEAD` from a checkout containing both revisions. Run the full suite as described above.

On main, the workflow checks each outstanding first-parent revision in order, starting after the last published source or the pre-marketplace baseline. It groups consecutive commits from a rebase merge under their merged PR and validates the integrated package once. It verifies the merged PR, creates the version tag at the exact source SHA, creates the GitHub Release from the reviewed entry and only then advances the marketplace branch. The job needs contents write and pull requests read. Protect main from direct shipped changes. Treat the marketplace branch and release tags as publisher-owned refs. Configure repository rules to allow the authorized publisher to create or advance them.

If delivery fails, inspect the failed step, source SHA, tag target, Release body and marketplace head. Rerun the failed main job or dispatch the workflow on main. A matching tag or Release can be reused. A conflicting version or divergent marketplace history stops delivery and needs maintainer investigation. Never move an existing published tag to repair a release. Correct package content in a new reviewed version. A source revision that already merged without a valid version or merged-PR association requires an explicit maintainer recovery decision before advancing past it. See the [distribution decision](docs/adr/0001-release-distribution.md).
