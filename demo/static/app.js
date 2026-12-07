(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // Block layout of Canada (SVG units). Nodes are placed inside their block by lat/lon.
  const BLOCKS = {
    YT:  { x: 20,  y: 40,  w: 100, h: 110, label: "Yukon" },
    NT:  { x: 135, y: 20,  w: 160, h: 130, label: "NWT" },
    NU:  { x: 310, y: 0,   w: 250, h: 150, label: "Nunavut" },
    BC:  { x: 20,  y: 170, w: 110, h: 190, label: "British Columbia" },
    AB:  { x: 145, y: 170, w: 90,  h: 190, label: "Alberta" },
    SK:  { x: 250, y: 170, w: 90,  h: 190, label: "Saskatchewan" },
    MB:  { x: 355, y: 170, w: 95,  h: 190, label: "Manitoba" },
    ON:  { x: 465, y: 170, w: 135, h: 220, label: "Ontario" },
    QC:  { x: 615, y: 120, w: 150, h: 270, label: "Quebec" },
    NL:  { x: 780, y: 130, w: 110, h: 120, label: "Newfoundland" },
    MAR: { x: 780, y: 270, w: 110, h: 120, label: "Maritimes" },
  };
  const SVGNS = "http://www.w3.org/2000/svg";

  const state = { cfg: null, data: null, selected: null, timer: null, heldTimer: null };

  const sliders = {
    temperature: { el: $("temperature"), out: $("temperature-val"), unit: "°C" },
    wind:        { el: $("wind"),        out: $("wind-val"),        unit: " km/h" },
    humidity:    { el: $("humidity"),    out: $("humidity-val"),    unit: "%" },
    precip:      { el: $("precip"),      out: $("precip-val"),      unit: " mm/day" },
  };
  const weekEl = $("week");

  async function getJSON(url, opts) {
    const r = await fetch(url, opts);
    if (!r.ok) throw new Error(`${url}: ${r.status} ${await r.text()}`);
    return r.json();
  }

  function el(name, attrs = {}, parent) {
    const e = document.createElementNS(SVGNS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  function syncOutputs() {
    for (const s of Object.values(sliders)) s.out.textContent = s.el.value + s.unit;
    $("week-label").textContent = state.cfg.week_labels[weekEl.value];
  }

  // ---------- map ----------
  function drawBlocks() {
    const svg = $("map");
    svg.innerHTML = "";
    for (const [code, b] of Object.entries(BLOCKS)) {
      el("rect", { class: "block", x: b.x, y: b.y, width: b.w, height: b.h, rx: 6 }, svg);
      const t = el("text", { class: "block-label", x: b.x + b.w / 2, y: b.y + b.h - 8 }, svg);
      t.textContent = b.label;
    }
    el("g", { id: "nodes" }, svg);
  }

  function renderNodes() {
    const g = document.getElementById("nodes");
    g.innerHTML = "";
    for (const n of state.data.nodes) {
      const b = BLOCKS[n.province];
      if (!b) continue;
      const cx = b.x + n.x * b.w;
      const cy = b.y + n.y * (b.h - 18);   // keep clear of the block label
      const halo = Math.min(34, 7 + Math.sqrt(n.predicted_mw) * 2.6);
      const grp = el("g", { class: `node ${n.risk}` + (state.selected === n.id ? " selected" : ""), "data-id": n.id }, g);
      el("circle", { class: "halo", cx, cy, r: halo }, grp);
      el("circle", { class: "core", cx, cy, r: n.risk === "low" ? 3.5 : 5 }, grp);
      grp.addEventListener("mousemove", (ev) => showTip(ev, n));
      grp.addEventListener("mouseleave", () => ($("tooltip").hidden = true));
      grp.addEventListener("click", () => { state.selected = n.id; renderNodes(); renderDetail(); });
    }
  }

  function showTip(ev, n) {
    const tip = $("tooltip"), wrap = document.querySelector(".map-wrap").getBoundingClientRect();
    tip.hidden = false;
    tip.innerHTML = `<b>${n.predicted_mw.toFixed(1)} MW</b> &middot; ${n.lat.toFixed(1)}, ${n.lon.toFixed(1)}`;
    tip.style.left = ev.clientX - wrap.left + 14 + "px";
    tip.style.top = ev.clientY - wrap.top + 14 + "px";
  }

  function renderDetail() {
    const box = $("detail");
    const n = state.data.nodes.find((x) => x.id === state.selected);
    if (!n) { box.textContent = "Click a node to see its details."; return; }
    const d = n.predicted_mw - n.baseline_mw;
    const sign = d >= 0 ? "+" : "";
    box.innerHTML =
      `<b>${BLOCKS[n.province].label}</b> &middot; grid cell ${n.lat.toFixed(1)}&deg;, ${n.lon.toFixed(1)}&deg;` +
      ` &middot; fuel: ${n.fuel_type} &middot; elevation ${Math.round(n.elevation)} m<br>` +
      `Predicted max FRP: <b>${n.predicted_mw.toFixed(1)} MW</b> (${n.risk} risk) &middot; ` +
      `seasonal standard: ${n.baseline_mw.toFixed(1)} MW &middot; change from conditions: <b>${sign}${d.toFixed(1)} MW</b>`;
  }

  function renderProvinces() {
    const tb = document.querySelector("#prov-table tbody");
    tb.innerHTML = "";
    for (const p of state.data.provinces) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${p.name}</td><td>${p.nodes}</td><td>${p.mean_mw.toFixed(1)}</td>` +
        `<td>${p.max_mw.toFixed(1)}</td><td class="${p.high ? "hi" : ""}">${p.high}</td>`;
      tb.appendChild(tr);
    }
  }

  // ---------- predictions ----------
  async function refresh() {
    const body = {
      week: +weekEl.value,
      temperature_c: +sliders.temperature.el.value,
      wind_kmh: +sliders.wind.el.value,
      humidity_pct: +sliders.humidity.el.value,
      precipitation_mm: +sliders.precip.el.value,
    };
    try {
      state.data = await getJSON("/api/predict", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
    } catch (e) { console.error(e); $("detail").textContent = "Prediction failed: " + e.message; return; }
    renderNodes(); renderDetail(); renderProvinces();
  }
  const refreshSoon = () => { clearTimeout(state.timer); state.timer = setTimeout(refresh, 120); };

  async function resetToSeasonal() {
    const s = await getJSON(`/api/seasonal?week=${weekEl.value}`);
    sliders.temperature.el.value = s.temperature_c;
    sliders.wind.el.value = s.wind_kmh;
    sliders.humidity.el.value = s.humidity_pct;
    sliders.precip.el.value = s.precipitation_mm;
    syncOutputs();
    refresh();
  }

  // ---------- held-out scatter (log-log, actual vs predicted) ----------
  async function loadHeldout() {
    const h = await getJSON(`/api/heldout?week=${weekEl.value}`);
    $("heldout-desc").innerHTML =
      `${h.label}: <b>${h.rows_in_week.toLocaleString()}</b> held-out rows (showing ${h.shown}). ` +
      `MAE this week: <b>${h.mae_week.toFixed(2)} MW</b> &middot; all weeks: ${h.mae_all.toFixed(2)} MW`;
    drawScatter(h.points);
  }

  function drawScatter(points) {
    const c = $("scatter"), ctx = c.getContext("2d");
    const W = c.width, H = c.height, m = { l: 52, r: 14, t: 12, b: 40 };
    ctx.clearRect(0, 0, W, H);
    const lo = Math.log10(0.1), hi = Math.log10(2000);
    const X = (v) => m.l + ((Math.log10(Math.max(v, 0.1)) - lo) / (hi - lo)) * (W - m.l - m.r);
    const Y = (v) => H - m.b - ((Math.log10(Math.max(v, 0.1)) - lo) / (hi - lo)) * (H - m.t - m.b);
    ctx.font = "11px sans-serif"; ctx.fillStyle = "#94a3b8"; ctx.strokeStyle = "#1f2b42";
    for (const t of [0.1, 1, 10, 100, 1000]) {
      ctx.beginPath(); ctx.moveTo(X(t), m.t); ctx.lineTo(X(t), H - m.b); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(m.l, Y(t)); ctx.lineTo(W - m.r, Y(t)); ctx.stroke();
      ctx.textAlign = "center"; ctx.fillText(t, X(t), H - m.b + 15);
      ctx.textAlign = "right"; ctx.fillText(t, m.l - 6, Y(t) + 4);
    }
    ctx.textAlign = "center";
    ctx.fillText("Actual max FRP (MW, log scale)", (W + m.l) / 2, H - 6);
    ctx.save(); ctx.translate(12, (H - m.b) / 2); ctx.rotate(-Math.PI / 2);
    ctx.fillText("Predicted (MW)", 0, 0); ctx.restore();
    ctx.strokeStyle = "#64748b"; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(X(0.1), Y(0.1)); ctx.lineTo(X(2000), Y(2000)); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(96,165,250,.45)";
    for (const p of points) { ctx.beginPath(); ctx.arc(X(p.actual), Y(p.predicted), 2.6, 0, 6.283); ctx.fill(); }
  }

  // ---------- model card ----------
  function renderModel() {
    const m = state.cfg.model, mt = m.metrics || {};
    $("model-title").textContent = `Supervised Model: ${m.name} regression`;
    const cards = [
      ["Held-out MAE", mt["MAE (MW)"], " MW", 2], ["Held-out RMSE", mt["RMSE (MW)"], " MW", 2],
      ["Median abs. error", mt["Median AE (MW)"], " MW", 2], ["R² (log scale)", mt["R² (log1p)"], "", 3],
    ].filter((c) => typeof c[1] === "number");
    $("metrics").innerHTML = cards.map(([l, v, u, d]) =>
      `<div class="metric"><span>${l}</span><b>${v.toFixed(d)}${u}</b></div>`).join("");
    $("model-note").textContent =
      `Predicts the maximum fire radiative power (MW) per grid cell per day. ` +
      `Metrics come from ${m.heldout_rows.toLocaleString()} held-out rows the model never trained on.`;
    $("lg-mod").textContent = state.cfg.thresholds.moderate_mw;
    $("lg-high").textContent = state.cfg.thresholds.high_mw;
  }

  // ---------- init ----------
  async function init() {
    state.cfg = await getJSON("/api/config");
    for (const [k, s] of Object.entries(sliders)) {
      const r = state.cfg.sliders[k];
      s.el.min = r.min; s.el.max = r.max; s.el.step = r.step;
    }
    weekEl.max = state.cfg.weeks; weekEl.value = state.cfg.default_week;
    drawBlocks(); renderModel();
    await resetToSeasonal();
    loadHeldout();

    for (const s of Object.values(sliders)) s.el.addEventListener("input", () => { syncOutputs(); refreshSoon(); });
    weekEl.addEventListener("input", () => {
      syncOutputs(); refreshSoon();
      clearTimeout(state.heldTimer); state.heldTimer = setTimeout(loadHeldout, 250);
    });
    $("reset").addEventListener("click", resetToSeasonal);
  }
  init().catch((e) => { console.error(e); $("detail").textContent = "Failed to start: " + e.message; });
})();
