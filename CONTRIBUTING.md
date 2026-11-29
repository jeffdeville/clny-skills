# Contributing

Keep skills portable between Codex and Claude Code. Use standard SKILL.md frontmatter with name and description, relative links, and generic capabilities rather than hardcoded tool names or personal paths. Keep the five-skill suite installable together. The suite has one version: every skill frontmatter carries the same number, and every release adds an entry with acceptance criteria to the suite changelog under clny-configure. The shared intent contract lives under clny-find-requirements; reference it rather than duplicating its rules.

Keep inference, owner decisions about a change, planning, review, and documentation curation separate. The one owner interview inside curation is the repository charter, which records standing responsibilities and never a change; it reuses the interview conduct in clny-plan-requirements rather than restating it. Use the [verification guide](evals/README.md) to choose a check for the affected behavior. Do not include private company/customer examples in the distributable fixtures.

Review Markdown links and frontmatter before sharing. When repeating a client walkthrough, use a fresh context with the expected answer withheld and isolate its writes. Record client/model, skill revision, prompt, evidence available, observed outcome, and limitations. A self-review is not an independent behavioral evaluation. Structural validation is not proof of agent performance.

When a workflow changes, update its skill-directory README and visual alongside the instructions. Link the reader guide from the root workflow table. Use a flowchart for decisions and handoffs, and a state diagram when a recorded status has meaningful transitions. Documentation must describe actual behavior and distinguish planned checks from completed checks. Keep package instructions and routing aligned when responsibilities change. Do not introduce an implementation skill or automatic PR publication implicitly.

## Check a release candidate

Edit each shared practice in its owning [component guide](skills/clny-configure/references/guides/README.md). Record its scope, a decision or failure it helps with, and the circumstances where the existing solution should stand. Tool setup, providers, stronger gates and new data transfers require project adoption. Preserve required asset modes and relative references for copied installations.

Run `uv run --no-project python scripts/check_suite.py` at the repository root with Git and Pandoc available. The check follows editor and human entry points, verifies release metadata and runs the existing configure and verifier tests. For behavioral verification of the merger, use the owner's [configured-route walkthrough](docs/plans/merge-colony-plugins.md#trace-configured-guidance-after-the-merger) and bounded evidence from actual work. For consumer changes, use the [migration and rollback procedure](docs/merger-migration.md). Record client observations and unavailable operations separately.
