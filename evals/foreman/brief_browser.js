// Run with Node and jsdom available to exercise the standalone brief and its map links.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { JSDOM } = require("jsdom");

const block = 'Returns / "A" + 本';
const claim = "One <missing> return";
const checkpoint = {
  head: "a".repeat(64),
  at: "2026-12-20T09:00:00Z",
  revision: "catalog-r3",
  title: "Find donated books",
  issues: 2,
  gaps: 1,
  warnings: [],
  roots: ["root"],
  revisions: [],
  branches: [{ id: "books", title: "Catalog" }],
  steps: [{ id: block, title: "Verify returns", branch: "books", members: ["audit"] }],
  rows: [
    { id: "root", title: "Inventory", parent: null },
    {
      id: "audit",
      title: "Compare receipts",
      parent: "root",
      end: "2026-12-20T08:00:00Z",
      evidence: [],
    },
  ],
  brief: {
    promise: "Find every title.",
    change: "Nine titles are searchable.",
    risk: "A donation could be lost.",
    owner: "Desk",
    next: "Check the shelf.",
    decision: "Hold the sale?",
    review: { verdict: "disputed", by: "Auditor", challenge: "One receipt is absent." },
    claims: [{ block, text: claim }],
  },
};
function openMap(data, hash = "") {
  const read = (name) =>
    readFileSync(join(__dirname, "../../skills/clny-deliver-outcome", name), "utf8");
  const html = read("map_template.html")
    .replace("__MAP_SCRIPT__", () => read("work_map.js"))
    .replace("__DATA__", () => JSON.stringify(data).replaceAll("<", "\\u003c"));
  const { window } = new JSDOM(html, {
    url: "file:///work-map.html" + hash,
    runScripts: "dangerously",
    beforeParse(w) {
      w.matchMedia = () => ({ matches: true });
      w.HTMLDialogElement.prototype.showModal = function () {
        this.open = true;
      };
      w.HTMLDialogElement.prototype.close = function () {
        this.open = false;
      };
    },
  });
  return { window, find: (selector) => window.document.querySelector(selector) };
}

{
  const { window, find } = openMap(checkpoint);
  assert(find("main").hidden);
  const brief = find("#brief");
  assert.equal(window.getComputedStyle(find("#lens")).display, "none");
  for (const text of [
    claim,
    "disputed",
    "Auditor",
    "One receipt is absent.",
    "2 replay review issues",
    "1 open finding",
  ]) {
    assert(brief.textContent.includes(text));
  }
  assert(!find("#brief missing"));
  find('#brief [data-act="discuss/0"]').click();
  const question = find("#question");
  question.value = "Which receipt is missing?";
  question.dispatchEvent(new window.Event("input"));
  const prompt = find("#prompt");
  assert(prompt.readOnly);
  for (const text of [
    question.value,
    "clny-discuss-work",
    claim,
    JSON.stringify(block),
    checkpoint.head,
    checkpoint.at,
    checkpoint.revision,
    "No writes",
  ])
    assert(prompt.value.includes(text));
  find(".exit").click();
  find('#brief a[href^="#block="]').click();
  assert.equal(window.location.hash, "#block=" + encodeURIComponent(block));
  assert(brief.hidden && !find("main").hidden);
  assert.match(find("aside").textContent, /Verify returns/);
  find('[data-act="brief"]').click();
  assert(!brief.hidden);
  assert.equal(window.location.hash, "");
  find('[data-act="map"]').click();
  assert(!find("main").hidden);
  window.close();
}
{
  const { window, find } = openMap({ ...checkpoint, brief: undefined, brief_pending: true });
  assert.match(find("#brief").textContent, /pending/i);
  assert(!find('#brief [data-act^="discuss"]'));
  window.close();
}
{
  const { window, find } = openMap(checkpoint, "#assignment=audit");
  assert(!find("main").hidden);
  assert.match(find("aside").textContent, /Compare receipts/);
  window.close();
}
{
  const preview = {
    proposal: "f".repeat(64),
    stops: [],
    extra: [],
    unmapped: [],
    missing: [],
    change: {
      selected: [block],
      peers: [],
      commits: [],
      conflicts: [],
      prerequisites: [],
      landed: [],
      files: [],
    },
  };
  const { window, find } = openMap({ ...checkpoint, preview });
  assert(!find("main").hidden);
  assert.match(find("aside").textContent, /Integration preview/);
  assert(find("aside").textContent.includes(preview.proposal));
  window.close();
}
{
  const catchup = {
    ...checkpoint,
    brief: {
      ...checkpoint.brief,
      mandate: "Verify all donated titles before opening the catalog.",
      reversibility: { status: "flagged", note: "Catalog index rebuilt; archive untouched." },
      forks: [
        {
          id: "dup-handling",
          block,
          question: "How should duplicate donated titles be listed?",
          context: "Two boxes contain copies of the same edition with separate receipts.",
          option_a: "List each copy under its own barcode so audits match receipts.",
          option_b: "Collapse identical editions into one title row with a quantity counter.",
          flip_condition: "Readers prefer fewer rows over per-copy receipt traceability.",
          rework_cost: "20 minutes to regroup the index.",
          agent_choice: "A",
          agent_rationale: "SECRET_RATIONALE_FORK_ZERO keeps receipt audits one-to-one.",
        },
        {
          id: "shelf-hold",
          block,
          question: "Hold display until the missing receipt is found?",
          context: "Nine of ten receipts matched; one donation slip is missing.",
          option_a: "Keep the shelf closed until the tenth slip is verified.",
          option_b: "Publish the nine matched titles and quarantine the tenth.",
          flip_condition: "Opening today matters more than complete first-day coverage.",
          rework_cost: "5 minutes to toggle quarantine.",
          agent_choice: "B",
          agent_rationale: "SECRET_RATIONALE_FORK_ONE unblocks nine verified titles.",
        },
      ],
      blind_spots: [
        {
          block,
          kind: "substitute",
          blast_radius: "high",
          gap: "Automated check scanned the <index> file, not the physical shelf.",
          cheapest_check: "Spot-check three physical spines against the catalog.",
        },
      ],
      folded_count: 4,
    },
  };
  const { window, find } = openMap(catchup);
  const brief = find("#brief");
  assert.equal(find("#brief .mandate p").textContent, catchup.brief.mandate);
  assert(brief.textContent.includes("Flagged reversibility"));
  assert(brief.textContent.includes("How should duplicate donated titles be listed?"));
  assert(brief.textContent.includes("Spot-check three physical spines"));
  assert(brief.textContent.includes("4 routine verified steps folded out of this brief. Inspect"));
  assert(!find("#brief index"));

  // Before any pick: rationale, flip_condition, rework_cost, and top-level verdict stay out of the DOM.
  assert(!brief.innerHTML.includes("SECRET_RATIONALE_FORK_ZERO"));
  assert(!brief.innerHTML.includes("SECRET_RATIONALE_FORK_ONE"));
  assert(!brief.innerHTML.includes("Readers prefer fewer rows"));
  assert(!brief.innerHTML.includes("20 minutes to regroup"));
  assert(!brief.textContent.includes("Hold the sale?"));
  assert(!brief.textContent.includes("One receipt is absent."));
  assert(find('#brief [data-act="reveal-summary"]'));

  // Discussing an unpicked fork omits agent_choice, rationale, switch trigger, rework, step result, and gated review.
  find('#brief [data-act="discuss-fork/0"]').click();
  assert(find("#prompt").value.includes("clny-discuss-work"));
  assert(find("#prompt").value.includes("dup-handling"));
  assert(find("#prompt").value.includes('"fork_withheld": true'));
  assert(find("#prompt").value.includes('"verdict_withheld": true'));
  assert(!find("#prompt").value.includes("SECRET_RATIONALE_FORK_ZERO"));
  assert(!find("#prompt").value.includes("agent_choice"));
  assert(!find("#prompt").value.includes("Readers prefer fewer rows"));
  assert(!find("#prompt").value.includes("20 minutes to regroup"));
  assert(!find("#prompt").value.includes("One receipt is absent."));
  find(".exit").click();

  // Manual reveal shows verdict, preserves focus, and offers Hide button while forks remain unresolved.
  find('#brief [data-act="reveal-summary"]').click();
  assert.equal(window.document.activeElement?.dataset.act, "reveal-summary");
  assert(brief.textContent.includes("Hold the sale?"));
  assert(brief.textContent.includes("Hide agent recommendation"));
  find('#brief [data-act="reveal-summary"]').click();
  assert(!brief.textContent.includes("Hold the sale?"));

  // Pick disagreeing Option B on fork 0 -> reveals Flip needed, rationale, switch trigger & rework; verdict stays gated.
  find('#brief [data-act="pick/0/B"]').click();
  assert.equal(window.document.activeElement?.dataset.act, "pick/0/B");
  assert(brief.textContent.includes("Flip needed · Agent chose A"));
  assert(brief.textContent.includes("SECRET_RATIONALE_FORK_ZERO"));
  assert(brief.textContent.includes("Readers prefer fewer rows"));
  assert(brief.textContent.includes("20 minutes to regroup"));
  assert(!brief.innerHTML.includes("SECRET_RATIONALE_FORK_ONE"));
  assert(!brief.textContent.includes("Hold the sale?"));

  // Discussing picked fork 0 while fork 1 is still unpicked keeps verdict_withheld without setting fork_withheld.
  find('#brief [data-act="discuss-fork/0"]').click();
  assert(find("#question").value.includes("Option B"));
  assert(find("#prompt").value.includes('"owner_pick": "B"'));
  assert(find("#prompt").value.includes('"verdict_withheld": true'));
  assert(!find("#prompt").value.includes('"fork_withheld"'));
  assert(!find("#prompt").value.includes("without disclosing which option was implemented"));
  assert(find("#prompt").value.includes("SECRET_RATIONALE_FORK_ZERO"));
  assert(!find("#prompt").value.includes("One receipt is absent."));
  find(".exit").click();

  // Skip & reveal on fork 1 unlocks verdict automatically and moves focus to Discuss this.
  find('#brief [data-act="pick/1/reveal"]').click();
  assert.equal(window.document.activeElement?.dataset.act, "discuss-fork/1");
  assert(brief.textContent.includes("Agent: Option B"));
  assert(brief.textContent.includes("SECRET_RATIONALE_FORK_ONE"));
  assert(brief.textContent.includes("Hold the sale?"));
  assert(brief.textContent.includes("One receipt is absent."));
  assert(!find('#brief [data-act="reveal-summary"]'));

  // Discussing blind spot 0 prepares a clny-discuss-work prompt with blind_spot_index and revealed review.
  find('#brief [data-act="discuss-spot/0"]').click();
  assert(find("#prompt").value.includes("clny-discuss-work"));
  assert(find("#prompt").value.includes('"blind_spot_index": 0'));
  assert(find("#prompt").value.includes("Spot-check three physical spines"));
  assert(find("#prompt").value.includes("One receipt is absent."));
  find(".exit").click();
  window.close();
}

