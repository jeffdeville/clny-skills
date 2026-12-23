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
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => window.close());
