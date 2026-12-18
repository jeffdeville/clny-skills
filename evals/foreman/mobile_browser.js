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
  head: "a".repeat(64), rows: [row], branches: [], revisions: [],
  steps: [{id: "books", title: "Books", members: ["one"]}],
};
const find = selector => window.document.querySelector(selector);
let status = 200;
window.fetch = async path => ({
  ok: status === 200, status,
  json: async () => path === "/api/runs" ? {runs: [{id: "demo", label: "Catalog"}]} : data,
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
  await refresh(503);
  assert(!find("#prompt"));
  assert(!find("#run").options.length);
  await refresh(200);
  assert(find("#prompt").value.includes("include returns?"));
  await refresh(403);
  await refresh(200);
  assert(!find("#prompt").value.includes("include returns?"));
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => window.close());
