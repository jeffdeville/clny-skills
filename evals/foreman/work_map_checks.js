// Verify presentation functions on the data embedded in a generated map, without launching a browser.
const assert = require("node:assert/strict");
let checks = 0;
let cards = 0;
let layouts = 0;
function inspect() {
  layout();
  layouts++;
  const keys = new Set(items.map((i) => i.key));
  assert.equal(keys.size, items.length);
  for (const e of edges) assert(keys.has(e.a) && keys.has(e.b));
  for (const item of items) {
    const n = nodes[item.key];
    const html = inspector(n);
    const face = card(item, "");
    cards++;
    assert(face.includes('data-act="peek/' + item.key + '"'));
    for (const other of items) {
      if (item !== other) assert(Math.abs(item.x - other.x) >= W || Math.abs(item.y - other.y) >= H);
    }
    for (const { kind, source } of signals(n)) {
      checks++;
      assert(face.includes("flag f" + kind + '"'));
      assert(html.includes('data-act="signal/' + kind + '"'));
      assert(html.includes('data-kind="' + kind + '"'));
      for (const change of source) {
        assert(html.includes(esc(change.text)));
        if (change.source) assert(html.includes('href="' + esc(change.source) + '"'));
        if (change.ref) assert(html.includes(esc(change.ref)));
      }
    }
  }
}
for (const filter of ["All", ...kinds]) {
  state.filter = filter;
  state.focus = true;
  state.scope = overview.key;
  inspect();
  for (const b of D.branches) {
    state.scope = b.key;
    inspect();
  }
}
state.focus = false;
for (const n of [...D.steps, ...revisions.values()]) {
  if (n.status) continue;
  state.scope = n.key;
  for (const mode of ["work", "owners"]) {
    state.mode = mode;
    inspect();
  }
}
console.log(
  JSON.stringify({
    layouts,
    checks,
    cards,
    assignments: D.rows.length,
    steps: D.steps.length,
    commits: revisions.size,
    consequential: D.steps.filter((s) => s.significance).length,
  }),
);
