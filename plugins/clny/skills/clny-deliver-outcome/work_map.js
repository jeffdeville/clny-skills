// Project the same change records into graph indicators and the reading pane.
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const kinds = ["Commit", "ADR", "Boundary", "Tool", "Strategy", "Trade-off"];
const glyphs = {
  Commit: '<circle cx="8" cy="8" r="3.4"/><path d="M1 8h3.6M11.4 8H15"/>',
  ADR: '<path d="M8 1l7 7-7 7-7-7Z"/>',
  Boundary: '<path d="M1 5h13l-3-3M15 11H2l3 3"/>',
  Tool: '<path d="M9 6a4 4 0 0 1 5-5l-3 3 1 1 3-3a4 4 0 0 1-5 5l-7 7-2-2Z"/>',
  Strategy: '<path d="M13 6a5.5 5.5 0 1 0-1 6M9 6h5V1"/>',
  "Trade-off": '<path d="M8 1l7 13H1Z M8 6v3M8 11v.2"/>',
};
function icon(t) {
  return (
    '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    glyphs[t] +
    "</svg>"
  );
}

const byId = (rows) => new Map(rows.map((r) => [r.id, r]));
const branches = byId(D.branches),
  steps = byId(D.steps),
  rows = byId(D.rows);
const parentStep = new Map(D.steps.flatMap((s) => s.members.map((id) => [id, s])));
const nodes = [],
  register = (x, kind) => {
    x.key = String(nodes.length);
    x.level = kind;
    nodes.push(x);
    return x;
  };
const overview = register({ title: D.title, ...D.overview }, "overview");
for (const [level, list] of [
  ["branch", D.branches],
  ["step", D.steps],
  ["row", D.rows],
]) {
  for (const node of list) register(node, level);
}
for (const s of D.steps) {
  s.changes = (s.changes || []).map((c) => ({ ...c, step: s.key, member: rows.get(c.by).key }));
}
const commits = D.steps.flatMap((s) => s.changes.filter((c) => c.kind === "Commit"));
const revisions = byId([]);
for (const c of commits) {
  if (!revisions.has(c.ref))
    revisions.set(c.ref, register({ title: c.text, ref: c.ref, files: [] }, "code"));
  const rev = revisions.get(c.ref);
  rev.files = [...new Set([...rev.files, ...(c.files || [])])];
}
function stepList(n) {
  if (n === overview) return D.steps;
  if (n.level === "branch") return D.steps.filter((s) => s.branch === n.id);
  if (n.level === "row") return [parentStep.get(n.id)].filter(Boolean);
  if (n.level === "code")
    return D.steps.filter((s) => s.changes.some((c) => c.kind === "Commit" && c.ref === n.ref));
  return [n];
}
function facts(n) {
  const all = stepList(n).flatMap((s) => s.changes);
  if (n.level === "row") return all.filter((c) => c.by === n.id);
  if (n.level === "code") return all.filter((c) => c.kind === "Commit" && c.ref === n.ref);
  return all;
}
function signals(n) {
  const list = facts(n);
  return kinds.flatMap((kind) => {
    const source = list.filter((c) => c.kind === kind);
    const total = ["Commit", "ADR"].includes(kind)
      ? new Set(source.map((c) => c.ref)).size
      : source.length;
    return total ? [{ kind, total, source }] : [];
  });
}
const button = (act, name, cls = "pill") =>
  '<button class="' + cls + '" data-act="' + act + '">' + name + "</button>";
const jump = (act, title, detail = "") =>
  button(act, esc(title) + (detail ? "<small>" + esc(detail) + "</small>" : ""), "jump");
const tag = (t) => '<div class="kicker">' + esc(t) + "</div>";
const section = (t, v, cls = "") =>
  v ? '<div class="' + cls + '"><h3>' + esc(t) + "</h3><p>" + esc(v) + "</p></div>" : "";
const link = (path, name) =>
  '<a rel="noreferrer" target="_blank" href="' + esc(path) + '">' + esc(name) + " ↗</a>";
function marks(n, compact = false) {
  return signals(n)
    .map(({ kind, total }) => {
      const count = ["Commit", "ADR"].includes(kind) ? total + " " : "";
      const label = count + kind + (kind === "Commit" && total > 1 ? "s" : "");
      const body =
        icon(kind) +
        (compact ? (kind === "Commit" ? String(total) : kind === "ADR" ? label : "") : label);
      return compact
        ? '<span class="flag f' + kind + '" title="' + label + '">' + body + "</span>"
        : button("signal/" + kind, body, "flag f" + kind);
    })
    .join("");
}
function explanation(c) {
  const step = nodes[c.step],
    who = nodes[c.member];
  const label = step.title + " · " + (who.job || who.role) + " · " + who.id;
  let out =
    '<div class="change" tabindex="-1" data-kind="' +
    c.kind +
    '"><span class="flag f' +
    c.kind +
    '">' +
    icon(c.kind) +
    c.kind +
    "</span>" +
    esc(c.status) +
    "<p>" +
    esc(c.text) +
    "</p><small>" +
    esc(label) +
    "</small>";
  if (c.ref) out += "<code>" + esc(c.ref) + "</code>";
  if (c.source) out += "<div>" + link(c.source, "Source evidence") + "</div>";
  if (c.kind === "Commit") out += button("enter/" + revisions.get(c.ref).key, "Trace revision ↗");
  return out + "</div>";
}
function indicators(n) {
  const list = facts(n);
  if (!list.length) return "";
  return '<div class="signals">' + marks(n) + "</div>";
}
function details(n) {
  return signals(n)
    .sort((a, b) => Number(a.kind === "Commit") - Number(b.kind === "Commit"))
    .map(({ source }) => source.map(explanation).join(""))
    .join("");
}
function status(n) {
  if (n.status) return n.status;
  if (n.level === "branch") return stepList(n).length + " steps";
  if (n.level === "row") return n.hidden ? "Status only" : n.end ? "Returned" : "Open";
  if (n.level === "code") return n.files.length + " linked paths";
  return n.members.length + " assignments";
}
function caption(n) {
  if (n === overview) return "All outcomes";
  if (n.level === "branch") return "Outcome";
  if (n.level === "step") return branches.get(n.branch).title;
  if (n.level === "row") return n.id + " · " + (n.job || n.role || "Status only");
  return n.ref.slice(0, 10);
}
function headline(n) {
  if (n.level === "row") return n.job || n.role || n.title;
  if (n.level === "branch" && state.focus) {
    const count = stepList(n).filter(matches).length;
    if (count) return n.title + " · " + count + " highlighted";
  }
  return n.title;
}
function matches(n) {
  return state.filter === "All"
    ? stepList(n).some((s) => s.significance)
    : facts(n).some((c) => c.kind === state.filter);
}
function canEnter(n) {
  return n.level !== "row" && !n.status && n !== current();
}
function story(n) {
  return (
    section("Why this came up", n.why) +
    section("What changed", n.what) +
    section("How it works", n.how, "mechanism") +
    section("For example", n.example, "box") +
    section("What remains open", n.open, "note") +
    section("Why this matters", n.significance)
  );
}
function person(n) {
  if (n.hidden) return section("Status only", "Details withheld.");
  const parent = rows.get(n.parent);
  return (
    section("Assignment", n.title) +
    section("Why this came up", n.trigger) +
    section("Reported result", n.result || "No return recorded.") +
    section("Next decision", n.next) +
    section(
      "Assigned under",
      parent ? parent.id + " · " + (parent.job || parent.role || parent.title) : "Root assignment",
    ) +
    section(
      "Context supplied",
      n.context || "Unknown. A role alone cannot establish independent review.",
    ) +
    n.evidence.map((e) => link(e.url, e.title)).join(" · ")
  );
}
function findings(n) {
  const members =
    n.level === "row" ? [n] : stepList(n).flatMap((s) => s.members.map((id) => rows.get(id)));
  return members
    .flatMap((row) =>
      (row.findings || []).map((f) => {
        const target = f.action && rows.get(f.action);
        return (
          section(row.id + " · " + (f.id || "Finding") + " · " + f.state, f.text) +
          section("Disposition", f.reason || f.check || f.evidence) +
          (target ? jump("locate/" + target.key, "Follow assignment " + target.id) : "")
        );
      }),
    )
    .join("");
}
function indexOfSteps(n) {
  const all = stepList(n),
    list = state.focus ? all.filter(matches) : all;
  const t = state.focus ? (state.filter === "All" ? "Consequential changes" : state.filter) : "Steps";
  return (
    '<div class="digest">' +
    tag(t + " · " + list.length) +
    list.map((s) => jump("spot/" + s.key, s.title, caption(s) + " · " + status(s))).join("") +
    (list.length ? "" : "<p>No matching steps. Other work remains visible on the graph.</p>") +
    "</div>"
  );
}

function inspector(n) {
  const preview = n !== current();
  const title = canEnter(n)
    ? button("enter/" + n.key, esc(n.title) + "<span>↗</span>", "heading")
    : esc(n.title);
  let out =
    '<div class="brief-top">' +
    tag(caption(n)) +
    (preview ? button("clear", "← Summary", "") : "") +
    "</div><h2>" +
    title +
    "</h2>";
  if (n.status)
    return out + section(n.status, "Details withheld. This entry is available for status only.");
  if (n === overview) {
    out += D.roots
      .map((id) => jump("spot/" + rows.get(id).key, rows.get(id).title, "Parent · " + id))
      .join("");
    out +=
      section("Outcome", D.summary) + section("Map coverage", D.warnings.slice(0, 4).join(" · "), "note");
    out +=
      "<small>" +
      D.rows.length +
      " assignments · " +
      D.steps.length +
      " steps · " +
      D.issues +
      " review issues · " +
      D.gaps +
      " open findings</small>";
  }
  out += indicators(n);
  if (n.level === "row") out += person(n);
  if (n.level === "code")
    out +=
      section(
        "Related revisions",
        "Dotted lines connect shared paths. These are candidates for inspection, not proof of a dependency.",
      ) + section("Paths", n.files.join(" · "));
  if (n.level === "branch" || n === overview) {
    if (state.focus) out += indexOfSteps(n);
    out += story(n);
    if (!state.focus) out += indexOfSteps(n);
  } else if (n.level === "step") {
    out += story(n) + details(n);
    for (const h of n.handoffs || []) out += section(h.from + " → " + h.to, h.text);
    for (const id of n.members) {
      const r = rows.get(id);
      out += jump("locate/" + r.key, (r.job || r.role) + " · " + id, r.title + " · " + status(r));
    }
  }
  if (n.level !== "step") out += details(n);
  if (n.level === "step" || n.level === "row") out += findings(n);
  if (preview && canEnter(n))
    out += button(
      "enter/" + n.key,
      n.level === "branch" ? "Explore branch ↗" : n.level === "code" ? "Recenter ↗" : "See assignments ↗",
      "pill primary",
    );
  return '<div class="brief">' + out + "</div>";
}
let state = { scope: overview.key, peek: "", mode: "work", focus: false, filter: "All" };
let items = [],
  edges = [],
  span = {},
  camera = { x: 0, y: 0, z: 1 },
  past = [],
  minifr = {},
  moved = false,
  drag = null,
  animation = null;
const W = 240,
  H = 150,
  DX = 304,
  DY = 188;
const current = () => nodes[state.scope];
const selectedKey = () => state.peek || state.scope;
const selected = () => nodes[selectedKey()];
function assignPositions(list, connections) {
  const incoming = new Map(list.map((x) => [x.key, []]));
  for (const { a, b } of connections) incoming.get(b).push(a);
  const depth = new Map();
  function column(k) {
    if (!depth.has(k)) depth.set(k, Math.max(0, ...incoming.get(k).map((p) => column(p) + 1)));
    return depth.get(k);
  }
  const cols = new Map(),
    width = Math.max(1, Math.ceil(Math.sqrt(list.length * 1.6)));
  list.forEach((node, j) => {
    const x = connections.length ? column(node.key) : j % width;
    if (!cols.has(x)) cols.set(x, []);
    cols.get(x).push(node);
  });
  const max = Math.max(1, ...Array.from(cols.values(), (c) => c.length));
  return Array.from(cols, ([x, col]) =>
    col.map((node, y) => ({ key: node.key, x: x * DX, y: (y + (max - col.length) / 2) * DY })),
  ).flat();
}
function layout() {
  const n = current();
  let list;
  edges = [];
  function connect(a, b, type = "") {
    edges.push({ a: a.key, b: b.key, type });
  }
  if (n === overview || n.level === "branch") {
    const lookup = n === overview ? branches : steps;
    list = n === overview ? D.branches : stepList(n);
    for (const item of list)
      for (const p of new Set([...(item.after || []), ...(item.informed_by || [])]))
        connect(lookup.get(p), item);
  } else if (n.level === "step") {
    list = n.members.map((id) => rows.get(id));
    if (state.mode === "owners") {
      const parents = new Set(list.map((row) => rows.get(row.parent)).filter(Boolean));
      for (const row of list) if (row.parent) connect(rows.get(row.parent), row, "report");
      list = [...new Set([...parents, ...list])];
    } else for (const h of n.handoffs || []) connect(rows.get(h.from), rows.get(h.to));
  } else {
    list = [n];
    for (const rev of revisions.values()) {
      if (rev === n || !rev.files.some((p) => n.files.includes(p))) continue;
      list.push(rev);
      connect(n, rev, "touch");
    }
  }
  items = assignPositions(list, edges);
  span = { w: Math.max(0, ...items.map((o) => o.x)) + W, h: Math.max(0, ...items.map((o) => o.y)) + H };
}
function card(o, active) {
  const n = nodes[o.key],
    selected = active === o.key || (stepList(n).includes(nodes[active]) && n.level === "branch");
  const chip = marks(n, true),
    title = headline(n),
    description = signals(n)
      .map((s) => s.kind)
      .join(", ");
  const tone =
    state.focus && ["step", "branch"].includes(n.level) ? (matches(n) ? " hot" : " quiet") : "";
  return (
    '<div class="card' +
    tone +
    '" style="left:' +
    o.x +
    "px;top:" +
    o.y +
    "px;width:" +
    W +
    "px;height:" +
    H +
    'px">' +
    '<button class="node ' +
    (n.status ? "warn " : "") +
    (selected ? "sel" : "") +
    '" data-key="' +
    o.key +
    '" data-act="peek/' +
    o.key +
    '" aria-pressed="' +
    selected +
    '" aria-label="' +
    esc("Read " + title + " " + description) +
    '" title="' +
    esc(title + " " + description) +
    '">' +
    '<span class="tag"><span>' +
    esc(caption(n)) +
    '</span></span><span class="title ' +
    (title.length > 40 ? "compact" : "") +
    '">' +
    esc(title) +
    '</span><span class="meta">' +
    esc(status(n)) +
    "</span>" +
    (chip ? '<span class="marks">' + chip + "</span>" : "") +
    "</button>" +
    (canEnter(n)
      ? '<button class="enter" aria-label="Explore ' +
        esc(title) +
        '" data-act="enter/' +
        o.key +
        '">↗</button>'
      : "") +
    "</div>"
  );
}

function draw() {
  let selected = selectedKey(),
    out = '<svg aria-hidden="true" class="edges" width="' + span.w + '" height="' + span.h + '"><defs>';
  for (let [name, color] of Object.entries({
    plain: "#89a6a0",
    on: "#128275",
    report: "#627b9f",
    touch: "#b28353",
  }))
    out +=
      '<marker id="m' +
      name +
      '" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path fill="' +
      color +
      '" d="M0,0L7,3.5L0,7Z"/></marker>';
  out += "</defs>";
  for (let e of edges) {
    const p = items.find((v) => v.key === e.a),
      q = items.find((v) => v.key === e.b);
    if (!p || !q) continue;
    let x = p.x + W,
      y = p.y + H / 2,
      u = q.x - 5,
      v = q.y + H / 2,
      mid = (x + u) / 2;
    let shape = "M" + x + " " + y + " C" + mid + " " + y + " " + mid + " " + v + " " + u + " " + v;
    let cls = e.type || ([e.a, e.b].includes(selected) ? "on" : "plain");
    out +=
      '<path data-from="' +
      esc(e.a) +
      '" data-to="' +
      esc(e.b) +
      '" class="edge ' +
      cls +
      '" d="' +
      shape +
      '" marker-end="url(#m' +
      cls +
      ')"/>';
  }
  world.innerHTML = out + "</svg>" + items.map((o) => card(o, selected)).join("");
}
function center(z, point) {
  const w = area.clientWidth,
    h = area.clientHeight - 70;
  camera = { x: w / 2 - point.x * z, y: h / 2 - point.y * z, z };
}
function fit(focus = false) {
  const w = area.clientWidth,
    h = Math.max(110, area.clientHeight - 86),
    z = Math.min((w - 52) / span.w, (h - 20) / span.h, 1.65);
  let sel = items.find((o) => o.key === selectedKey());
  let auto = focus && z < 0.72 && (current() !== overview || w < 810 || h < 380);
  if (auto && !sel) sel = items[0];
  const point = auto && sel ? { x: sel.x + W / 2, y: sel.y + H / 2 } : { x: span.w / 2, y: span.h / 2 };
  center(auto ? Math.max(z, 0.9) : z, point);
  if (auto && sel) {
    if (span.w * camera.z < w - 32) camera.x = (w - span.w * camera.z) / 2;
    else camera.x = Math.min(25, Math.max(w - 25 - span.w * camera.z, camera.x));
    if (span.h * camera.z < h - 12) camera.y = (h - span.h * camera.z) / 2;
    else camera.y = Math.min(16, Math.max(h - 16 - span.h * camera.z, camera.y));
  }
  paint();
}
function transform(c) {
  return "translate(" + c.x + "px," + c.y + "px) scale(" + c.z + ")";
}
function paint() {
  const { x, y, z } = camera;
  world.style.transform = transform(camera);
  $("#percent").value = Math.round(100 * z) + "%";
  let s = Math.min(136 / span.w, 68 / span.h),
    l = (154 - span.w * s) / 2,
    t = (85 - span.h * s) / 2;
  minifr = { l, t, s };
  mini.innerHTML =
    items
      .map(
        (o) =>
          '<rect x="' +
          (l + s * o.x) +
          '" y="' +
          (t + s * o.y) +
          '" width="' +
          W * s +
          '" height="' +
          H * s +
          '" rx="1" fill="' +
          (selectedKey() === o.key ? "#e88f4d" : "#65998f") +
          '"/>',
      )
      .join("") +
    '<rect x="' +
    Math.max(1, l - (x * s) / z) +
    '" y="' +
    Math.max(1, t - (y * s) / z) +
    '" width="' +
    Math.min(151, (area.clientWidth * s) / z) +
    '" height="' +
    Math.min(82, ((area.clientHeight - 62) * s) / z) +
    '" rx="2" fill="#20786c0b" stroke="#1e4949" stroke-width="1.5"/>';
}
function zoom(f, px = area.clientWidth / 2, py = (area.clientHeight - 70) / 2) {
  stop();
  const old = camera.z;
  camera.z = Math.max(0.08, Math.min(3.5, old * f));
  camera.x = px - ((px - camera.x) * camera.z) / old;
  camera.y = py - ((py - camera.y) * camera.z) / old;
  paint();
}

const $ = (s) => document.querySelector(s);
const area = $("#view"),
  world = $("#world"),
  side = $("aside"),
  mini = $("#mini"),
  modal = $("#modal");
function stop() {
  if (animation) {
    animation.cancel();
    animation = null;
  }
}
function chrome() {
  const n = current(),
    trail = [button("home", "All outcomes", "")];
  if (n.level === "step")
    trail.push(button("enter/" + branches.get(n.branch).key, esc(branches.get(n.branch).title), ""));
  if (n !== overview) trail.push("<b>" + esc(n.title) + "</b>");
  $("#trail").innerHTML = trail.join("<i>›</i>");
  $("h1").textContent = n === overview ? D.title : n.title;
  $("#guidance").textContent = "Select a card to read it here. Use ↗ to explore its graph.";
  $("#lens").hidden = n.level === "row" || n.level === "step" || n.level === "code";
  $("#lensButton").setAttribute("aria-pressed", String(state.focus));
  $("#signal").hidden = !state.focus;
  $("#signal").value = state.filter;
  $("#modes").innerHTML =
    n.level === "step"
      ? button(
          "mode/work",
          n.handoffs?.length ? "Handoffs" : "Recorded work",
          state.mode === "work" ? "active" : "",
        ) +
        button("mode/owners", "Assignment tree", state.mode === "owners" ? "active" : "") +
        facts(n)
          .filter((c) => c.kind === "Commit")
          .map((c) => button("enter/" + revisions.get(c.ref).key, "Trace " + c.ref.slice(0, 8)))
          .join("")
      : "";
  const label =
    n.level === "code"
      ? "Dotted · Shared file"
      : state.mode === "owners"
        ? "Dashed · Assigned under"
        : n.level === "step"
          ? "Recorded handoffs"
          : "Arrows · Informed the next step";
  $("#key").innerHTML =
    "<b>" +
    label +
    "</b><span>Drag to pan · Scroll to zoom · Esc to return</span>" +
    button("about", "Coverage & evidence", "");
  $("#back").disabled = !past.length;
}
function renderView(restore) {
  stop();
  layout();
  draw();
  chrome();
  side.innerHTML = inspector(selected());
  side.scrollTop = restore?.scroll || 0;
  if (restore) {
    camera = restore.camera;
    paint();
  } else fit(true);
}
function go(n, mode = "work", peek = "") {
  const anchor = items.find((o) => o.key === n.key),
    old = camera;
  past.push({ state: { ...state }, camera: { ...camera }, scroll: side.scrollTop });
  state = { ...state, scope: n.key, peek, mode };
  renderView();
  if (anchor && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const z = Math.min(0.4 * camera.z, (old.z * W) / span.w);
    const start = {
      x: old.x + (anchor.x + W / 2) * old.z - (z * span.w) / 2,
      y: old.y + (anchor.y + H / 2) * old.z - (z * span.h) / 2,
      z,
    };
    animation = world.animate(
      [
        { transform: transform(start), opacity: 0.4 },
        { transform: transform(camera), opacity: 1 },
      ],
      { duration: 380, easing: "ease-out" },
    );
  }
}
function preview(key) {
  state.peek = key;
  const active = selectedKey();
  for (const el of world.querySelectorAll(".node")) {
    const node = nodes[el.dataset.key];
    const on = node.key === active || (node.level === "branch" && stepList(node).includes(selected()));
    el.classList.toggle("sel", on);
    el.setAttribute("aria-pressed", String(on));
  }
  side.innerHTML = inspector(selected());
  side.scrollTop = 0;
  paint();
}
function updateLens(on, filter) {
  state.focus = on;
  state.filter = filter;
  draw();
  chrome();
  preview(state.peek);
}
function popup(kind) {
  const content = $("#content");
  if (kind === "find") {
    content.innerHTML =
      '<h2>Find work</h2><input id="query" placeholder="Step, assignment, revision or change" aria-label="Find work"><div id="hits"></div>';
    const search = () => {
      const q = $("#query").value.toLowerCase();
      $("#hits").innerHTML =
        nodes
          .filter(
            (n) =>
              n !== overview &&
              !n.hidden &&
              !n.status &&
              [n.id, n.title, n.job, n.ref, ...facts(n).map((c) => c.text)]
                .join(" ")
                .toLowerCase()
                .includes(q),
          )
          .map((n) => jump("locate/" + n.key, n.title, caption(n)))
          .join("") || "<p>No matching work.</p>";
    };
    $("#query").oninput = search;
    search();
  } else {
    content.innerHTML =
      "<h2>Coverage & evidence</h2>" +
      section("Checkpoint", D.head) +
      section(
        "Coverage",
        D.rows.length +
          " assignments · " +
          D.steps.length +
          " steps · " +
          D.issues +
          " review issues · " +
          D.gaps +
          " open findings",
      ) +
      section(
        "Follow a marker",
        "Select a card and then its named marker. Each entry names the source step and responsibility. Counts group distinct commit or decision references. A reported change does not establish acceptance or deployment.",
      ) +
      section(
        "Consequential changes",
        "The Foreman records why a mechanism, boundary, constraint or experiment changed the direction of the work. Use the dropdown to examine a single kind of change, including routine commits.",
      ) +
      section(
        "Limits",
        "This is one local checkpoint. Missing links are unknown. An assignment describes instructions and cannot prove what a reviewer saw. Held work stays status only.",
      ) +
      D.warnings.map((w) => section("Needs attention", w)).join("");
  }
  modal.showModal();
  if (kind === "find") $("#query").focus();
}
function act(action) {
  const [cmd, k] = action.split("/"),
    n = nodes[k];
  if (cmd === "find" || cmd === "about") {
    popup(cmd);
    return;
  }
  if (modal.open) modal.close();
  if (cmd === "signal") {
    const target = side.querySelector('[data-kind="' + k + '"]');
    if (target) {
      target.focus({ preventScroll: true });
      target.scrollIntoView({ block: "nearest" });
    }
  }
  if (cmd === "home") go(overview);
  if (cmd === "clear") preview("");
  if (cmd === "peek" || cmd === "spot") preview(k);
  if (cmd === "enter") go(n);
  if (cmd === "mode") go(current(), k);
  if (cmd === "locate") {
    if (n.level === "row") go(parentStep.get(n.id) || overview, "work", k);
    else if (n.level === "step") go(branches.get(n.branch), "work", k);
    else go(n);
  }
  if (cmd === "lens") updateLens(!state.focus, "All");
  if (cmd === "back" && past.length) {
    const old = past.pop();
    state = old.state;
    renderView(old);
  }
  if (cmd === "out") zoom(0.8);
  if (cmd === "in") zoom(1.25);
  if (cmd === "fit") {
    stop();
    fit();
  }
}
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-act]");
  if (!a) return;
  if (moved && e.detail && a.closest(".card")) {
    moved = false;
    return;
  }
  act(a.dataset.act);
});
document.addEventListener("keydown", (e) => {
  if (modal.open || e.metaKey || e.ctrlKey) return;
  let a = { Escape: "back", "+": "in", "=": "in", "-": "out", 0: "fit", "/": "find", Home: "home" }[
    e.key
  ];
  if (a) {
    e.preventDefault();
    act(a);
  }
});
area.onwheel = (e) => {
  e.preventDefault();
  let r = area.getBoundingClientRect();
  zoom(
    Math.exp(Math.max(-0.5, Math.min(0.5, -e.deltaY * 0.0025))),
    e.clientX - r.left,
    e.clientY - r.top,
  );
};
area.onpointerdown = (e) => {
  if (e.button || e.target.closest("#controls")) return;
  stop();
  moved = false;
  drag = { x: e.clientX, y: e.clientY, c: { ...camera }, id: e.pointerId };
};
area.onpointermove = (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  let x = e.clientX - drag.x,
    y = e.clientY - drag.y;
  if (!moved && Math.abs(x) + Math.abs(y) < 5) return;
  moved = true;
  area.classList.add("drag");
  area.setPointerCapture(e.pointerId);
  camera.x = drag.c.x + x;
  camera.y = drag.c.y + y;
  paint();
};
window.onpointerup = window.onpointercancel = () => {
  drag = null;
  area.classList.remove("drag");
};
mini.onclick = (e) => {
  let r = mini.getBoundingClientRect();
  stop();
  center(camera.z, {
    x: (((e.clientX - r.left) * 154) / r.width - minifr.l) / minifr.s,
    y: (((e.clientY - r.top) * 85) / r.height - minifr.t) / minifr.s,
  });
  paint();
};
window.onresize = () => {
  stop();
  fit(true);
};
$("#signal").onchange = (e) => updateLens(true, e.target.value);

document.title = D.title + " · Work map";
$(".receipt").textContent = "Snapshot " + D.head.slice(0, 8);
renderView();
