// Optional interaction check. Run with Node and jsdom available, without fetching any packages.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { JSDOM } = require("jsdom");

const read = (name) => readFileSync(join(__dirname, "../../skills/clny-deliver-outcome", name), "utf8");
const end = "2026-02-03T10:00:00Z";
const assignment = 'Review / +&?#%"本';
const block = 'New titles / +&?#%"本';
const commit = "a".repeat(40);
const decision = {
  by: "Desk",
  at: end,
  reason: "Check receipts",
  source: "<desk>",
  scope: "b".repeat(64),
};
function row(id, title, time = end) {
  return {
    id,
    title,
    parent: "root",
    role: "Catalog",
    end: time,
    evidence: [],
    result: time && "Found books",
  };
}
function step(id, member) {
  return {
    id,
    title: id,
    branch: "books",
    members: [member],
    changes: [{ kind: "Commit", text: "Index donations", by: member, ref: commit }],
  };
}
const data = {
  head: "c".repeat(64),
  at: "2026-02-05T10:00:00Z",
  title: "Catalog delivery",
  revisions: [{ id: "audit", at: "2026-02-04T10:00:00Z" }],
  warnings: [],
  issues: 0,
  gaps: 0,
  roots: ["root"],
  tracking: {
    checked: end,
    parent: "catalog",
    items: {
      catalog: {
        title: "<desk>", priority: "Normal", owner: "Desk", state: "active", revision: "r1",
        criteria: "edition-1", approval: "scope-v1", url: "https://example.org/issues/6",
        pulls: [{ url: "https://example.org/pull/7", head: commit, base: "f".repeat(40), state: "open" }],
      },
    },
    bindings: { [block]: "catalog" },
    pending: { catalog: "private-key" },
  },
  branches: [
    { id: "books", title: "Donations" },
    { id: "~pending", title: "Needs grouping" },
  ],
  rows: [
    { ...row("root", "Find books", null), parent: null },
    row(assignment, "Check title search"),
    row("audit", "Check receipts", "2026-02-01T10:00:00Z"),
    row("cost", "Measure desk time"),
    row("pending", "Try aliases", null),
    { id: "held", title: "Status only", hidden: true },
  ],
  steps: [
    step("Receipts", "audit"),
    step("Timing", "cost"),
    {
      ...step(block, assignment),
      after: ["Receipts"],
      informed_by: ["Timing"],
      why: "Slow lookup",
      decisions: [
        { ...decision, id: "d1", kind: "approve", proposal: "d".repeat(64), current: false },
        { ...decision, id: "d2", kind: "revoke", current: true },
      ],
    },
    { id: "~0", title: "Try aliases", branch: "~pending", members: ["pending"] },
    { id: "held", title: "Held", status: "Held", branch: "books", members: ["held"] },
  ],
};
const html = read("map_template.html")
  .replace("__MAP_SCRIPT__", () => read("work_map.js"))
  .replace("__DATA__", () => JSON.stringify(data).replaceAll("<", "\\u003c"));
const errors = [];
const { window } = new JSDOM(html, {
  url: "file:///work-map.html#assignment=" + encodeURIComponent(assignment),
  runScripts: "dangerously",
  beforeParse(w) {
    w.addEventListener("error", (e) => errors.push(e.error));
    w.matchMedia = () => ({ matches: true });
    w.HTMLDialogElement.prototype.showModal = function () {
      this.open = true;
    };
    w.HTMLDialogElement.prototype.close = function () {
      this.open = false;
    };
  },
});
const find = (selector) => window.document.querySelector(selector);
const click = (selector) => find(selector).click();
const actOn = (action) => click('[data-act^="' + action + '/"]');
assert.deepEqual(errors, []);
assert.match(find("aside").textContent, /Check title search/);
assert.match(find("#activity").textContent, /2026-02-03/);
assert(find('aside a[href="https://example.org/issues/6"]'));
assert(find('aside a[href="https://example.org/pull/7"]'));
assert.match(find("aside").textContent, /Head in linked work/);
assert.match(find("aside").textContent, /Publication pending/);
assert(!find("aside desk"));
actOn("ask");
find("#question").value = "Can I trust the receipts? + / 0";
find("#question").dispatchEvent(new window.Event("input"));
const prompt = find("#prompt");
assert(prompt.readOnly);
for (const text of [
  find("#question").value,
  data.head,
  commit,
  "Slow lookup",
  "https://example.org/issues/6",
  "edition-1",
  "No writes",
  "unavailable evidence",
]) {
  assert(prompt.value.includes(text));
}
click('[data-act="copy"]');
assert.equal(prompt.selectionEnd, prompt.value.length);
click(".exit");
actOn("activity");
assert.match(window.document.activeElement.textContent, /Check title search/);
assert.match(find("#content").textContent, /Open assignments · 2/);
assert.match(find("#content").textContent, /Revised returns & findings/);
assert.equal(find("#content").textContent.match(/Latest visible return/g).length, 2);
assert(!find("#content").textContent.includes("held"));
click('#content a[href="#block=' + encodeURIComponent(block) + '"]');
assert.equal(window.location.hash, "#block=" + encodeURIComponent(block));
const review = find(".review").textContent;
for (const text of [
  "Other owning steps · Receipts, Timing",
  "Prerequisites · Receipts",
  "Context only · Timing",
  "Stale or superseded",
  "Revoked",
  "Scope matches",
  "Source · <desk>",
  "d".repeat(64),
])
  assert(review.includes(text));
assert(!find(".review desk"));
for (const action of ["preview", "approve", "accept", "revoke"]) {
  actOn(action);
  assert(find("#prompt").value.includes("No writes"));
  assert(find("#prompt").value.includes(data.head));
  click(".exit");
}
click("#back");
assert.equal(window.location.hash, "#assignment=" + encodeURIComponent(assignment));
for (const id of ["root", "pending"]) {
  click(".activity");
  click('#content a[href="#assignment=' + id + '"]');
  assert(!find('aside [data-act^="ask/"]'));
  assert(!find(".review"));
}
assert.deepEqual(errors, []);
window.close();
