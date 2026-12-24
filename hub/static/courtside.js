const view = document.getElementById("view");
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const day = s => new Date(s).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
const when = s => s.length === 10 ? day(s) : `${day(s)}, ${new Date(s).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`;

function table(heads, rows) {
  const t = el("table"), hr = el("tr"), th = el("thead"), tb = el("tbody");
  heads.forEach(h => { const c = el("th", "", h); c.scope = "col"; hr.append(c); }); th.append(hr);
  rows.forEach(r => { const tr = el("tr"); r.forEach(c => { const td = el("td"); if (Array.isArray(c)) { td.append(el("div", "", c[0])); if (c[1]) td.append(el("div", "dim", c[1])); } else td.textContent = c; tr.append(td); }); tb.append(tr); });
  t.append(th, tb); return t;
}
const standings = last => d => d.length ? table(["#", "Name", last], d.map(r => [r.pos, [r.name, r.team], r.points])) : el("p", "dim", "No standings published yet.");
function calendar(d, exact) {
  const box = el("div", "stack"), left = d.filter(e => !e.done);
  if (!left.length) { box.append(el("p", "dim", "The season is over and the next calendar is not published yet.")); return box; }
  left.slice(0, 5).forEach((e, i) => {
    const c = el("div", "card" + (i ? "" : " next"));
    const time = exact ? when(e.start) : `${day(e.start)} to ${day(e.end)}`;
    c.append(el("span", "dim", (i ? "" : "Next: ") + time + (e.sprint ? " · Sprint weekend" : "")), el("b", "", e.name), el("span", "dim", e.place)); box.append(c);
  });
  return box;
}
function games(d) {
  if (!d.length) return el("p", "dim", "No games on the board today.");
  const box = el("div", "stack");
  d.forEach(g => {
    const c = el("div", "card game"), pre = g.state === "pre";
    const head = el("span", g.state === "in" ? "live" : "dim", pre ? when(g.start) : g.detail);
    c.append(head, el("span"));
    for (const s of ["away", "home"]) c.append(el("b", "", g[s].name), el("b", "", pre ? "" : g[s].score));
    box.append(c);
  });
  return box;
}
const conferences = d => { const box = el("div"); d.forEach(c => { box.append(el("h2", "", c.name), table(["#", "Team", "W", "L", "GB"], c.rows.map((r, i) => [i + 1, r.name, r.wins, r.losses, r.behind]))); }); return box; };
const TABS = {
  f1: [["Calendar", "f1-calendar", d => calendar(d, true)], ["Last race", "f1-last", d => d.rows.length ? (() => { const b = el("div"); b.append(el("p", "dim", d.race), table(["#", "Driver", "Time"], d.rows.map(r => [r.pos, [r.name, r.team], r.points]))); return b; })() : el("p", "dim", "No race yet this season.")], ["Drivers", "f1-drivers", standings("Points")], ["Teams", "f1-teams", standings("Points")]],
  motogp: [["Calendar", "motogp-calendar", d => calendar(d, false)], ["Riders", "motogp-riders", standings("Points")]],
  nba: [["Games", "nba-games", games], ["Standings", "nba-table", conferences]],
};
let tab, turn = 0;
async function show(name, quiet) {
  tab = name; const mine = ++turn;
  document.querySelectorAll("[data-tab]").forEach(b => b.setAttribute("aria-pressed", b.dataset.tab === name));
  if (!quiet) view.replaceChildren(el("p", "dim", "Loading…"));
  const parts = await Promise.all(TABS[name].map(async ([title, key, draw]) => {
    const s = el("section"); s.append(el("h2", "", title));
    try {
      const r = await (await fetch(`/api/sports/${key}`)).json();
      if (!r.ok) throw 0;
      if (r.stale) s.append(el("p", "dim", `Source not answering. Last update: ${when(r.updated)}.`));
      s.append(draw(r.data));
    } catch { s.append(el("p", "dim", "This source is not answering. It retries every minute.")); }
    return s;
  }));
  if (mine === turn) view.replaceChildren(...parts);
}
document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { location.hash = b.dataset.tab; });
const pick = () => show(TABS[location.hash.slice(1)] ? location.hash.slice(1) : "f1");
addEventListener("hashchange", pick); pick();
setInterval(() => document.hidden || show(tab, true), 60000);
