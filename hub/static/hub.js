const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const SERVICES = {
  films: ["Films", "Jellyfin", 8443], lab: ["Hacking lab", "Juice Shop", 8444],
  monitor: ["Monitor", "Uptime Kuma", 8445], files: ["Files", "Syncthing", 8446],
};
function link(title, note, href) {
  const a = el("a", "card"); a.href = href; a.append(el("b", "", title), el("span", "dim", note)); return a;
}
async function loadApps() {
  const box = $("apps");
  const list = [link("Courtside", "F1, MotoGP, NBA", "/courtside")];
  try {
    const d = await (await fetch("/api/apps")).json();
    for (const s of d.sites) list.push(link(s.title, "Your app", `/apps/${encodeURIComponent(s.id)}/`));
    for (const p of d.profiles) if (SERVICES[p]) {
      const [t, n, port] = SERVICES[p]; list.push(link(t, n, `https://${location.hostname}:${port}/`));
    }
  } catch { list.push(el("p", "dim", "The app list did not load. Refresh the page.")); }
  box.replaceChildren(...list);
}
function gauge(name, value, note, warn) {
  const c = el("div", "card" + (warn ? " warn" : ""));
  c.append(el("span", "dim", name), el("div", "big", value), el("span", "dim", note)); return c;
}
async function loadHealth() {
  try {
    const s = await (await fetch("/api/status")).json();
    const d = Math.floor(s.uptime / 86400), h = Math.floor(s.uptime % 86400 / 3600);
    $("up").textContent = `Online for ${d ? d + " d " : ""}${h} h`;
    const disk = s.disk_used / s.disk_total, ram = s.ram_used / s.ram_total;
    $("health").replaceChildren(
      gauge("Memory", `${s.ram_used} GB`, `of ${s.ram_total} GB`, ram > .85),
      gauge("Storage", `${s.disk_used} GB`, `of ${s.disk_total} GB`, disk > .85),
      gauge("Temperature", s.temp === null ? "–" : `${s.temp} °C`, s.temp > 75 ? "Hot: check airflow" : "Chip", s.temp > 75),
      gauge("Load", s.load.toFixed(2), `${s.cores} cores`, s.load > s.cores));
  } catch { $("up").textContent = "The server is not answering."; }
}
loadApps(); loadHealth(); setInterval(() => document.hidden || loadHealth(), 15000);
