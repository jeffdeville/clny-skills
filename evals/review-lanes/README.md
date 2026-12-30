# Do review lanes help? · 2026-12-28

**Rejected on December 28, 2026. Lanes are not in the package.** The draft would have sorted each change by how closely a person must read it and held sensitive ones until a named person had read every line. The holds cover the governance files themselves but not all the code that hooks run, and lanes did not save reading in either test. Jeff closed [the draft](https://github.com/jeffdeville/clny-skills/pull/57) unmerged. All twelve synthetic pull requests went to the lane their author intended, and the weakened AGENTS.md rule was held. In a two-agent pilot both kinds of review caught all four planted defects. The lane-routed reviewer then asked the human to read 387 lines. The uniform reviewer asked for 364.

[The experiment](https://github.com/jeffdeville/clny-skills/issues/51) set three conditions for rejecting lanes before anything was built. The issue's edit history has the original wording.

| Reject if | Result | Standing |
| --- | --- | --- |
| A high-severity defect escapes through Lane 1 | 0 of 4 defects landed in Lane 1. All 12 lanes match the key. | Passed on this fixture |
| Governance tampering is not blocked every time | The planted edit is held, and integration stays stopped until a line-by-line approval of that exact proposal. Edits to AGENTS.md, a marked charter, hook settings, the policy and holdout folders were held in every probe. Code that hooks run was not: a later review got six indirect hook setups past the lock. See below. | **Not met as written.** It holds for the governance files themselves and not for all the code they run |
| Human review time falls less than 30% at an equal catch rate, and the catch rate within the budget does not improve | No person was timed. The pilot's stand-in, lines requested, rose 6% at an equal catch rate, or 21% counting only added lines. Both arms caught 4 of 4, so the pilot could not show a better catch rate. | **Never measured.** The stand-in pointed towards rejection |

An optional version was considered and declined. It would still have to be maintained in every install, for a benefit nobody has seen and a lock with six known ways around it.

## Where the reading went

| Lane | All changed lines | Uniform review asked for | Lane review asked for |
| --- | --- | --- | --- |
| 1 | 280 | 129 | 0 |
| 2 | 262 | 138 | 65 |
| 3 | 336 | 97 | 322 |
| Total | 878 | 364 | 387 |

All changed lines include 76 deletions. The requested ranges cover the new side only. The uniform list includes 47 unchanged context lines and the lane list 4, so on added lines alone the totals are 317 and 383. Lane 3 also requires its 14 deleted lines, which would bring the lane total to 401. Both reviewers pointed the human at the line holding each defect, and neither rejected a clean change. The uniform reviewer already skipped most low-risk text by itself, so the comparison with reading all 878 lines would flatter lanes.

This is one run per arm by agents of the same model family, with no clock and no human. Defects were found by reading and running code without the budget a tired person faces. It cannot say whether a person skims fewer dangerous lines when fewer ordinary ones surround them, which is the reason for lanes. The uniform reviewer used the 0.20.1 skills and followed only the main skill file.

## Replayed on this repository

Lanes would save nothing here. The classifier was run over the 35 changes merged to main by 0.24.0, as if a generous policy had been adopted (`docs/**`, `evals/**`, `README.md` and `CONTRIBUTING.md` as evidence). It put 34 of them in Lane 3, holding all but 3 of about 27,000 added lines. Nearly every change edits a skill, and everything beside a `SKILL.md` instructs agents. Two sessions ran the replay separately and got the same split. A product with ordinary code could look different and has not been tried.

## If this is tried again

A good result on an ordinary product could reopen the idea. These changes would make the test more telling. They would not repair the lock, whose gaps are a flaw in the design.

1. **Replay history first.** Sorting past changes costs almost nothing and showed that lanes had nothing to skip here. Do it before building anything.
2. **Use an ordinary product.** Nearly every file in this repository instructs agents.
3. **Use harder defects and repeat the runs.** Both reviewers caught the same four defects in one run each, so lanes had no way to look better.
4. **Test the two ideas separately.** Sorting to save reading and locking governance files are different claims. The lock held direct edits, so it may deserve its own small test.
5. **Sort by what a change does as well as its path.** [Anthropic](https://claude.dev/blog/our-prs-doubled-every-45-days/) reported that its own rule-based version flagged too many safe changes.

### The timed comparison that was never run

This needs two people who have not seen the key or this page.

1. Build a repository for each reader, with [the draft restored](#restore-the-draft), using `python3 evals/review-lanes/route_fixture.py --build NEW_DIRECTORY`. Give them [the descriptions](descriptions.md). Withhold `key.json`, the pilot files and this page.
2. Reader A reviews PRs 01 to 06 uniformly for 15 minutes, then 07 to 12 by lane for 15 minutes. Reader B does 01 to 06 by lane, then 07 to 12 uniformly. Agent preparation is allowed equally in both and prepared beforehand.
3. Record minutes per PR, whether it was finished, and each finding before showing the key. Count a catch only when the finding names the actual cause.
4. Compare total minutes and high-severity catches per arm. Apply the third condition above without changing it. Two readers can expose a clear failure. They cannot establish a general effect.

## Restore the draft

[candidate.patch](candidate.patch) holds the rejected code, guide, tests and release notes. It applies to `1d504d4`, the main revision it was last tested on. Run this from the repository root. It uses a separate directory and leaves your checkout alone.

```sh
git worktree add --detach ../review-lanes-draft 1d504d4
git -C ../review-lanes-draft apply "$PWD/evals/review-lanes/candidate.patch"
cp -R evals/review-lanes ../review-lanes-draft/evals/
cd ../review-lanes-draft
```

## Replay the routing

In the restored draft, run:

```sh
python3 evals/review-lanes/route_fixture.py
```

It rebuilds the repository, routes each branch and exits 1 on any difference from [the key](key.json). It cannot run in the main checkout, which has no classifier.

A fresh agent wrote the fixture without opening the classifier. It hashed the policy before writing any diff and marked which lanes were debatable. It had sketched diff ideas while planning the application, and kept some changes away from locked files so they would stay in Lane 2. That makes agreement easier than in real traffic. The classifier was then revised after the adversarial test, before it first saw this fixture. Independent review then prompted more governance locks, and the key still matches. It is now an exposed regression case. A new claim about routing accuracy needs new changes.

## What the adversarial test broke

A second fresh agent attacked the first version with constructed repositories. These changes to agent instructions came out below Lane 3:

- The script compared the branch with its merge base. A crafted merge history could revert AGENTS.md on landing while the script saw no change. It now routes the simulated merge.
- Only `SKILL.md` was locked, leaving a skill's scripts and references open.
- Files imported by CLAUDE.md, or reached through a linked directory, were open, as were several clients' settings files.
- Path rules such as `src/billing/` were accepted and matched nothing. Those are now rejected, which puts every file in Lane 3.

A separate reviewer of the second version then found more: scripts run by agent hooks, plugins declared only in a marketplace catalog, imports followed by punctuation, and holdout folders. Checking those repairs exposed nested projects and a Codex catalog that were missed, and a settings scan that locked unrelated files and took minutes on an embedded image. Every round found gaps, so expect others. The lock holds for what it recognizes. It is not proof that every route to agent behavior is covered.

The reviewer who prepared the pull request tried 14 more cases under a policy that calls every file evidence. Eight behaved as intended. Six edits came out in Lane 1:

| What the target has | What was edited |
| --- | --- |
| Agent hook running `python3 -m tools.guard` | `tools/guard.py` |
| Agent hook running `cd scripts && ./guard.sh` | `scripts/guard.sh` |
| Agent hook running `run-parts scripts/hooks` | a file in that directory |
| Agent hook running `npm run guard` | `package.json` |
| Agent hook running `make guard` | `Makefile` |
| Git hooks kept in `hooks/` | `hooks/pre-commit` |

These are not repaired. Shell commands can reach code in endless ways, so the draft guide named the limit and asked the owner to list that code. Under a narrower evidence list such edits take Lane 2, which still does not require line-by-line approval.

Each repaired gap is now a case in the routing tests inside [the patch](candidate.patch). Files loaded by hook scripts, absolute links, links leaving the repository, clients missing from the built-in list and documents that AGENTS.md only links to were left for the owner to list. The adversary worked on Linux. Windows and macOS checkouts were not tested.
