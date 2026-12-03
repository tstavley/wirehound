/* NetProbe touch UI - plain JS, no build step. Screens are routed by location.hash. */
"use strict";

// ------------------------------------------------------------------ helpers
const $ = (sel, el = document) => el.querySelector(sel);
const view = $("#view");

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "html") el.innerHTML = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    method: opts.method || (opts.body ? "POST" : "GET"),
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

function toast(msg, ms = 3500) {
  const t = $("#toast");
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), ms);
}

let pollTimer = null;
function stopPolling() { clearTimeout(pollTimer); pollTimer = null; }

/** Poll a job until it finishes. onUpdate(job) is called every tick. */
function watchJob(id, onUpdate) {
  stopPolling();
  const tick = async () => {
    try {
      const job = await api(`/api/jobs/${id}`);
      onUpdate(job);
      // null once the job is over: the screen saver treats a set pollTimer as "a test is running"
      pollTimer = job.status === "running" ? setTimeout(tick, 400) : null;
    } catch (e) { pollTimer = null; toast(e.message); }
  };
  tick();
}

const fmtTime = (t) => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
const dot = (st) => h("span", { class: `dot st-${st || "pending"}` });
const pill = (st) => h("span", { class: `overall st-${st}` }, st === "pass" ? "Pass" : st === "warn" ? "Warning" : st === "fail" ? "Fail" : st);

function header(title, back = "#/") {
  return h("div", { class: "head" },
    h("button", { class: "back", onclick: () => (location.hash = back) }, "‹"),
    h("h2", {}, title));
}

// ------------------------------------------------------------------ icons (inline SVG)
const ICONS = {
  autotest: '<path d="M4 6h10M4 12h7M4 18h10"/><path d="m14 12 3 3 5-6"/>',
  ping: '<circle cx="12" cy="12" r="2"/><path d="M16.2 7.8a6 6 0 0 1 0 8.4M7.8 16.2a6 6 0 0 1 0-8.4M19 5a10 10 0 0 1 0 14M5 19A10 10 0 0 1 5 5"/>',
  iperf: '<path d="M12 14l4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
  cable: '<path d="M7 4v5a5 5 0 0 0 10 0V4"/><path d="M5 4h4M15 4h4M12 14v6"/>',
  blink: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"/>',
  results: '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3 6h.01M3 12h.01M3 18h.01"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  power: '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
  discovery: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
  capture: '<path d="M4 7V5a1 1 0 0 1 1-1h2M17 4h2a1 1 0 0 1 1 1v2M20 17v2a1 1 0 0 1-1 1h-2M7 20H5a1 1 0 0 1-1-1v-2"/><path d="M8 12h8"/>',
  path: '<circle cx="6" cy="19" r="3"/><circle cx="18" cy="5" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/>',
};
const icon = (name, color) => h("div", { class: "ico", style: `background:${color}`, html: `<svg viewBox="0 0 24 24">${ICONS[name]}</svg>` });

// ------------------------------------------------------------------ on-screen keyboard
const kbd = {
  target: null,
  rows: ["1234567890", "qwertyuiop", "asdfghjkl-", "zxcvbnm._:"],
  build() {
    const k = $("#kbd");
    k.innerHTML = "";
    for (const r of this.rows) {
      k.append(h("div", { class: "kr" }, [...r].map((c) => h("button", { onpointerdown: (e) => { e.preventDefault(); this.type(c); } }, c))));
    }
    k.append(h("div", { class: "kr" },
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type("/"); } }, "/"),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type(","); } }, ","),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type("@"); } }, "@"),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type("."); } }, "."),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type(" "); } }, "space"),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.type("\n"); } }, "↵"),
      h("button", { class: "wide", onpointerdown: (e) => { e.preventDefault(); this.back(); } }, "⌫"),
      h("button", { class: "wide done", onpointerdown: (e) => { e.preventDefault(); this.hide(); } }, "Done")));
  },
  attach(input) {
    input.setAttribute("inputmode", "none");  // no system keyboard
    input.addEventListener("focus", () => this.show(input));
    return input;
  },
  show(input) {
    if (this.target) this.target.classList.remove("focus");
    this.target = input;
    input.classList.add("focus");
    $("#kbd").hidden = false;
    view.classList.add("with-kbd");
    setTimeout(() => input.scrollIntoView({ block: "center" }), 50);
  },
  hide() {
    if (this.target) { this.target.classList.remove("focus"); this.target.blur(); }
    this.target = null;
    $("#kbd").hidden = true;
    view.classList.remove("with-kbd");
  },
  type(c) {
    const t = this.target;
    if (!t || (c === "\n" && t.tagName !== "TEXTAREA")) return;
    t.value += c;
    t.dispatchEvent(new Event("input"));
  },
  back() {
    const t = this.target;
    if (!t) return;
    t.value = t.value.slice(0, -1);
    t.dispatchEvent(new Event("input"));
  },
};
function textInput(attrs) {
  const el = h(attrs.multiline ? "textarea" : "input", { class: "in", ...attrs, multiline: null, value: null });
  if (attrs.value != null) el.value = attrs.value;  // works for <textarea> too
  return kbd.attach(el);
}

// ------------------------------------------------------------------ top bar
let lastStatus = null;
async function refreshStatus() {
  try {
    const s = await api("/api/status");
    lastStatus = s;
    const lb = $("#linkbadge"), ib = $("#ipbadge");
    if (!s.link.present) { lb.textContent = `${s.interface}: missing`; lb.className = "badge bad"; }
    else if (!s.link.link) { lb.textContent = "No link"; lb.className = "badge bad"; }
    else {
      const sp = s.link.speed >= 1000 ? `${s.link.speed / 1000} G` : `${s.link.speed || "?"} M`;
      lb.textContent = `▲ ${sp}${s.link.duplex === "half" ? " HD" : ""}`;
      lb.className = "badge ok";
    }
    ib.textContent = (s.ip && s.ip.ipv4) || "";
    $("#mockbadge").hidden = !s.mock;
    showBattery(s.battery);
    showThermal(s.thermal);
    showUpdates(s.updates);
  } catch {
    $("#linkbadge").textContent = "offline";
    $("#linkbadge").className = "badge bad";
  }
}
/** Battery badge in the top bar, plus a full-width alert when it's about to shut down. */
function showBattery(b) {
  const badge = $("#battbadge"), alert = $("#battalert");
  if (!b || !b.present) { badge.hidden = true; alert.hidden = true; return; }
  const pct = Math.round(b.percent);
  badge.hidden = false;
  badge.textContent = `${b.charging ? "⚡" : "🔋"} ${pct}%`;
  badge.className = "badge " + ({ low: "warn", critical: "bad", shutdown: "bad" }[b.level] || (b.charging ? "ok" : ""));
  badge.title = `${b.voltage} V${b.charging ? ", charger connected" : ", on battery"}`;
  if (b.level === "critical" || b.level === "shutdown") {
    alert.hidden = false;
    alert.textContent = b.shutdown_in != null
      ? `${b.reason}. Shutting down in ${b.shutdown_in} s. Plug in the charger to cancel.`
      : `${b.reason || "Battery nearly empty"}. Plug in the charger.`;
  } else alert.hidden = true;
}
/** "↻ reboot" badge when automatic OS updates are waiting for a restart to finish. */
function showUpdates(u) {
  let badge = $("#updbadge");
  if (!badge) {
    badge = h("span", { id: "updbadge", class: "badge warn", hidden: true, title: "Updates installed - restart to finish",
      onclick: () => (location.hash = "#/power") }, "↻ reboot");
    $("#topbar").append(badge);
  }
  badge.hidden = !(u && u.reboot_required);
}
/** CPU temperature badge (only when warm or hot) and an amber banner when the Pi is slowing down. */
function showThermal(t) {
  const badge = $("#tempbadge"), alert = $("#heatalert");
  if (!t || !t.present || t.level === "ok") { badge.hidden = true; alert.hidden = true; return; }
  badge.hidden = false;
  badge.textContent = `🌡 ${Math.round(t.cpu_c)}°C`;
  badge.className = "badge " + (t.level === "hot" ? "bad" : "warn");
  badge.title = t.text;
  alert.hidden = t.level !== "hot";
  alert.textContent = t.text;
}

setInterval(refreshStatus, 2000);
setInterval(() => ($("#clock").textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })), 1000);

// ------------------------------------------------------------------ screens
const TILES = [
  ["autotest", "AutoTest", "#16a34a", "#/autotest"],
  ["ping", "Ping / TCP", "#0d9488", "#/ping"],
  ["iperf", "iPerf", "#dc2626", "#/iperf"],
  ["cable", "Cable Test", "#65a30d", "#/cable"],
  ["blink", "Blink Port", "#ca8a04", "#/blink"],
  ["results", "Results", "#2563eb", "#/results"],
  ["discovery", "Ping Sweep", "#7c3aed", "#/sweep"],
  ["path", "Path", "#7c3aed", null],
  ["capture", "Capture", "#65a30d", null],
  ["settings", "Settings", "#475569", "#/settings"],
  ["power", "Power", "#475569", "#/power"],
];

function Home() {
  return [
    h("div", { class: "home-title" },
      h("div", { class: "brand" }, h("img", { src: "/static/wirehound_icon.svg", alt: "" }), h("h1", {}, "WireHound")),
      h("span", {},lastStatus ? `${lastStatus.hostname} · v${lastStatus.version}` : "")),
    h("div", { class: "grid" }, TILES.map(([ic, label, color, href]) =>
      h("div", { class: `tile${href ? "" : " disabled"}`, onclick: () => href && (location.hash = href) },
        icon(ic, color), h("div", {}, label), href ? null : h("small", {}, "coming soon")))),
  ];
}

// ---------- AutoTest
function renderAutotest(job, host) {
  host.innerHTML = "";
  const s = (job && job.summary) || {};
  const running = job && job.status === "running";
  const hero = h("div", { class: "card hero" },
    h("div", { class: "row", style: "justify-content:space-between" },
      h("span", { class: "k" }, "Switch port"),
      job && !running && s.overall ? pill(s.overall) : running ? h("span", { class: "k" }, "running…") : null),
    h("div", { class: "big" }, s.port || (running ? "…" : "—")),
    h("div", { class: "sub" }, [s.switch, s.switch_ip].filter(Boolean).join(" · ") || (job ? "No LLDP/CDP yet" : "Plug in the cable and tap Run")),
    h("div", { class: "kv" },
      h("div", {}, h("b", {}, s.vlan ? `${s.vlan}${s.vlan_name ? " " + s.vlan_name : ""}${s.voice_vlan ? " · voice " + s.voice_vlan : ""}` : "—"),
        h("span", {}, s.voice_vlan ? "VLAN · voice VLAN" : "VLAN")),
      h("div", {}, h("b", {}, s.poe || "—"), h("span", {}, "PoE (advertised)")),
      h("div", {}, h("b", {}, s.link || "—"), h("span", {}, "Link")),
      h("div", {}, h("b", {}, s.ip || "—"), h("span", {}, "IP address"))));
  host.append(hero);
  if (job && job.error) host.append(h("div", { class: "card", style: "border-color:var(--fail)" }, job.error));
  if (job) host.append(stepList(job.steps));
  if (job && job.started) host.append(h("div", { class: "note" }, `Started ${fmtTime(job.started)}`));
}

function stepList(steps) {
  return h("ul", { class: "steps" }, steps.map((st) => {
    const rows = Object.entries(st.details || {}).filter(([, v]) => v !== null && typeof v !== "object");
    const li = h("li", { class: "step" },
      h("div", { class: "top" }, dot(st.status), h("span", { class: "t" }, st.title), h("span", { class: "s" }, st.summary || "")),
      rows.length ? h("table", { hidden: true }, rows.map(([k, v]) => h("tr", {}, h("td", {}, k), h("td", {}, String(v))))) : null);
    li.addEventListener("click", () => { li.classList.toggle("open"); const t = $("table", li); if (t) t.hidden = !t.hidden; });
    return li;
  }));
}

function AutoTest() {
  const out = h("div");
  const btn = h("button", { class: "btn" }, "Run AutoTest");
  let jobId = null;
  btn.onclick = async () => {
    if (jobId && btn.classList.contains("stop")) { api(`/api/jobs/${jobId}/cancel`, { method: "POST" }); return; }
    try {
      jobId = (await api("/api/autotest", { method: "POST" })).job_id;
      watchJob(jobId, (job) => {
        renderAutotest(job, out);
        const run = job.status === "running";
        btn.textContent = run ? "Stop" : "Run again";
        btn.classList.toggle("stop", run);
      });
    } catch (e) { toast(e.message); }
  };
  // show the most recent result until a new run starts
  renderAutotest(null, out);
  api("/api/results?limit=10").then((list) => {
    const last = list.find((r) => r.kind === "autotest");
    if (last && !jobId) api(`/api/results/${last.file}`).then((j) => !jobId && renderAutotest(j, out));
  }).catch(() => {});
  return [header("AutoTest"), btn, h("div", { style: "height:10px" }), out];
}

// ---------- Ping / TCP
function Ping() {
  const st = { mode: "icmp", count: 10 };
  const host = textInput({ placeholder: "host or IP", value: (lastStatus && lastStatus.ip && lastStatus.ip.gateway) || "8.8.8.8" });
  const port = textInput({ placeholder: "port", value: "443" });
  const portRow = h("div", { hidden: true }, h("label", { class: "f" }, "TCP port"), port);
  const stats = h("div", { class: "stats" });
  const log = h("div", { class: "log" });
  const btn = h("button", { class: "btn" }, "Start");
  let jobId = null;

  const seg = (opts, key, onchange) => {
    const el = h("div", { class: "seg" });
    const draw = () => { el.innerHTML = ""; opts.forEach(([v, l]) => el.append(h("button", { class: st[key] === v ? "on" : "", onclick: () => { st[key] = v; draw(); onchange && onchange(); } }, l))); };
    draw();
    return el;
  };
  const presets = h("div", { class: "chips" });
  const addChip = (label, val) => presets.append(h("span", { class: "chip", onclick: () => (host.value = val) }, label));
  if (lastStatus && lastStatus.ip && lastStatus.ip.gateway) addChip("Gateway", lastStatus.ip.gateway);
  addChip("8.8.8.8", "8.8.8.8");
  addChip("1.1.1.1", "1.1.1.1");
  api("/api/settings").then((cfg) => cfg.targets.forEach((t) => addChip(t.name, t.host))).catch(() => {});

  const drawStats = (s = {}) => {
    stats.innerHTML = "";
    [["Sent", s.sent], ["Received", s.received], ["Loss", s.loss_pct != null ? s.loss_pct + "%" : null],
     ["Min", s.min], ["Avg", s.avg], ["Max", s.max]].forEach(([k, v]) =>
      stats.append(h("div", {}, h("b", {}, v ?? "—"), h("span", {}, k + (["Min", "Avg", "Max"].includes(k) ? " ms" : "")))));
  };
  drawStats();

  btn.onclick = async () => {
    kbd.hide();
    if (btn.classList.contains("stop")) { api(`/api/jobs/${jobId}/cancel`, { method: "POST" }); return; }
    try {
      jobId = (await api("/api/ping", { body: { host: host.value.trim(), mode: st.mode, port: port.value, count: st.count } })).job_id;
      watchJob(jobId, (job) => {
        drawStats(job.summary.stats);
        log.innerHTML = "";
        job.lines.slice(-200).forEach((l) => log.append(h("div", {}, l)));
        log.scrollTop = log.scrollHeight;
        const run = job.status === "running";
        btn.textContent = run ? "Stop" : "Start";
        btn.classList.toggle("stop", run);
      });
    } catch (e) { toast(e.message); }
  };

  return [header("Ping / TCP"),
    seg([["icmp", "Ping (ICMP)"], ["tcp", "TCP connect"]], "mode", () => (portRow.hidden = st.mode !== "tcp")),
    h("label", { class: "f" }, "Target"), host, presets, portRow,
    h("label", { class: "f" }, "Count"), seg([[10, "10"], [50, "50"], [100, "100"], [1000, "1000"]], "count"),
    h("div", { style: "height:10px" }), btn, stats, log];
}

// ---------- iPerf
function IPerf() {
  const st = { duration: 5 };
  const server = textInput({ placeholder: "iperf3 server IP" });
  api("/api/settings").then((c) => { server.value = c.iperf_server || ""; st.duration = c.iperf_duration_s; }).catch(() => {});
  const speed = h("div", { class: "speed" });
  const log = h("div", { class: "log", style: "height:150px" });
  const btn = h("button", { class: "btn" }, "Run iPerf");
  const draw = (res = {}) => {
    speed.innerHTML = "";
    ["Upload", "Download"].forEach((k) => speed.append(h("div", {},
      h("b", {}, res[k] && res[k].mbps != null ? Math.round(res[k].mbps) : "—"), h("span", {}, `${k} Mb/s`))));
  };
  draw();
  btn.onclick = async () => {
    kbd.hide();
    try {
      const id = (await api("/api/iperf", { body: { server: server.value.trim(), duration: st.duration } })).job_id;
      btn.disabled = true;
      watchJob(id, (job) => {
        const step = job.steps[0] || {};
        draw((step.details || {}).results || {});
        log.innerHTML = "";
        job.lines.forEach((l) => log.append(h("div", {}, l)));
        if (job.status !== "running") { btn.disabled = false; if (step.status === "fail") toast(step.summary); }
      });
    } catch (e) { toast(e.message); }
  };
  return [header("iPerf3"), h("label", { class: "f" }, "Server (running iperf3 -s)"), server,
    h("div", { class: "note" }, "Runs upload, then download (-R). Saved to Results."),
    btn, speed, log];
}

// ---------- Cable test
// T568B wire colours for pins 1-8: [main colour, stripe colour or null]
const WIRE = [["#fb923c", "#fff"], ["#f97316", null], ["#4ade80", "#fff"], ["#3b82f6", null],
  ["#60a5fa", "#fff"], ["#16a34a", null], ["#c08457", "#fff"], ["#8b5a2b", null]];

function wiremapSvg(rows) {
  const W = 440, top = 26, gap = 34, L = 70, R = 370, H = top + gap * 8;
  const y = (pin) => top + (pin - 1) * gap;
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block;margin:8px 0">`;
  s += `<text x="${L}" y="14" fill="#8b97a6" font-size="12" text-anchor="middle">Pi end</text>`;
  s += `<text x="${R}" y="14" fill="#8b97a6" font-size="12" text-anchor="middle">Remote end</text>`;
  const pinDot = (x, pin) => `<circle cx="${x}" cy="${y(pin)}" r="11" fill="#222932" stroke="#2e3742"/>` +
    `<text x="${x}" y="${y(pin) + 4}" fill="#e9eef4" font-size="12" font-weight="700" text-anchor="middle">${pin}</text>`;
  const wire = (x1, y1, x2, y2, pin, extra = "") => {
    const [c, stripe] = WIRE[pin - 1];
    let w = `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="6" stroke-linecap="round" ${extra}/>`;
    if (stripe) w += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stripe}" stroke-width="2" stroke-dasharray="6 6" ${extra}/>`;
    return w;
  };
  const shortBars = new Set();
  for (const r of rows) {
    const pin = r.pin;
    if (r.state === "ok" || r.state === "crossed") {
      s += wire(L + 12, y(pin), R - 12, y(r.far), pin);
      if (r.state === "crossed") s += `<text x="${L - 28}" y="${y(pin) + 5}" fill="#ef4444" font-size="16" font-weight="800">✗</text>`;
    } else if (r.state === "open") {
      s += wire(L + 12, y(pin), 190, y(pin), pin, 'opacity="0.8"');
      s += `<text x="200" y="${y(pin) + 5}" fill="#ef4444" font-size="13" font-weight="700">open</text>`;
    } else if (r.state === "short") {
      s += wire(L + 12, y(pin), 160, y(pin), pin);
      const key = [pin, ...r.partners].sort().join("-");
      if (!shortBars.has(key)) {
        shortBars.add(key);
        const ps = [pin, ...r.partners];
        s += `<line x1="160" y1="${y(Math.min(...ps))}" x2="160" y2="${y(Math.max(...ps))}" stroke="#ef4444" stroke-width="5"/>`;
        s += `<text x="172" y="${(y(Math.min(...ps)) + y(Math.max(...ps))) / 2 + 5}" fill="#ef4444" font-size="13" font-weight="700">short</text>`;
      }
    } else {
      s += `<line x1="${L + 12}" y1="${y(pin)}" x2="190" y2="${y(pin)}" stroke="#5b6573" stroke-width="4" stroke-dasharray="4 5"/>`;
      s += `<text x="200" y="${y(pin) + 5}" fill="#f59e0b" font-size="13">? ${r.ohms ?? ""} Ω</text>`;
    }
  }
  for (let p = 1; p <= 8; p++) s += pinDot(L, p) + pinDot(R, p);
  return s + "</svg>";
}

function Cable() {
  const st = { mode: "wiremap" };
  const out = h("div");
  const note = h("div", { class: "note" });
  const btn = h("button", { class: "btn" });
  const NOTES = {
    wiremap: "Plug the cable into the wiremap port and the remote into the far end. Shows opens, shorts, " +
      "crossed and reversed wires. Only for unpowered cables - never a live or PoE switch port.",
    chip: "Uses the network chip's built-in diagnostics (ethtool --cable-test) on the test port. The link drops for a few seconds. " +
      "Shows distance to opens and shorts, but only if the chip supports it (the Pi 4's doesn't).",
  };
  const seg = h("div", { class: "seg" });
  const drawSeg = () => {
    seg.innerHTML = "";
    [["wiremap", "Wiremap (remote)"], ["chip", "Chip diagnostics"]].forEach(([v, l]) =>
      seg.append(h("button", { class: st.mode === v ? "on" : "", onclick: () => { st.mode = v; drawSeg(); reset(); } }, l)));
  };
  const reset = () => {
    note.textContent = NOTES[st.mode];
    btn.textContent = st.mode === "wiremap" ? "Run wiremap" : "Run chip cable test";
    st.mode === "wiremap" ? drawMap(null) : draw(null);
  };
  const summaryCard = (step) => step && step.summary
    ? h("div", { class: "card" }, h("div", { class: "row" }, dot(step.status), h("span", {}, step.summary))) : null;
  const drawMap = (step) => {
    out.innerHTML = "";
    const rows = step && step.details && step.details.map;
    out.append(h("div", { html: wiremapSvg(rows || [1, 2, 3, 4, 5, 6, 7, 8].map((p) => ({ pin: p, state: "none" }))) }));
    const c = summaryCard(step);
    if (c) out.append(c);
  };
  const draw = (step) => {
    out.innerHTML = "";
    const pairs = (step && step.details && step.details.pairs) || {};
    out.append(h("div", { class: "pairs" }, ["A", "B", "C", "D"].map((p) => {
      const v = pairs[p];
      const ok = v && v.code.toUpperCase() === "OK";
      return h("div", { class: `pair ${v ? (ok ? "ok" : "bad") : ""}` }, h("b", {}, p),
        h("span", {}, v ? v.code + (v.fault_m != null ? ` @ ${v.fault_m} m` : "") : "—"));
    })));
    const c = summaryCard(step);
    if (c) out.append(c);
  };
  btn.onclick = async () => {
    const wm = st.mode === "wiremap";
    try {
      const id = (await api(wm ? "/api/wiremap" : "/api/cable", { method: "POST" })).job_id;
      btn.disabled = true;
      watchJob(id, (job) => { (wm ? drawMap : draw)(job.steps[0]); if (job.status !== "running") btn.disabled = false; });
    } catch (e) { toast(e.message); }
  };
  drawSeg();
  reset();
  return [header("Cable Test"), seg, note, btn, out];
}

// ---------- Blink port
function Blink() {
  const st = { seconds: 20, mode: "speed" };
  const HELP = {
    speed: "Switches the link between 10 Mb/s and 1 Gb/s. The switch port LED goes off and usually changes colour.",
    flap: "Turns the link off and on. Doesn't work on every network chip - the log shows whether the link really dropped.",
    traffic: "Sends bursts of pings to the gateway. Look for the port whose activity LED flickers on and off.",
  };
  const help = h("div", { class: "note" });
  const msg = h("div", { class: "card" }, "Pick a method, then watch the switch.");
  const log = h("div", { class: "log", style: "height:160px" });
  const btn = h("button", { class: "btn" }, "Start blinking");
  const seg = (opts, key) => {
    const el = h("div", { class: "seg" });
    const draw = () => {
      el.innerHTML = "";
      opts.forEach(([v, l]) => el.append(h("button", { class: st[key] === v ? "on" : "", onclick: () => { st[key] = v; draw(); help.textContent = HELP[st.mode]; } }, l)));
    };
    draw();
    return el;
  };
  help.textContent = HELP[st.mode];
  let jobId = null;
  btn.onclick = async () => {
    if (btn.classList.contains("stop")) { api(`/api/jobs/${jobId}/cancel`, { method: "POST" }); return; }
    try {
      jobId = (await api("/api/blink", { body: { seconds: st.seconds, mode: st.mode } })).job_id;
      watchJob(jobId, (job) => {
        const run = job.status === "running";
        btn.textContent = run ? "Stop" : "Start blinking";
        btn.classList.toggle("stop", run);
        const step = job.steps[0] || {};
        msg.textContent = run ? `Blinking… ${job.summary.remaining ?? ""} s left` : step.summary || "Done";
        msg.style.borderColor = !run && step.status === "warn" ? "var(--warn)" : "";
        log.innerHTML = "";
        job.lines.forEach((l) => log.append(h("div", {}, l)));
        log.scrollTop = log.scrollHeight;
      });
    } catch (e) { toast(e.message); }
  };
  return [header("Blink Port"),
    seg([["speed", "Speed change"], ["flap", "Link flap"], ["traffic", "Traffic"]], "mode"), help,
    seg([[20, "20 s"], [60, "1 min"], [120, "2 min"]], "seconds"),
    h("div", { style: "height:10px" }), btn, h("div", { style: "height:10px" }), msg, log];
}

// ---------- Ping sweep + MAC collector
/** Draw a sweep job (live or saved) into stats / progress / device list elements. */
function renderSweep(job, statsEl, barEl, listEl) {
  const s = (job && job.summary) || {};
  const hosts = s.hosts || [];
  const running = job && job.status === "running";
  const dups = s.duplicates || hosts.filter((r) => (r.tags || []).includes("duplicate IP")).map((r) => r.ip);
  statsEl.innerHTML = "";
  [[hosts.length || (job ? 0 : "—"), "Devices"],
   [job ? hosts.filter((r) => r.mac).length : "—", "With MAC"],
   [job ? dups.length : "—", "Duplicate IPs"]].forEach(([v, k], i) =>
    statsEl.append(h("div", { class: i === 2 && dups.length ? "bad" : "" }, h("b", {}, v), h("span", {}, k))));
  barEl.hidden = !running;
  if (running) {
    const pct = s.total ? Math.round(100 * (s.done || 0) / s.total) : 0;
    barEl.innerHTML = "";
    barEl.append(h("div", { class: "pbar" }, h("i", { style: `width:${pct}%` })),
      h("div", { class: "note" }, `Sweeping ${s.network || ""}: ${s.done || 0} of ${s.total || "?"} addresses`));
  }
  listEl.innerHTML = "";
  if (job && !running && !hosts.length) listEl.append(h("div", { class: "empty" }, "Nobody answered."));
  hosts.forEach((r) => {
    const tags = (r.tags || []).map((t) => h("span", {
      class: "tag" + (t === "duplicate IP" ? " bad" : t === "gateway" ? " gw" : t === "this WireHound" ? " me" : "") }, t));
    const macs = (r.macs && r.macs.length ? r.macs : [null]).map((m, i) =>
      h("div", { class: "mac" + (r.macs && r.macs.length > 1 ? " bad" : "") },
        h("span", { class: "mono" }, m || "no MAC (other subnet)"),
        m ? h("span", {}, (r.vendors && r.vendors[i]) || r.vendor || "unknown maker") : null));
    listEl.append(h("div", { class: "host" },
      h("div", { class: "top" }, h("b", { class: "mono" }, r.ip), ...tags,
        h("span", { class: "rtt" }, r.rtt != null ? `${r.rtt} ms` : "no ping")),
      ...macs,
      r.name ? h("div", { class: "hname" }, r.name) : null));
  });
}

/** Email / USB / download buttons for a finished sweep (saved as sweep-<id>.json). */
function sweepExport(job) {
  const file = `sweep-${job.id}.json`;
  const row = h("div", { class: "export" });
  const email = h("button", { class: "btn ghost" }, "Email CSV");
  email.onclick = async () => {
    email.disabled = true; email.textContent = "Sending…";
    try { const r = await api(`/api/results/${file}/email`, { method: "POST" }); toast(`Sent to ${r.to}`); }
    catch (e) { toast(e.message); }
    email.disabled = false; email.textContent = "Email CSV";
  };
  const usb = h("button", { class: "btn ghost" }, "Save to USB");
  usb.onclick = async () => {
    usb.disabled = true;
    try { const r = await api(`/api/results/${file}/usb`, { method: "POST" }); toast(`Saved ${r.file} to ${r.label}`); }
    catch (e) { toast(e.message); }
    usb.disabled = false;
  };
  api("/api/usb").then((d) => { if (d.length) usb.textContent = `Save to USB (${d[0].label})`; }).catch(() => {});
  row.append(email, usb);
  // a browser download only makes sense on a laptop, not on the Pi's own screen
  if (!["127.0.0.1", "localhost"].includes(location.hostname))
    row.append(h("a", { class: "btn ghost", href: `/api/results/${file}/csv`, download: "" }, "Download CSV"));
  return row;
}

function Sweep() {
  const subnet = textInput({ placeholder: "this port's subnet" });
  const hint = h("div", { class: "note" }, "Leave empty to sweep the subnet the test port is on. Up to a /22 (1024 addresses).");
  api("/api/sweep/default").then((d) => {
    if (d.subnet) subnet.placeholder = `${d.subnet} (this port)`;
    else hint.textContent = d.error || hint.textContent;
  }).catch(() => {});
  const st = { names: true };
  const namesSeg = h("div", { class: "seg" });
  const drawSeg = () => {
    namesSeg.innerHTML = "";
    [[true, "Look up names"], [false, "IP + MAC only (faster)"]].forEach(([v, l]) =>
      namesSeg.append(h("button", { class: st.names === v ? "on" : "", onclick: () => { st.names = v; drawSeg(); } }, l)));
  };
  drawSeg();
  const btn = h("button", { class: "btn" }, "Start sweep");
  const stats = h("div", { class: "stats" });
  const bar = h("div", { hidden: true });
  const list = h("div", { class: "hosts" });
  const when = h("div", { class: "note" });
  let jobId = null;
  const expBox = h("div");
  const draw = (job) => {
    renderSweep(job, stats, bar, list);
    expBox.innerHTML = "";
    if (job && job.status !== "running" && (job.summary.hosts || []).length) expBox.append(sweepExport(job));
    when.textContent = job && job.started ? `${job.summary.network || ""} · ${fmtTime(job.started)}` : "";
  };
  btn.onclick = async () => {
    kbd.hide();
    if (btn.classList.contains("stop")) { api(`/api/jobs/${jobId}/cancel`, { method: "POST" }); return; }
    try {
      jobId = (await api("/api/sweep", { body: { subnet: subnet.value.trim(), names: st.names } })).job_id;
      watchJob(jobId, (job) => {
        draw(job);
        const run = job.status === "running";
        btn.textContent = run ? "Stop" : "Sweep again";
        btn.classList.toggle("stop", run);
        if (job.status === "error") toast(job.error);
      });
    } catch (e) { toast(e.message); }
  };
  draw(null);
  // show the last sweep until a new one starts
  api("/api/results?limit=30").then((rows) => {
    const last = rows.find((r) => r.kind === "sweep");
    if (last && !jobId) api(`/api/results/${last.file}`).then((j) => !jobId && draw(j));
  }).catch(() => {});
  // which MAC maker list is in use, and a button to download the current one
  const ouiText = h("span", {}, "Maker list: …");
  const ouiBtn = h("button", { class: "linkbtn" }, "Update maker list");
  const showOui = (d) => (ouiText.textContent = `Maker list: ${d.source}${d.makers ? ` · ${d.makers.toLocaleString()} makers` : ""}. `);
  api("/api/sweep/oui").then(showOui).catch(() => {});
  ouiBtn.onclick = async () => {
    ouiBtn.disabled = true; ouiBtn.textContent = "Downloading…";
    try { showOui(await api("/api/sweep/oui", { method: "POST" })); toast("Maker list updated. Sweep again to use it."); }
    catch (e) { toast(e.message); }
    ouiBtn.disabled = false; ouiBtn.textContent = "Update maker list";
  };
  return [header("Ping Sweep"), h("label", { class: "f" }, "Subnet"), subnet, hint, namesSeg,
    h("div", { style: "height:10px" }), btn, stats, bar, expBox, when, list,
    h("div", { class: "note" }, ouiText, ouiBtn)];
}

// ---------- Results
function Results() {
  const list = h("div", {}, h("div", { class: "empty" }, "Loading…"));
  api("/api/results?limit=100").then((rows) => {
    list.innerHTML = "";
    if (!rows.length) { list.append(h("div", { class: "empty" }, "No saved results yet. Run AutoTest, iPerf or Cable Test.")); return; }
    rows.forEach((r) => {
      const s = r.summary || {};
      const line = r.kind === "autotest" ? [s.switch, s.port, s.vlan && `VLAN ${s.vlan}`, s.ip].filter(Boolean).join(" · ") : (s.text || s.overall || r.status);
      list.append(h("div", { class: "card list-item", onclick: () => (location.hash = `#/result/${r.file}`) },
        dot(s.overall || (r.status === "done" ? "pass" : "fail")),
        h("div", { class: "grow" }, h("div", {}, h("b", {}, r.kind), "  ", fmtTime(r.started)), h("div", {}, line || "—"))));
    });
  }).catch((e) => toast(e.message));
  return [header("Results"), list];
}

function Result(file) {
  const out = h("div");
  api(`/api/results/${file}`).then((job) => {
    if (job.kind === "autotest") renderAutotest(job, out);
    else if (job.kind === "sweep") {
      const st = h("div", { class: "stats" }), bar = h("div", { hidden: true }), list = h("div", { class: "hosts" });
      out.append(h("div", { class: "note" }, `${job.summary.network || ""} · ${fmtTime(job.started)}`), st, sweepExport(job), bar, list);
      renderSweep(job, st, bar, list);
    }
    else { out.append(h("div", { class: "note" }, fmtTime(job.started)), stepList(job.steps)); }
  }).catch((e) => toast(e.message));
  return [header("Result", "#/results"), out];
}

// ---------- Settings
function Settings() {
  const form = h("div", {}, h("div", { class: "empty" }, "Loading…"));
  api("/api/settings").then((c) => {
    const f = {
      interface: textInput({ value: c.interface }),
      speed: h("select", { class: "in" }, [10, 100, 1000, 2500].map((v) => h("option", { value: v, selected: c.expect_speed_mbps === v }, `${v} Mb/s`))),
      vlan: textInput({ value: c.expect_vlan ?? "", placeholder: "any" }),
      lldp: textInput({ value: c.lldp_wait_s }),
      dns: textInput({ value: c.dns_names.join(", ") }),
      targets: textInput({ multiline: true, value: c.targets.map((t) => `${t.name},${t.host},${t.port}`).join("\n") }),
      iperf: textInput({ value: c.iperf_server, placeholder: "e.g. 10.0.0.5" }),
      iperfPort: textInput({ value: c.iperf_port }),
      iperfDur: textInput({ value: c.iperf_duration_s }),
      saver: h("select", { class: "in" }, [[0, "Off"], [1, "1 minute"], [3, "3 minutes"], [5, "5 minutes"], [10, "10 minutes"], [30, "30 minutes"]]
        .map(([v, l]) => h("option", { value: v, selected: (c.screensaver_min ?? 3) === v }, l))),
    };
    const preview = h("button", { class: "btn ghost", style: "margin-top:8px" }, "Preview screen saver");
    preview.onclick = () => typeof SS !== "undefined" && SS.start();
    const save = h("button", { class: "btn" }, "Save");
    save.onclick = async () => {
      kbd.hide();
      const targets = f.targets.value.split("\n").map((l) => l.split(",").map((x) => x.trim())).filter((p) => p[1])
        .map(([name, host, port]) => ({ name: name || host, host, port: parseInt(port) || 443 }));
      try {
        await api("/api/settings", { method: "PUT", body: {
          ...c, interface: f.interface.value.trim() || "eth0", expect_speed_mbps: parseInt(f.speed.value),
          expect_vlan: f.vlan.value.trim() ? parseInt(f.vlan.value) : null, lldp_wait_s: parseInt(f.lldp.value) || 35,
          dns_names: f.dns.value.split(",").map((x) => x.trim()).filter(Boolean), targets,
          iperf_server: f.iperf.value.trim(), iperf_port: parseInt(f.iperfPort.value) || 5201,
          iperf_duration_s: parseInt(f.iperfDur.value) || 5, screensaver_min: parseInt(f.saver.value) } });
        if (typeof SS !== "undefined") SS.setMinutes(parseInt(f.saver.value));
        save.textContent = "Saved ✓";
        setTimeout(() => (save.textContent = "Save"), 1500);
      } catch (e) { toast(e.message); }
    };
    form.innerHTML = "";
    const L = (t) => h("label", { class: "f" }, t);
    form.append(L("Test interface"), f.interface, L("Expected link speed"), f.speed,
      L("Expected VLAN (warn if different)"), f.vlan, L("Wait for LLDP/CDP (seconds)"), f.lldp,
      L("DNS test names (comma separated)"), f.dns, L("Targets: name,host,port (one per line)"), f.targets,
      L("iPerf server"), f.iperf, h("div", { class: "row" }, h("div", {}, L("iPerf port"), f.iperfPort), h("div", {}, L("Duration (s)"), f.iperfDur)),
      L("Screen saver after"), f.saver, preview,
      h("div", { style: "height:14px" }), save);
  }).catch((e) => toast(e.message));
  return [header("Settings"), form, emailSettings()];
}

/** Settings → Email: where sweep CSVs are sent from and to. The password is write-only. */
function emailSettings() {
  const box = h("div", { class: "card", style: "margin-top:18px" }, h("div", { class: "empty" }, "Loading…"));
  api("/api/email").then((c) => {
    const f = {
      to: textInput({ value: c.to_addr, placeholder: "where results go, e.g. you@example.com" }),
      user: textInput({ value: c.username, placeholder: "the account that sends, e.g. you@gmail.com" }),
      pass: textInput({ type: "password", placeholder: c.has_password ? "saved - leave empty to keep" : "App Password" }),
      server: textInput({ value: c.server }),
      port: textInput({ value: c.port }),
      sec: h("select", { class: "in" }, [["starttls", "STARTTLS (587)"], ["ssl", "SSL (465)"], ["none", "None"]]
        .map(([v, l]) => h("option", { value: v, selected: c.security === v }, l))),
    };
    const status = h("div", { class: "note" }, c.configured ? "Email is set up." : "Not set up yet.");
    const body = () => ({ to_addr: f.to.value.trim(), username: f.user.value.trim(), from_addr: f.user.value.trim(),
      password: f.pass.value, server: f.server.value.trim(), port: parseInt(f.port.value) || 587, security: f.sec.value });
    const save = h("button", { class: "btn" }, "Save email");
    save.onclick = async () => {
      kbd.hide();
      try {
        const r = await api("/api/email", { method: "PUT", body: body() });
        f.pass.value = ""; f.pass.placeholder = r.has_password ? "saved - leave empty to keep" : "App Password";
        status.textContent = r.configured ? "Saved. Email is set up." : "Saved, but something is still missing.";
      } catch (e) { toast(e.message); }
    };
    const test = h("button", { class: "btn ghost", style: "margin-top:8px" }, "Send test email");
    test.onclick = async () => {
      kbd.hide(); test.disabled = true; test.textContent = "Sending…";
      try {
        if (f.pass.value || !c.configured) await api("/api/email", { method: "PUT", body: body() });
        const r = await api("/api/email/test", { method: "POST" });
        toast(`Test email sent to ${r.to}`);
      } catch (e) { toast(e.message); }
      test.disabled = false; test.textContent = "Send test email";
    };
    const L = (t) => h("label", { class: "f" }, t);
    box.innerHTML = "";
    box.append(h("b", {}, "Email (for sending sweep results)"),
      h("div", { class: "note" }, "Gmail: turn on 2-Step Verification, then create an App Password at " +
        "myaccount.google.com/apppasswords and use it below (not your normal password)."),
      L("Send results to"), f.to, L("Your email account"), f.user, L("App Password"), f.pass,
      h("div", { class: "row" }, h("div", {}, L("Mail server"), f.server), h("div", {}, L("Port"), f.port)),
      L("Security"), f.sec, status, h("div", { style: "height:8px" }), save, test);
  }).catch((e) => { box.innerHTML = ""; box.append(h("div", { class: "note" }, e.message)); });
  return box;
}

// ---------- Power
function Power() {
  const mk = (label, action) => {
    const b = h("button", { class: "btn ghost", style: "margin-bottom:10px" }, label);
    b.onclick = async () => {
      if (!b.dataset.armed) { b.dataset.armed = "1"; b.textContent = `Tap again to ${action}`; b.classList.add("stop"); return; }
      try { await api("/api/power", { body: { action } }); b.textContent = `${label}…`; } catch (e) { toast(e.message); }
    };
    return b;
  };
  const b = lastStatus && lastStatus.battery;
  const batt = b && b.present
    ? h("div", { class: "card", style: "margin-bottom:12px" },
        h("div", { class: "row" }, h("b", {}, `Battery ${Math.round(b.percent)}%`), h("span", {}, `${b.voltage} V`)),
        h("div", { class: "note" }, b.charging ? "Charger connected." :
          `On battery. Shuts down by itself at ${b.shutdown_pct}% (change it in /etc/netprobe/settings.json).`))
    : h("div", { class: "note", style: "margin-bottom:12px" }, "No X728 battery board found.");
  const t = lastStatus && lastStatus.thermal;
  const heat = t && t.present
    ? h("div", { class: "card", style: "margin-bottom:12px" },
        h("div", { class: "row" }, h("b", {}, `Processor ${Math.round(t.cpu_c)}°C`),
          h("span", {}, t.fan_controlled ? `Fan ${t.fan_on ? "on" : t.fan_on === false ? "off" : "?"}` : "")),
        h("div", { class: "note" }, t.text || (t.flags && t.flags.throttled_since_boot
          ? "OK now, but it has slowed down from heat since it started." : "Temperature OK.")))
    : "";
  const u = lastStatus && lastStatus.updates;
  const upd = u && u.enabled
    ? h("div", { class: "card", style: "margin-bottom:12px" + (u.reboot_required ? ";border-color:var(--warn)" : "") },
        h("div", { class: "row" }, h("b", {}, "System updates"), h("span", {}, "automatic")),
        h("div", { class: "note" }, u.reboot_required
          ? `Updates are installed and need a restart to finish${u.packages && u.packages.length ? ` (${u.packages.join(", ")})` : ""}. Tap Reboot below when you're not testing.`
          : `Installed by themselves when the Pi is online. Never restarts on its own.${u.last_run ? ` Last check ${fmtTime(u.last_run)}.` : ""}`))
    : "";
  const exit = h("button", { class: "btn", style: "margin-bottom:10px" }, "Exit to desktop");
  exit.onclick = async () => {
    try { await api("/api/power", { body: { action: "exit" } }); exit.textContent = "Closing…"; } catch (e) { toast(e.message); }
  };
  return [header("Power"), batt, heat, upd, exit,
    h("div", { class: "note", style: "margin:-4px 2px 14px" }, "WireHound keeps running. Open it again from the WireHound icon on the desktop or in the menu."),
    mk("Reboot", "reboot"), mk("Shut down", "shutdown"),
    h("div", { class: "note" }, "Or hold the power button for 3–7 s. Shut down before unplugging anything so the SD card isn't corrupted.")];
}

// ------------------------------------------------------------------ router
const ROUTES = { "": Home, autotest: AutoTest, ping: Ping, iperf: IPerf, cable: Cable, blink: Blink,
  results: Results, result: Result, settings: Settings, power: Power, sweep: Sweep };

function route() {
  stopPolling();
  kbd.hide();
  const [name, arg] = location.hash.replace(/^#\/?/, "").split("/");
  const screen = ROUTES[name] || Home;
  view.innerHTML = "";
  view.scrollTop = 0;
  view.append(...[].concat(screen(arg)));
}

window.addEventListener("hashchange", route);
kbd.build();
refreshStatus().then(route);
