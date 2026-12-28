# Spend human review where a mistake costs most

A team merges forty agent-written PRs a week. One fixes a typo, one changes a refund rule and one quietly drops “ask before deleting” from AGENTS.md. Given equal attention, all three get skimmed. Review lanes send the first to its automated checks, ask a person to judge the second, and hold the third until a person has read every line.

Use this only where the project opts in with a `review-lanes.yaml` at its root. Without one, review and integration work as before.

| Lane | What lands here | What the change needs |
| --- | --- | --- |
| 1, evidence only | Only files the owner listed as evidence, such as docs copy or new test files | Passing automated checks and the project's periodic spot audit |
| 2, intent and invariants | Everything else | A brief of what changed and why, tests, and a person's judgment on the risky hunks |
| 3, line by line | Governance, listed sensitive paths, matching changed text, symlinks and submodules | A named person reads every changed line and approves that exact revision |

One file decides for the whole change. A typo fix that also edits billing is Lane 3. Split it to review the parts separately. A lane sets the least human attention. It waives no project approval, test or independent review rule, and a reviewer can always raise it.

## Choose the lanes with Configure

Configure settles these under the charter's **Change** and **Exposure** concerns. Ask the owner which mistakes they could not undo, who may approve Lane 3, and who audits Lane 1, how often and what a missed defect changes. Record those answers in the engineering map. Then write the paths:

```yaml
version: 1
governance:
  - docs/prompts/**
  - evals/expected/**
line_by_line:
  - src/auth/**
  - src/billing/**
  - src/routes/**
  - migrations/**
line_by_line_effects:
  - '\brequire_role\b'
  - 'requests\.(post|put|delete)'
evidence_only:
  - docs/**/*.md
evidence_only_new_files:
  - tests/unit/**
```

- `governance` adds locks to a [built-in list](../scripts/review_lanes.py) covering agent instructions and settings, CI workflows, code owners, Git attributes, `charter.md`, holdout folders and this file. These also lock what they lead to: everything beside a `SKILL.md` or in a tracked plugin, scripts named in agent settings files, files that CLAUDE.md imports with `@path`, and files behind a governed symlink. Any file carrying the charter's `clny_guidance:` marker is locked wherever it lives. No policy can unlock these.
- The built-in list cannot be complete. It names the clients we know. It does not follow Git hooks, CI workflows or agent definitions into the scripts they call, a hook script into the files it loads, a script path containing spaces, a hook command that reaches its code any other way than a full script path (`python3 -m tools.guard`, `cd scripts && ./guard.sh`, a directory, `npm run guard`, `make guard`), imports outside CLAUDE.md, absolute links or links that leave the repository. List those yourself, along with anything else that instructs agents or judges their work, such as documents AGENTS.md merely links to, prompt directories and differently named holdout answers.
- `line_by_line` lists sensitive paths. `line_by_line_effects` lists Python regular expressions searched in added and removed text anywhere. An effect finds a role check being removed. It cannot find one that was never written, so list the directories where routes and permissions live.
- `evidence_only` covers additions and edits. `evidence_only_new_files` covers additions alone, because editing an existing test can weaken it. Keep executable helpers such as `conftest.py` out by listing narrower paths. The script cannot tell whether a feature flag really isolates a change. List a flagged directory only when the owner has checked that.

Write paths from the root. `**` crosses directories, `*` and `?` stay within one, so `*.sql` matches only at the root and `**/*.sql` matches anywhere. The file accepts only the YAML shown here, with single quotes around any item containing other characters or starting with `*`. Start with a short Lane 1 list and widen it when audits come back clean.

A repository whose root is itself a plugin or skill puts every change in Lane 3, so lanes offer it nothing. A repository made mostly of skills fares little better: 34 of 35 past changes to this suite would have been Lane 3. Adoption is itself a Lane 3 change. Check the result against a few recent merged changes before relying on it.

## Find the lane

Run the installed suite, never a copy from the branch under review. Use the current target tip and the exact proposed commit.

```sh
python3 /path/to/review_lanes.py "$TARGET_SHA" "$HEAD_SHA" --repository "$CHECKOUT"
```

The script simulates the merge and routes what would actually land. It needs full history. The report gives the lane, and for each file its lane and reasons. `"review": null` means the target has no policy. The policy always comes from the target, so a change cannot relax its own review. An unreadable policy puts every file in Lane 3, which leaves a person able to approve the repair. A conflict or other error exits 2 with no lane. Treat that as Lane 3 until it is resolved.

For a stacked PR compare against the branch that will finally receive the work, not its parent branch. A new head or a target policy change needs a fresh result.

CI can add `--hold-lane-3` to exit 1 on Lane 3. Run the script and workflow from the protected target, and let the host's required approvals release the hold.

## Review by lane

Have an agent review and the author repair known defects before asking for a person's time. A changed head needs the reading again.

1. **Lane 1.** Confirm the checks ran on this head and that the listing still makes sense for what you see. Report any surprise as at least Lane 2.
2. **Lane 2.** Lead with the decision and what it changes. Point the person to the hunks that alter state, money, permissions, concurrency, error handling or a boundary, with the invariant each must keep. Say which hunks they can skip and why. The reviewing agent still reads the whole diff.
3. **Lane 3.** Every changed line includes deletions and the ordinary files in the same change. Put governance edits first and quote old and new wording side by side, including rules that became weaker or disappeared. Suggest a split when ordinary work makes up most of the reading. An agent's reading never satisfies this lane. Hold until the named person confirms they read every line of the exact head.

[Integration](../../clny-deliver-outcome/integration.md#hold-a-lane-3-change) enforces the hold for delegated outcomes.

## What this cannot establish

The routing is repeatable. In a small agent pilot lanes moved reading from docs and tests to sensitive changes and did not reduce the lines requested of a person, so do not adopt them expecting less review time. The record says a person attested to reading every line and cannot prove who they were or that they did. Branch protection and required reviewers on the host remain the real barrier to a direct push. The [release evidence](https://github.com/jeffdeville/clny-skills/blob/main/evals/review-lanes/README.md) says what has been tested and what remains open.
