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
