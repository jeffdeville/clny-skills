// Exercise checkpoint changes, dropped connections and access withdrawal with Node and local jsdom.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { JSDOM } = require("jsdom");
const read = name => readFileSync(join(__dirname, "../../skills/clny-deliver-outcome", name), "utf8");
const { window } = new JSDOM(read("mobile.html"), {
  runScripts: "outside-only",
  url: "https://catalog.example/#run=demo&block=books",
});
const row = {
  id: "one", title: "New donations", result: "Old result",
  evidence: [{title: "Bad link", url: "https://test.invalid:bad/"}],
};
const data = {
  registration: "original", head: "a".repeat(64), rows: [row], branches: [], revisions: [],
  steps: [{id: "books", title: "Books", members: ["one"]}],
};
const find = selector => window.document.querySelector(selector);
let checking = false;
let soon;
const later = window.setTimeout.bind(window);
window.setTimeout = (task, delay) => delay === 5000 ? (soon = task, 0) : later(task, delay);
let status = 200;
const catalog = {id:"demo", label:"Catalog", project:"library", projectName:"Library", state:"Open"};
let runs = [catalog];
window.fetch = async path => ({
  ok: status === 200, status,
  json: async () => path === "/api/runs" ? {runs} : checking ? {checking} : data,
});
window.scrollTo = () => {};
window.eval(read("mobile.js"));
const done = () => new Promise(resolve => setImmediate(resolve));
const refresh = async code => {
  status = code;
  find("#refresh").click();
  await done();
};
(async () => {
  await done();
  assert(find("#view").textContent.includes("Bad link"));
  assert(!find(".source"));
  find("#ask").open = true;
  find("#review").click();
  find("#question").value = "Does the count include returns?";
  find("#question").dispatchEvent(new window.Event("input"));
  row.result = "Verified result";
  data.head = "b".repeat(64);
  await refresh(200);
  assert(find("#review").checked);
  assert(find("#prompt").value.includes("include returns?"));
  assert(find("#prompt").value.includes(data.head));
  assert(!find("#prompt").value.includes("Old result"));
  // A large run stays readable while its next checkpoint is verified.
  checking = true;
  await refresh(200);
  assert(find("#prompt").value.includes(data.head));
  assert(find("#status").textContent.includes("last one verified"));
  checking = false;
  Object.defineProperty(window.document, "hidden", {configurable: true, value: false});
  soon();
  await done();
  assert(!find("#status").textContent.includes("Checking"));
  await refresh(503);
  assert(find("#status").textContent.includes("viewer is running"));
  assert(!find("#prompt"));
  assert(!find("#run").options.length);
  await refresh(200);
  assert(find("#prompt").value.includes("include returns?"));
  await refresh(403);
  await refresh(200);
  assert(!find("#prompt").value.includes("include returns?"));
  find("#question").value = "Must stay private";
  find("#question").dispatchEvent(new window.Event("input"));
  data.registration = "replacement";
  await refresh(200);
  assert(!find("#prompt").value.includes("Must stay private"));
  runs = [catalog, {...catalog, id:"second", project:"another", state:"Awaiting input", gaps:2},
    ...[1, 3, 2, 4].map(day => ({...catalog, id:"book" + day, state:"Completed", at:"2026-01-0" + day}))];
  async function navigate(hash) {
    const changed = new Promise(resolve => window.addEventListener("hashchange", resolve, {once:true}));
    window.location.hash = hash;
    await changed;
    await done();
  }
  await navigate("");
  assert.equal(window.document.querySelectorAll(".project").length, 2);
  assert.equal(window.document.querySelectorAll(".run-card").length, 6);
  assert(find("#view").textContent.includes("2 open findings"));
  assert(find(".project details .run-card").href.endsWith("run=book1"));
  // A title already on the page stays while that run's next checkpoint is verified.
  runs = runs.map(item => item.id === "book1" ? {...item, label:"Large run", state:"Checking", at:undefined} : item);
  await refresh(200);
  const large = find('.run-card[href$="run=book1"]');
  assert(large.textContent.includes("Checking") && large.textContent.includes("Catalog"));
  data.reports = [{id: "abc", title: "Donations"}];
  await navigate("#run=demo");
  assert.equal(find(".reports .card").textContent, "Donations");
  await navigate(find(".reports .card").hash);
  const frame = find("iframe");
  assert.equal(frame.getAttribute("sandbox"), "allow-scripts");
  assert.equal(frame.getAttribute("src"), "/reports/demo/abc");
  await refresh(200);
  assert.equal(find("iframe"), frame);
  data.reports = [];
  await refresh(200);
  assert(!find("iframe"));
  assert(find("#view").textContent.includes("Report unavailable"));
  await navigate("#run=demo&block=books");
  assert(find("#prompt"));
  const visible = value => {
    Object.defineProperty(window.document, "hidden", {configurable: true, value: !value});
    window.document.dispatchEvent(new window.Event("visibilitychange"));
  };
  visible(false);
  assert(!find("#prompt"));
  runs = [];
  visible(true);
  assert(!find("#prompt"));
  await done();
  assert(!find("#prompt"));
  assert(!find("#view").textContent.includes("Library"));
  assert(find("#view").textContent.includes("No visible runs"));
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => window.close());
