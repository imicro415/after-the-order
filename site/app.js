const $ = (id) => document.getElementById(id);
const LANES = { federal: "Federal order", state: "State law", org: "Organization’s model text" };
const byId = Object.fromEntries(DATA.items.map((i) => [i.id, i]));

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids);
  return n;
}
function svg(tag, attrs = {}, text) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text) n.textContent = text;
  return n;
}

const W = 960, LEFT = 220, RIGHT = 24, ROW = 32, TOP = 28, LANE_GAP = 30;
const t = (d) => Date.parse(d + "T00:00:00Z");
const T0 = t("2020-09-01"), T1 = t("2023-01-15");
const x = (d) => LEFT + ((t(d) - T0) / (T1 - T0)) * (W - LEFT - RIGHT);
const fmt = (d) => new Date(t(d)).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

function drawTimeline() {
  const root = $("timeline");
  const y = {};
  let cy = TOP;
  const lanes = [];
  for (const lane of Object.keys(LANES)) {
    cy += LANE_GAP;
    lanes.push([lane, cy - 8]);
    for (const i of DATA.items.filter((i) => i.lane === lane)) { y[i.id] = cy + ROW / 2; cy += ROW; }
  }
  const H = cy + 8;
  root.setAttribute("viewBox", `0 0 ${W} ${H}`);

  for (const [d, label] of [["2021-01-01", "Jan 2021"], ["2021-07-01", "Jul 2021"], ["2022-01-01", "Jan 2022"], ["2022-07-01", "Jul 2022"], ["2023-01-01", "Jan 2023"]]) {
    root.append(svg("line", { class: "gridline", x1: x(d), x2: x(d), y1: TOP, y2: H }));
    root.append(svg("text", { class: "tick", x: x(d), y: TOP - 10, "text-anchor": "middle" }, label));
  }
  for (const [lane, ly] of lanes) root.append(svg("text", { class: "lane", x: 8, y: ly }, LANES[lane]));

  const linkLayer = svg("g");
  root.append(linkLayer);
  DATA.links.forEach((l) => {
    const [a, b] = [byId[l.a], byId[l.b]];
    const [x1, y1, x2, y2] = [x(l.da), y[a.id], x(l.db), y[b.id]];
    const bend = Math.max(24, (x2 - x1) / 2);
    l.node = svg("path", { class: "link", d: `M${x1},${y1} C${x1 + bend},${y1} ${x2 - bend},${y2} ${x2},${y2}` });
    linkLayer.append(l.node);
  });

  for (const i of DATA.items) {
    const color = `var(--${i.lane})`;
    const g = svg("g", { class: "item", tabindex: 0, role: "button", "aria-label": `${i.label}. ${i.when}` });
    g.append(svg("rect", { class: "hit", x: 1, y: y[i.id] - ROW / 2 + 1, width: W - 2, height: ROW - 2, rx: 4 }));
    g.append(svg("text", { x: 8, y: y[i.id] + 4.5 }, i.label));
    if (i.start) g.append(svg("line", { x1: x(i.start), x2: x(i.date), y1: y[i.id], y2: y[i.id], style: `stroke:${color}` }));
    for (const [d] of i.points) g.append(svg("circle", { cx: x(d), cy: y[i.id], r: 6, style: `fill:${color}` }));
    g.addEventListener("click", () => select(i.id));
    g.addEventListener("focus", () => select(i.id));
    g.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") select(i.id); });
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(i.id); } });
    i.node = g;
    root.append(g);
  }

  for (const [lane, label] of Object.entries(LANES)) $("legend").append(el("span", {}, el("i", { style: `background:var(--${lane})` }), label));
  $("legend").append(el("span", {}, el("i", { class: "line" }), "Shared passage"));
  $("legend").append(el("span", {}, "Dot: a version with the shared language. Bar: order in force, or bill pending"));
}

let current;
function select(id) {
  if (id === current) return;
  current = id;
  const item = byId[id];
  for (const i of DATA.items) {
    i.node.classList.toggle("on", i.id === id);
    i.node.setAttribute("aria-pressed", i.id === id);
  }
  const mine = DATA.links.filter((l) => l.a === id || l.b === id);
  for (const l of DATA.links) l.node.classList.toggle("on", mine.includes(l));
  mine.forEach((l) => l.node.parentNode.append(l.node));

  const link = el("a", { href: item.url }, "Source");
  const meta = el("p", {}, item.when + ". ");
  if (item.lane !== "federal") meta.append(`${item.basis ? item.basis : item.id === "kurtz" ? "First version contains" : item.lane === "state" ? "As enacted, contains" : "Contains"} ${item.exact}% of the order’s definitions word for word, ${item.normalized}% adjusted. `);
  meta.append(link);
  const versions = item.lane === "federal" ? [] : [el("p", {}, item.points.map(([d, what]) => `${fmt(d)}: ${what}`).join(". ") + ".")];
  const list = el("ul");
  for (const l of mine) {
    const other = byId[l.a === id ? l.b : l.a];
    list.append(el("li", {}, `Shared with ${other.label} (${fmt(l.a === id ? l.db : l.da)})`, el("q", {}, l.quote)));
  }
  if (!mine.length) list.append(el("li", {}, "No shared passage identified with the other texts here."));
  $("detail").replaceChildren(el("h3", {}, item.label), meta, ...versions, list);
}

function drawTable() {
  const head = el("tr", {}, el("th", {}, "Text"), el("th", {}, "Date"), el("th", { class: "num" }, "Exact"), el("th", { class: "num" }, "Adjusted"), el("th", {}, "Shares a passage with"));
  const rows = DATA.items.map((i) => {
    const others = DATA.links.filter((l) => l.a === i.id || l.b === i.id).map((l) => byId[l.a === i.id ? l.b : l.a].label);
    const pct = (v) => (i.lane === "federal" ? "–" : v + "%");
    return el("tr", {}, el("td", {}, i.label), el("td", {}, i.when), el("td", { class: "num" }, pct(i.exact)), el("td", { class: "num" }, pct(i.normalized)), el("td", {}, [...new Set(others)].join("; ") || "None identified"));
  });
  $("table").append(el("thead", {}, head), el("tbody", {}, ...rows));
}

function showDiff(d) {
  for (const b of $("tabs").children) b.setAttribute("aria-pressed", b.dataset.id === d.id);
  const rows = d.rows.map((r) => {
    const right = el("div");
    if (!r.right) { right.className = "none"; right.textContent = "Not in this law’s list."; }
    else for (const [text, same] of r.right) right.append(same ? el("mark", { class: d.lane }, text) : text);
    return el("div", { class: "pair" }, el("div", {}, r.left), right);
  });
  $("diff").replaceChildren(el("div", { class: "pair head" }, el("div", {}, d.left), el("div", {}, d.right)), ...rows);
}
for (const d of DATA.diffs) {
  const b = el("button", { type: "button", "data-id": d.id }, d.id === "cfra" ? "Idaho and Citizens for Renewing America" : d.right);
  b.addEventListener("click", () => showDiff(d));
  $("tabs").append(b);
}

function drawVersions(id, versions, markSame, cls) {
  for (const c of versions) {
    const text = el("div", { class: "wording" });
    for (const [s, same] of c.runs) {
      if (same !== markSame || !s.trim()) text.append(s);
      else text.append(s.match(/^\s*/)[0], el("mark", { class: cls }, s.trim()), s.match(/\s*$/)[0]);
    }
    const li = el("li", {}, el("div", { class: "who" }, el("i", { style: `background:var(--${c.lane})` }), `${c.when}. ${c.label}`), text);
    if (c.note) li.append(el("div", { class: "note" }, c.note));
    $(id).append(li);
  }
}
drawVersions("clause", DATA.clause, false, "state");
drawVersions("feeling", DATA.feeling, true, "federal");

const TILES = [
  "AK .. .. .. .. .. .. .. .. .. ME",
  ".. .. .. .. .. .. .. .. .. VT NH",
  "WA ID MT ND MN IL WI MI NY RI MA",
  "OR NV WY SD IA IN OH PA NJ CT ..",
  "CA UT CO NE MO KY WV VA MD DE ..",
  ".. AZ NM KS AR TN NC SC DC .. ..",
  ".. .. .. OK LA MS AL GA .. .. ..",
  "HI .. .. TX .. .. .. .. FL .. ..",
];
const KINDS = { clause: "Enacted a version of the clause", none: "Examined; no version in the enacted law", unseen: "Not examined" };
TILES.forEach((row, r) => row.split(" ").forEach((st, c) => {
  if (st === "..") return;
  const kind = DATA.map.clause.includes(st) ? "clause" : DATA.map.none.includes(st) ? "none" : "unseen";
  $("map").append(el("div", { class: `tile ${kind}`, style: `grid-row:${r + 1};grid-column:${c + 1}`, title: `${st}: ${KINDS[kind]}` }, st));
}));
for (const [k, label] of Object.entries(KINDS)) $("map-legend").append(el("span", {}, el("b", { class: `tile ${k}` }), label));

drawTimeline();
drawTable();
select("tx");
showDiff(DATA.diffs[0]);
