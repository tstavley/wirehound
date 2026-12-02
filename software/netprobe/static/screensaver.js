/* WireHound screen saver - neon "cybertech" HUD on a canvas.
   Starts after `screensaver_min` minutes without a touch (Settings). Tap anywhere to wake;
   that tap is swallowed so it can't press a button underneath. It stays live: link, IP and
   switch port come from the same /api/status the top bar uses, and a lost link turns it red. */
"use strict";

// the approved WireHound logo artwork (frameless copy of wirehound_logo.svg), drawn as-is
const MARK = new Image();
MARK.src = "/static/wirehound_mark.svg";

const SS = {
  idleMs: 3 * 60 * 1000,
  lastInput: Date.now(),
  on: false,
  raf: 0,
  lastFrame: 0,
  started: 0,
  sw: null,          // last AutoTest switch/port, fetched when the saver starts
  rain: [],
  W: 0, H: 0,

  init() {
    this.el = h("div", { id: "saver", hidden: true }, this.cv = h("canvas"));
    this.ctx = this.cv.getContext("2d");
    $("#device").append(this.el);
    const wake = (e) => {
      if (!this.on) { this.lastInput = Date.now(); return; }
      e.preventDefault(); e.stopPropagation();
      this.stop();
      // swallow the click that follows this touch, so it doesn't hit a tile underneath
      const eat = (ev) => { ev.preventDefault(); ev.stopPropagation(); };
      window.addEventListener("click", eat, { capture: true, once: true });
      setTimeout(() => window.removeEventListener("click", eat, { capture: true }), 600);
    };
    for (const ev of ["pointerdown", "touchstart", "keydown", "wheel"]) window.addEventListener(ev, wake, { capture: true, passive: false });
    window.addEventListener("resize", () => this.on && this.size());
    api("/api/settings").then((c) => this.setMinutes(c.screensaver_min)).catch(() => {});
    setInterval(() => this.tick(), 1000);
  },

  setMinutes(m) { this.idleMs = m == null ? 3 * 60000 : Number(m) * 60000; },

  tick() {
    if (this.on || !this.idleMs) return;
    if (pollTimer) { this.lastInput = Date.now(); return; }   // a test is running: stay on its screen
    if (Date.now() - this.lastInput >= this.idleMs) this.start();
  },

  start() {
    kbd.hide();
    this.on = true;
    this.el.hidden = false;
    this.started = performance.now();
    this.size();
    api("/api/results?limit=10").then((list) => {
      const a = list.find((r) => r.kind === "autotest");
      this.sw = a && a.summary && (a.summary.switch || a.summary.port) ? a.summary : null;
    }).catch(() => {});
    this.raf = requestAnimationFrame((t) => this.frame(t));
  },

  stop() {
    this.on = false;
    this.el.hidden = true;
    cancelAnimationFrame(this.raf);
    this.lastInput = Date.now();
  },

  size() {
    const r = $("#device").getBoundingClientRect();
    this.W = this.cv.width = Math.round(r.width);
    this.H = this.cv.height = Math.round(r.height);
    const cols = Math.ceil(this.W / 16);
    this.rain = Array.from({ length: cols }, () => ({ y: Math.random() * this.H, v: 40 + Math.random() * 90, n: 4 + Math.floor(Math.random() * 14) }));
  },

  frame(t) {
    if (!this.on) return;
    this.raf = requestAnimationFrame((tt) => this.frame(tt));
    if (t - this.lastFrame < 33) return;            // ~30 fps is plenty, keeps the Pi cool
    const dt = Math.min(0.1, (t - (this.lastFrame || t)) / 1000);
    this.lastFrame = t;
    this.draw(t / 1000, dt, (t - this.started) / 1000);
  },

  draw(s, dt, age) {
    const { ctx, W, H } = this;
    const st = lastStatus || {};
    const link = st.link || {};
    const down = !(link.present && link.link);
    const C1 = down ? "#ff2e4d" : "#00f0ff";      // primary neon
    const C2 = down ? "#ff8a00" : "#ff2bd6";      // accent
    const mono = "'DejaVu Sans Mono', 'Consolas', monospace";

    ctx.fillStyle = "#04050b";
    ctx.fillRect(0, 0, W, H);

    // --- data rain (hex), faint
    ctx.font = `13px ${mono}`;
    ctx.textAlign = "center";
    const G = "0123456789ABCDEF<>/\\|[]#";
    this.rain.forEach((c, i) => {
      c.y += c.v * dt;
      if (c.y - c.n * 15 > H * 0.62) { c.y = -Math.random() * 200; c.v = 40 + Math.random() * 90; }
      for (let k = 0; k < c.n; k++) {
        const y = c.y - k * 15;
        if (y < 0 || y > H * 0.62) continue;
        const a = k === 0 ? 0.55 : 0.28 * (1 - k / c.n);
        ctx.fillStyle = k === 0 ? `rgba(210,255,255,${a})` : hexA(C1, a);
        ctx.fillText(G[(Math.floor(s * 8 + i * 7 + k * 3)) % G.length], i * 16 + 8, y);
      }
    });

    // --- perspective grid floor
    const hz = H * 0.64;
    const sky = ctx.createLinearGradient(0, hz - 120, 0, hz);
    sky.addColorStop(0, "rgba(0,0,0,0)");
    sky.addColorStop(1, hexA(C2, 0.22));
    ctx.fillStyle = sky;
    ctx.fillRect(0, hz - 120, W, 120);
    ctx.strokeStyle = hexA(C2, 0.9);
    ctx.lineWidth = 2;
    ctx.shadowColor = C2; ctx.shadowBlur = 8;
    line(ctx, 0, hz, W, hz);
    ctx.shadowBlur = 0;
    ctx.lineWidth = 1;
    const vx = W / 2;
    for (let k = -12; k <= 12; k++) {
      ctx.strokeStyle = hexA(C2, 0.45);
      line(ctx, vx + k * 14, hz, vx + k * W * 0.22, H);
    }
    const phase = (s * 0.9) % 1;
    for (let k = 0; k < 14; k++) {
      const z = 14 - k - phase;                       // far -> near
      const y = hz + (H - hz) * (1 / Math.max(z, 0.35)) * 0.9;
      if (y > H) continue;
      ctx.strokeStyle = hexA(C2, Math.min(0.75, 0.1 + 0.65 * (1 - z / 14)));
      line(ctx, 0, y, W, y);
    }
    // fade the floor out toward the bottom so the HUD text stays readable
    const fl = ctx.createLinearGradient(0, hz, 0, H);
    fl.addColorStop(0, "rgba(4,5,11,0)");
    fl.addColorStop(1, "rgba(4,5,11,0.75)");
    ctx.fillStyle = fl;
    ctx.fillRect(0, hz, W, H - hz);

    // --- HUD drifts a few px so nothing sits still on the panel
    const dx = Math.sin(s / 23) * 6, dy = Math.cos(s / 31) * 6;
    ctx.save();
    ctx.translate(dx, dy);

    // rotating rings around the clock
    const cx = W / 2, cy = H * 0.3, R = Math.min(W, H) * 0.36;
    ctx.lineWidth = 2;
    ring(ctx, cx, cy, R, s * 0.35, 3, 0.9, hexA(C1, 0.75));
    ring(ctx, cx, cy, R - 12, -s * 0.6, 6, 0.35, hexA(C2, 0.6));
    ctx.lineWidth = 1;
    ring(ctx, cx, cy, R + 10, s * 0.15, 48, 0.08, hexA(C1, 0.5));
    // radar sweep
    const sw = s * 1.2 % (Math.PI * 2);
    const sg = ctx.createConicGradient ? ctx.createConicGradient(sw - 0.9, cx, cy) : null;
    if (sg) {
      sg.addColorStop(0, "rgba(0,0,0,0)");
      sg.addColorStop(0.14, hexA(C1, 0.16));
      sg.addColorStop(0.145, "rgba(0,0,0,0)");
      ctx.fillStyle = sg;
      ctx.beginPath(); ctx.arc(cx, cy, R - 18, 0, Math.PI * 2); ctx.fill();
    }

    // clock with RGB split + occasional glitch slices
    const now = new Date();
    const hh = String(now.getHours()).padStart(2, "0"), mm = String(now.getMinutes()).padStart(2, "0");
    const txt = `${hh}${now.getSeconds() % 2 ? ":" : " "}${mm}`;
    const fs = Math.round(R * 0.62);
    ctx.font = `700 ${fs}px ${mono}`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    const glitch = Math.random() < 0.04;
    const split = glitch ? 6 : 2;
    ctx.globalCompositeOperation = "lighter";
    ctx.fillStyle = hexA(C2, 0.85); ctx.fillText(txt, cx - split, cy);
    ctx.fillStyle = hexA(C1, 0.85); ctx.fillText(txt, cx + split, cy);
    ctx.globalCompositeOperation = "source-over";
    ctx.shadowColor = C1; ctx.shadowBlur = 18;
    ctx.fillStyle = "#e8feff"; ctx.fillText(txt, cx, cy);
    ctx.shadowBlur = 0;
    if (glitch) {
      for (let k = 0; k < 3; k++) {
        const y0 = cy - fs / 2 + Math.random() * fs, hgt = 4 + Math.random() * 10;
        ctx.save();
        ctx.beginPath(); ctx.rect(0, y0, W, hgt); ctx.clip();
        ctx.fillStyle = "#04050b"; ctx.fillRect(0, y0, W, hgt);
        ctx.fillStyle = Math.random() < 0.5 ? C1 : C2;
        ctx.fillText(txt, cx + (Math.random() - 0.5) * 30, cy);
        ctx.restore();
      }
    }
    ctx.font = `600 15px ${mono}`;
    ctx.fillStyle = hexA(C1, 0.9);
    ctx.fillText(now.toLocaleDateString([], { weekday: "short", day: "2-digit", month: "short", year: "numeric" }).toUpperCase(), cx, cy + fs * 0.62);

    // status readout, typed out when the saver starts
    ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
    const sp = link.speed >= 1000 ? `${link.speed / 1000} Gb/s` : link.speed ? `${link.speed} Mb/s` : "";
    const rows = [
      [">", `WIREHOUND // ${down ? "ALERT" : "STANDBY"}`, C2],
      ["LINK", down ? (link.present ? "NO LINK" : `${st.interface || "eth0"} MISSING`) : `UP ${sp} ${(link.duplex || "").toUpperCase()}`, down ? C1 : "#9dffb0"],
      ["IPv4", (st.ip && st.ip.ipv4) || "--.--.--.--", "#d7faff"],
      ["GW", (st.ip && st.ip.gateway) || "--", "#d7faff"],
    ];
    if (this.sw) rows.push(["PORT", [this.sw.switch, this.sw.port].filter(Boolean).join(" / "), "#d7faff"]);
    if (st.thermal && st.thermal.present) rows.push(["CPU", `${Math.round(st.thermal.cpu_c)}°C`, "#d7faff"]);
    if (st.battery && st.battery.present) rows.push(["BATT", `${Math.round(st.battery.percent)}%${st.battery.charging ? " CHG" : ""}`, "#d7faff"]);
    let budget = Math.floor(age * 45);               // characters revealed so far
    const x0 = 22, lh = 24;
    let y = H - 44 - (rows.length - 1) * lh;

    // WireHound logo in the band between the clock ring and the readout
    const top = cy + R + 18, bottom = y - 24;
    if (MARK.complete && MARK.naturalWidth) drawMark(ctx, cx, top, bottom, glitch || Math.random() < 0.02);
    else logo(ctx, cx, (hz + y - 16) / 2, Math.min(40, (y - 16 - hz) * 0.42), false, mono);   // until the image loads
    ctx.font = `14px ${mono}`;
    for (const [k, v, col] of rows) {
      const kt = k.padEnd(5, " "), vt = String(v);
      const take = Math.max(0, Math.min(kt.length + vt.length, budget));
      budget -= kt.length + vt.length;
      ctx.fillStyle = hexA(C1, 0.65);
      ctx.fillText(kt.slice(0, take), x0, y);
      ctx.fillStyle = col;
      if (take > kt.length) ctx.fillText(vt.slice(0, take - kt.length), x0 + ctx.measureText(kt).width + 6, y);
      y += lh;
    }
    if (budget > 0 && Math.floor(s * 2) % 2) { ctx.fillStyle = C1; ctx.fillRect(x0, y - lh - 2 + 6, 9, 3); }

    // big pulsing warning when the cable is pulled
    if (down) {
      const a = 0.55 + 0.45 * Math.sin(s * 5);
      ctx.textAlign = "center";
      ctx.font = `800 30px ${mono}`;
      ctx.shadowColor = "#ff2e4d"; ctx.shadowBlur = 20;
      ctx.fillStyle = `rgba(255,60,90,${a})`;
      ctx.fillText(link.present ? "⚠ NO LINK" : "⚠ NO ADAPTER", cx, cy + R * 0.68);   // inside the ring, clear of the logo
      ctx.shadowBlur = 0;
    }
    ctx.restore();

    // --- frame: corner brackets + scrolling hex ticker
    ctx.strokeStyle = hexA(C1, 0.8); ctx.lineWidth = 2;
    const m = 10, L = 26;
    [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m, 1, -1], [W - m, H - m, -1, -1]].forEach(([x, yy, sx, sy]) => {
      ctx.beginPath(); ctx.moveTo(x, yy + sy * L); ctx.lineTo(x, yy); ctx.lineTo(x + sx * L, yy); ctx.stroke();
    });
    ctx.font = `11px ${mono}`;
    ctx.textAlign = "left";
    ctx.fillStyle = hexA(C1, 0.45);
    const tick = this.ticker || (this.ticker = Array.from({ length: 64 }, () => Math.floor(Math.random() * 256).toString(16).padStart(2, "0").toUpperCase()).join(" "));
    const tw = ctx.measureText(tick + "   ").width;
    const off = -((s * 30) % tw);
    ctx.fillText(tick, 44 + off, 24); ctx.fillText(tick, 44 + off + tw, 24);
    ctx.fillStyle = "#04050b"; ctx.fillRect(0, 12, 42, 16); ctx.fillRect(W - 42, 12, 42, 16);
    ctx.fillStyle = hexA(C2, 0.8); ctx.textAlign = "right";
    ctx.fillText("TAP TO WAKE", W - 22, H - 20);
  },
};

function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}
/** The real logo artwork, as big as fits between top and bottom, centred on x.
    A soft dark halo keeps the grid and data rain from cluttering it; on a glitch frame
    the logo jumps and a few horizontal slices shift, like the clock. */
function drawMark(ctx, x, top, bottom, glitch) {
  const ar = MARK.naturalWidth / MARK.naturalHeight;
  let h = Math.max(60, bottom - top), w = h * ar;
  if (w > ctx.canvas.width * 0.8) { w = ctx.canvas.width * 0.8; h = w / ar; }
  const x0 = x - w / 2, y0 = top + (bottom - top - h) / 2;
  ctx.save();
  const halo = ctx.createRadialGradient(x, y0 + h / 2, 0, x, y0 + h / 2, w * 0.62);
  halo.addColorStop(0, "rgba(4,5,11,0.85)");
  halo.addColorStop(1, "rgba(4,5,11,0)");
  ctx.fillStyle = halo;
  ctx.fillRect(x0 - w * 0.2, y0 - h * 0.1, w * 1.4, h * 1.2);
  const jx = glitch ? (Math.random() - 0.5) * 10 : 0;
  ctx.drawImage(MARK, x0 + jx, y0, w, h);
  if (glitch) {
    for (let k = 0; k < 2; k++) {
      const sy = Math.random() * h, sh = 3 + Math.random() * 7, off = (Math.random() - 0.5) * 24;
      const iw = MARK.naturalWidth, ih = MARK.naturalHeight;
      ctx.drawImage(MARK, 0, sy / h * ih, iw, sh / h * ih, x0 + jx + off, y0 + sy, w, sh);
    }
  }
  ctx.restore();
}
/** Fallback hex badge + wordmark centred on (x, y), used only until the logo image has loaded. */
function logo(ctx, x, y, r, glitch, mono) {
  const AMBER = "#f5b041", CYAN = "#22d3ee", DARK = "#0b0d12";
  const name = "WireHound";
  ctx.save();
  ctx.font = `700 ${Math.round(r * 0.85)}px ${mono}`;
  const nw = ctx.measureText(name).width;
  const hw = r * 0.866, gap = r * 0.5;
  const left = x - (hw * 2 + gap + nw) / 2;
  const hx = left + hw, tx = left + hw * 2 + gap;
  const jx = glitch ? (Math.random() - 0.5) * 10 : 0;     // the whole badge jumps on a glitch

  const hexPath = (rr) => {
    ctx.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = -Math.PI / 2 + i * Math.PI / 3;
      ctx[i ? "lineTo" : "moveTo"](hx + jx + rr * Math.cos(a), y + rr * Math.sin(a));
    }
    ctx.closePath();
  };
  // traces off the two outer corners
  ctx.strokeStyle = hexA(AMBER, 0.8); ctx.lineWidth = 1.5;
  line(ctx, hx + jx - hw, y - r / 2, hx + jx - hw - r * 0.5, y - r * 0.8);
  ctx.beginPath(); ctx.arc(hx + jx - hw - r * 0.5 - 2.5, y - r * 0.8 - 1.5, 2.5, 0, Math.PI * 2); ctx.stroke();

  hexPath(r);
  ctx.fillStyle = DARK; ctx.fill();
  ctx.shadowColor = AMBER; ctx.shadowBlur = 12;
  ctx.strokeStyle = AMBER; ctx.lineWidth = 3; ctx.stroke();
  ctx.shadowBlur = 0;
  ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
  hexPath(r * 0.78); ctx.stroke();
  ctx.setLineDash([]);

  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.font = `700 ${Math.round(r * 0.72)}px ${mono}`;
  const sp = glitch ? 4 : 1.5;
  ctx.fillStyle = hexA(CYAN, 0.85); ctx.fillText("WH", hx + jx - sp, y - r * 0.08);
  ctx.fillStyle = AMBER; ctx.fillText("WH", hx + jx + sp * 0.6, y - r * 0.08);
  ctx.fillStyle = DARK; ctx.fillRect(hx + jx - r * 0.5, y - r * 0.26, r * 0.42, 1.5);   // glitch slice
  ctx.font = `${Math.max(9, Math.round(r * 0.26))}px ${mono}`;
  ctx.fillStyle = AMBER; ctx.fillText("LT-1", hx + jx, y + r * 0.45);

  // wordmark with a dark halo so the grid behind doesn't clutter it
  ctx.textAlign = "left";
  ctx.font = `700 ${Math.round(r * 0.85)}px ${mono}`;
  ctx.shadowColor = "#04050b"; ctx.shadowBlur = 10;
  ctx.fillStyle = "#e6edf3"; ctx.fillText(name, tx + jx, y - r * 0.12);
  ctx.shadowBlur = 0;
  ctx.fillStyle = CYAN; ctx.fillRect(tx + jx, y + r * 0.3, nw, 2);
  ctx.font = `${Math.max(9, Math.round(r * 0.3))}px ${mono}`;
  ctx.fillStyle = "#8b949e"; ctx.fillText("0x57 0x48 // garage built", tx + jx, y + r * 0.62);
  ctx.restore();
}
function line(ctx, x1, y1, x2, y2) { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); }
/** n arc segments, each `fill` of its share of the circle, rotated by `rot`. */
function ring(ctx, x, y, r, rot, n, fill, color) {
  ctx.strokeStyle = color;
  const seg = (Math.PI * 2) / n;
  for (let i = 0; i < n; i++) {
    ctx.beginPath();
    ctx.arc(x, y, r, rot + i * seg, rot + i * seg + seg * fill);
    ctx.stroke();
  }
}

SS.init();
