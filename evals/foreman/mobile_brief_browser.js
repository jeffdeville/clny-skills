// Check the reader's brief, discussion and refresh controls with local jsdom.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {JSDOM} = require("jsdom");
const read = file => readFileSync(join(__dirname, "../../skills/clny-deliver-outcome", file), "utf8");
const {window} = new JSDOM(read("mobile.html"), {
  runScripts: "outside-only", url: "https://catalog.example/#run=demo",
});
const data = {
  registration: "library", head: "a".repeat(64), title: "Catalog", issues: 2, gaps: 1, branches: [], revisions: [],
  rows: [{id: "zero", title: "Inventory", result: "Six"}, {id: "one", title: "Count", result: "Six books"}],
  steps: [{id: "count", title: "Total", members: ["zero"]}, {id: "books", title: "Donations", members: ["one"]}],
  brief: {
    promise: "Check donations", change: "Counted six", owner: "Sam", risk: "One duplicate",
    next: "Check identifiers", decision: "Keep both copies?",
    claims: [{block: "count", text: "Six books"}, {block: "books", text: "Two identical <titles>"}],
    review: {verdict: "disputed", by: "Pat", challenge: "Check the count"},
  },
};
const runs = [{id: "demo", label: "Library", project: "desk", projectName: "Desk"}];
const find = selector => window.document.querySelector(selector);
const done = () => new Promise(resolve => setImmediate(resolve));
async function navigate(hash) {
  const changed = new Promise(resolve => window.addEventListener("hashchange", resolve, {once: true}));
  window.location.hash = hash;
  await changed;
  await done();
}
async function refresh() {
  find("#refresh").click();
  await done();
}
window.scrollTo = () => {};
window.fetch = async path => ({ok: true, json: async () => path === "/api/runs" ? {runs} : data});
let copied;
window.navigator.clipboard = {writeText: async text => { copied = text; }};
window.eval(read("mobile.js"));

(async () => {
  await done();
  assert(find("#brief"));
  assert(find("#view").textContent.indexOf("Keep both copies?") < find("#view").textContent.indexOf("All work"));
  assert.match(find("#brief").textContent, /Disputed/);
  assert.match(find("#brief").textContent, /Check the count/);
  assert.match(find("#brief").textContent, /2 replay review issues · 1 open finding/);
  const claims = window.document.querySelectorAll("#brief article");
  assert.equal(claims.length, 2);
  const [evidence, discuss] = claims[1].querySelectorAll("a");
  assert(!decodeURIComponent(discuss.hash).includes("identical"));
  await navigate(evidence.hash);
  assert.equal(find("h1").textContent, "Donations");
  await navigate(discuss.hash);
  assert(find("#ask").open);
  find("#copy").click();
  for (const value of ["Use clny-discuss-work", data.head, '"run": "demo"', '"block": "books"',
    "Two identical <titles>", "Check the count", "Read-only request"]) assert(copied.includes(value));
  data.head = "b".repeat(64);
  await refresh();
  assert(!find("#prompt"));
  assert.match(find(".warn").textContent, /checkpoint/i);
  await navigate("#run=demo");
  data.brief_pending = true;
  await refresh();
  assert(!find("#view").textContent.includes("Two identical"));
  assert.match(find(".warn").textContent, /review/i);
  await navigate("#run=demo&block=books");
  find("#question").value = "Does this count both copies?";
  find("#question").dispatchEvent(new window.Event("input"));
  data.head = "c".repeat(64);
  await refresh();
  assert.match(find(".warn").textContent, /checkpoint/i);
  assert(find("#copy").disabled);
  find("#confirm").click();
  find("#copy").click();
  assert(copied.includes("Does this count both copies?"));
  assert(copied.includes(data.head));

  // Exercise catch-up fields (mandate, reversibility, judgment forks, blind spots, verdict gate).
  data.brief_pending = false;
  data.brief = {
    ...data.brief,
    mandate: "Verify all six donated books before opening the catalog.",
    reversibility: {status: "flagged", note: "Index updated; donation ledger untouched."},
    forks: [{
      id: "dup-policy",
      block: "books",
      question: "Keep both donated copies in the main catalog?",
      context: "Two copies share an identical title with separate donation receipts.",
      option_a: "Keep both copies with distinct barcodes.",
      option_b: "Archive the duplicate copy in overflow storage.",
      flip_condition: "Shelf space runs low.",
      rework_cost: "5 minutes to relabel.",
      agent_choice: "A",
      agent_rationale: "MOBILE_SECRET_RATIONALE preserves donation counts.",
    }],
    blind_spots: [{
      block: "books",
      kind: "unverified",
      blast_radius: "high",
      gap: "Physical shelf labels were not inspected.",
      cheapest_check: "Inspect the donation shelf directly.",
    }],
    folded_count: 3,
  };
  await navigate("#run=demo");
  assert(find("#brief").textContent.includes(data.brief.mandate));
  assert(find("#brief").textContent.includes("Flagged reversibility"));
  assert(find("#brief").textContent.includes("2 replay review issues · 1 open finding"));
  assert(find("#brief").textContent.includes("3 routine verified steps folded out of this brief."));
  assert.equal(window.document.querySelectorAll("#brief article").length, 2);
  // Anti-anchoring: rationale, switch trigger, rework, verdict, and timeline results stay withheld until resolved.
  assert(!find("#brief").innerHTML.includes("MOBILE_SECRET_RATIONALE"));
  assert(!find("#brief").innerHTML.includes("Shelf space runs low."));
  assert(!find("#brief").innerHTML.includes("5 minutes to relabel."));
  assert(!find("#brief").textContent.includes("Keep both copies?"));
  assert(!find("#timeline").textContent.includes("Six books"));
  assert(find("#brief .verdict-gate button"));

  // Discussing an unpicked fork collapses reports and omits answer, switch trigger, rework, step result, and gated review.
  const [, unpickedForkDiscuss] = find("#brief .fork").querySelectorAll("a");
  assert(!decodeURIComponent(unpickedForkDiscuss.hash).includes("MOBILE_SECRET_RATIONALE"));
  await navigate(unpickedForkDiscuss.hash);
  assert(find("#ask").open);
  assert(!Array.from(window.document.querySelectorAll("#view details")).some(d => d.id !== "ask" && d.open));
  find("#copy").click();
  assert(copied.includes("Use clny-discuss-work"));
  assert(copied.includes("dup-policy"));
  assert(copied.includes('"fork_withheld": true'));
  assert(copied.includes('"verdict_withheld": true'));
  assert(!copied.includes("MOBILE_SECRET_RATIONALE"));
  assert(!copied.includes("agent_choice"));
  assert(!copied.includes("Shelf space runs low."));
  assert(!copied.includes("5 minutes to relabel."));
  assert(!copied.includes("Six books"));
  assert(!copied.includes("Check the count"));

  // Return to brief: toggle verdict gate and confirm focus is preserved and timeline unlocks/re-hides.
  data.reports = [{id: "abc", title: "Donation counts"}];
  await navigate("#run=demo");
  assert(find(".reports").hidden);
  find("#brief .verdict-gate button").click();
  assert.equal(window.document.activeElement?.dataset.focusKey, "verdict-toggle");
  assert(find("#brief").textContent.includes("Keep both copies?"));
  assert(find("#timeline").textContent.includes("Six books"));
  assert(!find(".reports").hidden);
  find("#brief .verdict-toggle").click();
  assert(find(".reports").hidden);
  assert.equal(window.document.activeElement?.dataset.focusKey, "verdict-toggle");
  assert(!find("#brief").textContent.includes("Keep both copies?"));
  assert(!find("#timeline").textContent.includes("Six books"));

  // Pick Option B (disagrees with agent A) -> reveals rationale, switch trigger, rework, keeps focus, and unlocks verdict & timeline.
  find('#brief .fork [data-pick="B"]').click();
  assert.equal(window.document.activeElement?.dataset.focusKey, "pick:dup-policy:B");
  assert(find("#brief").textContent.includes("Flip needed · Agent chose A"));
  assert(find("#brief").textContent.includes("MOBILE_SECRET_RATIONALE"));
  assert(find("#brief").textContent.includes("Shelf space runs low."));
  assert(find("#brief").textContent.includes("5 minutes to relabel."));
  assert(find("#brief").textContent.includes("Keep both copies?"));
  assert(find("#timeline").textContent.includes("Six books"));

  // Failed refresh followed by Try again preserves picks on the same checkpoint.
  const goodFetch = window.fetch;
  window.fetch = async () => { throw new Error("offline"); };
  await refresh();
  assert(find("#view button").textContent === "Try again");
  window.fetch = goodFetch;
  find("#view button").click();
  await done();
  assert(find("#brief").textContent.includes("Flip needed · Agent chose A"));

  // Discuss this on the picked fork carries owner_pick, rationale, and unlocked review; fails closed on drift.
  const [, forkDiscuss] = find("#brief .fork").querySelectorAll("a");
  await navigate(forkDiscuss.hash);
  assert(find("#ask").open);
  find("#copy").click();
  for (const value of ["Use clny-discuss-work", "dup-policy", '"owner_pick": "B"',
    "MOBILE_SECRET_RATIONALE", "Check the count"]) {
    assert(copied.includes(value));
  }
  data.head = "d".repeat(64);
  await refresh();
  assert(!find("#prompt"));
  assert.match(find("h1").textContent, /Judgment fork unavailable/);

  // Discuss this on the blind spot carries blind_spot_index and fails closed on checkpoint drift.
  await navigate("#run=demo");
  const [, spotDiscuss] = find("#brief .spot").querySelectorAll("a");
  await navigate(spotDiscuss.hash);
  assert(find("#ask").open);
  find("#copy").click();
  for (const value of ["Use clny-discuss-work", '"blind_spot_index": 0',
    "Physical shelf labels were not inspected."]) {
    assert(copied.includes(value));
  }
  data.head = "e".repeat(64);
  await refresh();
  assert(!find("#prompt"));
  assert.match(find("h1").textContent, /Blind spot unavailable/);

  // Multi-topic reference fails closed.
  await navigate("#run=demo&block=books&registration=library&receipt=" + data.head + "&claim=0&fork=dup-policy&discuss=1");
  assert(!find("#prompt"));
  assert.match(find("h1").textContent, /Brief reference unavailable/);

  // pagehide clears in-memory fork picks; Skip & reveal moves focus to Discuss this.
  await navigate("#run=demo");
  find('#brief .fork [data-pick="A"]').click();
  assert(find("#brief").textContent.includes("Aligned · Keep"));
  window.dispatchEvent(new window.Event("pagehide"));
  await refresh();
  assert(!find("#brief").innerHTML.includes("MOBILE_SECRET_RATIONALE"));
  find("#brief .fork-skip").click();
  assert.equal(window.document.activeElement?.dataset.focusKey, "discuss-fork:dup-policy");
  assert(find("#brief").textContent.includes("MOBILE_SECRET_RATIONALE"));

  // Two-fork partial pick: discussing picked fork 0 while fork 1 is unresolved sets verdict_withheld without fork_withheld.
  data.head = "f".repeat(64);
  data.brief.forks.push({
    id: "shelf-order",
    block: "books",
    question: "Sort shelf by title or author?",
    context: "Both layouts fit the existing signage.",
    option_a: "Sort by title.",
    option_b: "Sort by author.",
    flip_condition: "Volunteers prefer author order.",
    rework_cost: "10 minutes.",
    agent_choice: "A",
    agent_rationale: "SECOND_FORK_RATIONALE",
  });
  await refresh();
  find('#brief .fork[data-fork="dup-policy"] [data-pick="B"]').click();
  const [, partialForkDiscuss] = find('#brief .fork[data-fork="dup-policy"]').querySelectorAll("a");
  await navigate(partialForkDiscuss.hash);
  find("#copy").click();
  assert(copied.includes('"owner_pick": "B"'));
  assert(copied.includes('"verdict_withheld": true'));
  assert(!copied.includes('"fork_withheld"'));
  assert(!copied.includes("without disclosing which option was implemented"));
  assert(!copied.includes("Check the count"));
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => window.close());

