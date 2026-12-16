const state = {
  mode: "flow",
  ports: [],
  portMap: {},
  legs: [],
  seaRoutes: {},
  summary: {},
  sources: new Set(["TPR"]),
  targets: new Set(["MRK"]),
  flowResult: null,
  map: null,
  tileLayer: null,
  edgeLayer: null,
  portLayer: null,
};

// Rough bounding box of Indonesia (lat/lon) with a small margin.
const INDONESIA_BOUNDS = L.latLngBounds([-11.8, 94.0], [7.2, 141.6]);

function fmt(n) {
  return Number(n).toLocaleString("en-US");
}

function fmtCurrency(n) {
  return "Rp " + Number(n).toLocaleString("en-US");
}

// Million-rupiah value -> "Rp 850 M" or "Rp 21.2 B"
function rpM(m) {
  const v = Number(m) || 0;
  return Math.abs(v) >= 1000 ? `Rp ${(v / 1000).toFixed(1)} B` : `Rp ${fmt(v)} M`;
}

// "Pelabuhan Yos Sudarso Ambon" -> "Yos Sudarso Ambon Port"
function portName(p) {
  const n = p.name || "";
  return n.startsWith("Pelabuhan ") ? `${n.slice(10)} Port` : n;
}

window.addEventListener("resize", () => fitTargetList());

function initMap() {
  state.map = L.map("osm-map", {
    center: INDONESIA_BOUNDS.getCenter(),
    zoom: 5,
    maxZoom: 12,
    zoomSnap: 0.25,
    maxBounds: INDONESIA_BOUNDS,
    maxBoundsViscosity: 1.0,
    worldCopyJump: false,
  });

  state.tileLayer = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 18,
    noWrap: true,
  }).addTo(state.map);

  state.edgeLayer = L.layerGroup().addTo(state.map);
  state.portLayer = L.layerGroup().addTo(state.map);

  fitIndonesia();
  state.map.on("resize", lockMinZoom);
}

// The furthest the user can zoom out is the level where all of Indonesia fits.
function lockMinZoom() {
  const z = state.map.getBoundsZoom(INDONESIA_BOUNDS, false);
  state.map.setMinZoom(z);
  if (state.map.getZoom() < z) state.map.setZoom(z);
}

function fitIndonesia() {
  state.map.invalidateSize();
  lockMinZoom();
  state.map.fitBounds(INDONESIA_BOUNDS);
}

async function init() {
  initMap();
  const res = await fetch("/api/network");
  const data = await res.json();
  state.ports = data.ports;
  state.legs = data.legs;
  state.seaRoutes = data.sea_routes || {};
  state.summary = data.summary;
  data.ports.forEach((p) => (state.portMap[p.port_id] = p));

  buildControls();
  buildDataTab();
  bindEvents();
  document.querySelector("#flow-controls .fold-box").addEventListener("toggle", fitTargetList);
  fitTargetList();
  await runFlow();
}

function buildControls() {
  const srcList = document.getElementById("source-list");
  const dstList = document.getElementById("target-list");

  const hubs = state.ports.filter((p) => p.is_hub);

  srcList.innerHTML = hubs
    .map(
      (p) =>
        `<span class="chip ${state.sources.has(p.port_id) ? "selected-src" : ""}" data-src="${p.port_id}">${p.port_id} · ${p.city}</span>`
    )
    .join("");

  dstList.innerHTML = state.ports
    .map(
      (p) =>
        `<span class="chip ${state.targets.has(p.port_id) ? "selected-dst" : ""}" data-dst="${p.port_id}">${p.port_id} · ${p.city}</span>`
    )
    .join("");

}

// One set of rules for every control, so the map and the left panel always agree.
function toggleSource(pid) {
  if (state.sources.has(pid)) {
    if (state.sources.size > 1) state.sources.delete(pid);
  } else {
    state.sources.add(pid);
    state.targets.delete(pid);
    if (!state.targets.size) state.targets.add(defaultTarget());
  }
}

function toggleTarget(pid) {
  if (state.targets.has(pid)) {
    if (state.targets.size > 1) state.targets.delete(pid);
  } else {
    state.targets.add(pid);
    state.sources.delete(pid);
    if (!state.sources.size) state.sources.add(defaultSource());
  }
}

function defaultSource() {
  return ["TPR", "MKS", "TJP"].find((p) => !state.targets.has(p));
}

function defaultTarget() {
  return state.sources.has("MRK") ? "DBO" : "MRK";
}

// Quick target groups: 3T-area ports, never the currently selected origins.
function setTargets(filterFn) {
  const picked = state.ports.filter((p) => p.is_3t && filterFn(p) && !state.sources.has(p.port_id));
  if (picked.length) state.targets = new Set(picked.map((p) => p.port_id));
}

function clearPreset() {
  document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
}

// Called after any manual change: refresh chips, drop the preset highlight, rerun.
// reopenPid keeps the clicked port's popup open after the map redraws.
function onSelectionChanged(reopenPid) {
  clearPreset();
  syncChips();
  state.reopenPid = reopenPid || null;
  runFlow();
}

// Give the destination list all the free height in the left panel (min 132px), with its own scrollbar.
function fitTargetList() {
  const list = document.getElementById("target-list");
  const panel = document.querySelector(".controls-panel");
  const key = document.querySelector(".map-key");
  if (!list || !panel || !list.offsetParent) return;
  list.style.maxHeight = "none";
  list.style.height = "132px";
  const panelBottom = panel.getBoundingClientRect().bottom - 14; // panel padding
  const listTop = list.getBoundingClientRect().top;
  const keyH = key ? key.getBoundingClientRect().height + 10 : 0;
  const foldPad = 12; // fold-body bottom padding + border
  list.style.height = `${Math.max(132, Math.floor(panelBottom - listTop - keyH - foldPad))}px`;
}

function updateCounts() {
  const s = state.sources.size;
  const t = state.targets.size;
  document.getElementById("src-count").textContent = `${s} selected`;
  document.getElementById("dst-count").textContent = `${t} selected`;
}

function syncChips() {
  updateCounts();
  document.querySelectorAll("[data-src]").forEach((el) => {
    el.classList.toggle("selected-src", state.sources.has(el.dataset.src));
  });
  document.querySelectorAll("[data-dst]").forEach((el) => {
    el.classList.toggle("selected-dst", state.targets.has(el.dataset.dst));
  });
}

function bindEvents() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.mode = btn.dataset.mode;
      updateModeVisibility();
      setTimeout(() => state.map && state.map.invalidateSize(), 50);
      if (state.mode === "flow") {
        fitTargetList();
        await runFlow();
      }
      else await showExplorer();
    });
  });

  document.getElementById("source-list").addEventListener("click", (e) => {
    const pid = e.target.dataset.src;
    if (!pid) return;
    toggleSource(pid);
    onSelectionChanged();
  });

  document.getElementById("target-list").addEventListener("click", (e) => {
    const pid = e.target.dataset.dst;
    if (!pid) return;
    toggleTarget(pid);
    onSelectionChanged();
  });

  document.getElementById("btn-all-3t").addEventListener("click", () => {
    setTargets(() => true);
    onSelectionChanged();
  });
  document.getElementById("btn-papua-3t").addEventListener("click", () => {
    setTargets((p) => p.province.includes("Papua"));
    onSelectionChanged();
  });
  document.getElementById("btn-maluku-3t").addEventListener("click", () => {
    setTargets((p) => p.province.includes("Maluku"));
    onSelectionChanged();
  });
  document.getElementById("btn-clear-targets").addEventListener("click", () => {
    state.targets = new Set([defaultTarget()]);
    onSelectionChanged();
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      applyPreset(btn.dataset.preset);
    });
  });
}

function applyPreset(name) {
  state.closedPort = "";
  if (name === "sby_mrk") {
    state.sources = new Set(["TPR"]);
    state.targets = new Set(["MRK"]);
  } else if (name === "dual_papua") {
    state.sources = new Set(["TPR", "MKS"]);
    state.targets = new Set(["SRG", "FKF", "KMN", "PMK", "MRK", "NBR", "BIK", "DPR"]);
  } else if (name === "dual_maluku") {
    state.sources = new Set(["TPR", "MKS"]);
    state.targets = new Set(["TUL", "DBO", "SML", "ELT", "KSR", "MOA"]);
  } else if (name === "sorong_closed") {
    state.sources = new Set(["TPR", "MKS"]);
    state.targets = new Set(["DPR"]);
    state.closedPort = "SRG";
  }
  syncChips();
  runFlow();
}

function updateModeVisibility() {
  const m = state.mode;
  document.getElementById("flow-controls").classList.toggle("hidden", m !== "flow");
  document.getElementById("data-controls").classList.toggle("hidden", m !== "data");

  document.getElementById("flow-results").classList.toggle("hidden", m !== "flow");
  document.getElementById("data-results").classList.toggle("hidden", m !== "data");

  document.getElementById("explorer-stage").classList.toggle("hidden", m !== "data");
  document.querySelector(".map-panel").classList.toggle("explorer-mode", m === "data");

  document.getElementById("map-title").textContent = m === "data" ? "Port explorer" : "Tol Laut route map";
  document.getElementById("map-subtitle").textContent =
    m === "data" ? "Where staple goods cost the most. Click a port for details." : "Click a port for actions";
  document.getElementById("map-legend").classList.toggle("hidden", m === "data");

}

async function runFlow() {
  const reqId = (state.flowReq = (state.flowReq || 0) + 1);
  const disabledPort = state.closedPort || "";

  const res = await fetch("/api/flow", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      sources: Array.from(state.sources),
      targets: Array.from(state.targets),
      disabled_ports: disabledPort ? [disabledPort] : [],
    }),
  });
  const result = await res.json();
  if (reqId !== state.flowReq) return; // a newer request is in flight; drop this stale one
  state.flowResult = result;
  renderFlowResults(state.flowResult, disabledPort);
  if (state.mode === "flow") renderFlowMap(state.flowResult, disabledPort);
}

function renderFlowResults(data, disabledPort) {
  const sim = data.simulation || {};
  const outcome = sim.game_outcome || { score: 60, grade: "B", verdict: "" };
  const prices = sim.market_prices || {};

  // 1. Game Outcome Banner
  const gradeEl = document.getElementById("outcome-grade");
  gradeEl.textContent = outcome.grade || "B";
  gradeEl.className = `outcome-grade grade-${outcome.grade || "B"}`;
  const sc = outcome.score || 0;
  document.getElementById("outcome-score").textContent = `${sc}/100`;
  const barEl = document.getElementById("score-bar-fill");
  if (barEl) barEl.style.width = `${sc}%`;
  const shortVerdicts = {
    S: "Supply maxed out, 3T prices well down.",
    A: "Supply up, prices starting to fall.",
    B: "Baseline. Bottlenecks can still be upgraded.",
    C: "Disruption is cutting supply.",
    D: "All routes cut, prices spiking.",
  };
  document.getElementById("outcome-verdict").textContent = shortVerdicts[outcome.grade] || outcome.verdict || "";

  // 2. KPI cards: capacity, fuel, market price
  document.getElementById("kpi-max-flow").textContent = `${fmt(data.max_flow_ton_month)} t`;
  const delta = data.delta_ton_month;
  const deltaText =
    delta === 0
      ? "baseline"
      : `${delta > 0 ? "+" : ""}${fmt(delta)} t vs baseline`;
  document.getElementById("kpi-flow-delta").textContent = deltaText;

  const kl = Math.round((sim.fuel_liters || 0) / 1000);
  document.getElementById("kpi-fuel-liters").textContent = `${fmt(kl)} kL`;
  document.getElementById("kpi-fuel-cost").textContent = `Rp ${fmt(sim.fuel_cost_million_idr || 0)} M`;

  const relief = prices.price_relief_pct || 0;
  const reliefEl = document.getElementById("kpi-price-relief");
  if (relief > 0) {
    reliefEl.textContent = `-${relief}%`;
    document.getElementById("kpi-price-sub").textContent = "lower";
  } else if (relief < 0) {
    reliefEl.textContent = `+${Math.abs(relief)}%`;
    document.getElementById("kpi-price-sub").textContent = "higher";
  } else {
    reliefEl.textContent = "0%";
    document.getElementById("kpi-price-sub").textContent = "baseline";
  }

  // 3. Market price cards (rice, cooking oil, cement)
  const priceItems = [
    {
      name: "Rice /kg",
      sim: prices.sim_rice_idr,
      delta: prices.rice_delta_idr,
      java: prices.java_rice_idr,
    },
    {
      name: "Cooking oil /L",
      sim: prices.sim_oil_idr,
      delta: prices.oil_delta_idr,
      java: prices.java_oil_idr,
    },
    {
      name: "Cement /bag",
      sim: prices.sim_cement_idr,
      delta: prices.cement_delta_idr,
      java: prices.java_cement_idr,
    },
  ];
  document.getElementById("market-price-grid").innerHTML = priceItems
    .map((item) => {
      const cls = item.delta < 0 ? "delta-good" : item.delta > 0 ? "delta-bad" : "delta-neutral";
      const sign = item.delta > 0 ? "+" : "";
      const deltaStr = item.delta === 0 ? "no change" : `${sign}${fmt(item.delta)}`;
      return `<div class="price-sim-card">
        <span class="price-sim-name">${item.name}</span>
        <strong class="price-sim-val">${fmtCurrency(item.sim || 0)}</strong>
        <span class="price-sim-delta ${cls}">${deltaStr}</span>
      </div>`;
    })
    .join("");

  // 3b. Savings vs buying the same goods at the destination market
  const sv = sim.savings || {};
  const savEl = document.getElementById("savings-box");
  if (!(sim.path_choices || []).length) {
    savEl.innerHTML = `<p class="muted small">No goods delivered, so no savings.</p>`;
  } else {
    const good = sv.monthly_saving_million_idr >= 0;
    const ratio = sv.cost_million_idr > 0 ? sv.monthly_saving_million_idr / sv.cost_million_idr : 0;
    const mix = sv.cargo_mix || {};
    savEl.innerHTML = `
      <div class="sav-grid">
        <div class="sav-stat"><span class="kpi-label">Saved per month</span>
          <strong class="${good ? "delta-good" : "delta-bad"}">${rpM(sv.monthly_saving_million_idr)}</strong></div>
        <div class="sav-stat"><span class="kpi-label">vs local prices</span>
          <strong class="${good ? "delta-good" : "delta-bad"}">${sv.saving_pct}%</strong></div>
        <div class="sav-stat"><span class="kpi-label">Saved per ton</span>
          <strong>${rpM(sv.per_ton_saving_idr / 1e6)}</strong></div>
      </div>
      <p class="muted small sav-note">Goods worth ${rpM(sv.local_value_million_idr)} at destination prices.
        Each Rp 1 spent on shipping saves about Rp ${ratio.toFixed(1)}.
        Cargo mix by weight: rice ${Math.round((mix.rice || 0) * 100)}%, cement ${Math.round((mix.cement || 0) * 100)}%, cooking oil ${Math.round((mix.oil || 0) * 100)}%.</p>`;
  }

  // 5. Routes taken: capacity, fuel and shipper costs (freight + export + import)
  const pathsList = document.getElementById("paths-list");
  const pathChoices = sim.path_choices || [];
  const rc = sim.route_costs || {};
  const costRows = (c) => `
    <table class="cost-table">
      <tr><td>Shipping (freight)</td><td>Rp ${fmt(c.freight_million_idr)} M</td></tr>
      <tr><td>Export (loading at origin)</td><td>Rp ${fmt(c.export_million_idr)} M</td></tr>
      <tr><td>Import (unloading at destination)</td><td>Rp ${fmt(c.import_million_idr)} M</td></tr>
      <tr class="cost-sum"><td>Total</td><td>Rp ${fmt(c.total_million_idr)} M</td></tr>
    </table>`;

  const LABEL = { rice: "Rice /kg", oil: "Cooking oil /L", cement: "Cement /bag" };
  const savingRows = (sv) => {
    if (!sv) return "";
    const rows = ["rice", "oil", "cement"]
      .map((k) => {
        const it = sv.items[k];
        const cls = it.saving_idr_per_unit >= 0 ? "delta-good" : "delta-bad";
        return `<tr><td>${LABEL[k]}</td><td>Rp ${fmt(it.landed_price_idr)}</td><td>Rp ${fmt(it.local_price_idr)}</td>
          <td class="${cls}">${it.saving_pct > 0 ? "-" : "+"}${Math.abs(it.saving_pct)}%</td></tr>`;
      })
      .join("");
    const cls = sv.monthly_saving_million_idr >= 0 ? "delta-good" : "delta-bad";
    return `<table class="cost-table sav-table">
        <tr class="sav-head"><td>Shipped in vs bought locally</td><td>Shipped</td><td>Local</td><td>Diff</td></tr>
        ${rows}
        <tr class="cost-sum"><td colspan="3">Saved per month</td><td class="${cls}">${rpM(sv.monthly_saving_million_idr)}</td></tr>
      </table>`;
  };

  document.getElementById("cost-total").innerHTML = pathChoices.length
    ? `<div class="cost-total-head">
         <span>All routes, per month</span>
         <strong>${rpM(rc.total_million_idr || 0)}</strong>
       </div>
       <span class="muted small">Rp ${fmt(rc.total_idr_per_ton || 0)} per ton delivered</span>
       ${costRows(rc)}`
    : "";

  pathsList.innerHTML = pathChoices.length
    ? pathChoices
        .map((p) => {
          const c = p.costs || {};
          return `<div class="stack-item ${p.is_best_route ? "best-route" : "path"}">
              <strong>${p.route_label}</strong>${p.is_best_route ? ` <span class="muted small">· best route</span>` : ""}<br />
              <span class="small">${fmt(p.capacity_ton)} t (${fmt(c.teus || 0)} TEU) · ${fmt(Math.round(p.distance_nm))} nm · ${fmt(Math.round(p.fuel_liters / 1000))} kL fuel</span>
              ${costRows(c)}
              <span class="muted small">Rp ${fmt(c.total_idr_per_ton || 0)} per ton</span>
              ${savingRows(p.savings)}
            </div>`;
        })
        .join("")
    : `<div class="stack-item">No route available${disabledPort ? ` (${disabledPort} closed)` : ""}.</div>`;

  const a = rc.assumptions;
  document.getElementById("cost-note").textContent = a
    ? `Freight at the Tol Laut base tariff of Rp ${fmt(a.freight_idr_per_teu_nm)} per TEU per nautical mile (PM 7/2017). ` +
      `Export and import at Rp ${fmt(a.handling_idr_per_teu)} per full 20' container (Pelindo domestic handling, 2022). ` +
      `${a.tons_per_teu} t per TEU. Transhipment handling is not included.`
    : "";

  // 6. Min-cut bottlenecks
  const cutList = document.getElementById("min-cut-list");
  cutList.innerHTML = data.min_cut_items.length
    ? data.min_cut_items
        .map((m) => {
          const isPort = m.kind === "PORT_BOTTLENECK";
          const tag = isPort ? `<span class="tag port">Port</span>` : `<span class="tag route">Route</span>`;
          return `<div class="stack-item cut">
            ${tag}<strong>${isPort && state.portMap[m.source_id] ? portName(state.portMap[m.source_id]) : m.label}</strong><br />
            <span class="muted small">Saturated at ${fmt(m.capacity_ton_month)} t/mo · +500 t gives <strong class="delta-good">+${fmt(m.marginal_gain_per_500t)} t/mo</strong></span>
          </div>`;
        })
        .join("")
    : `<div class="stack-item">No active bottlenecks.</div>`;

  // 7. Edge flow table
  const tbody = document.querySelector("#edge-flow-table tbody");
  const activeEdges = data.edge_flows.filter((e) => e.flow_ton > 0);
  tbody.innerHTML = activeEdges
    .map(
      (e) =>
        `<tr>
          <td>${e.source_id}→${e.target_id}${e.is_min_cut ? " (cut)" : ""}</td>
          <td>${fmt(e.flow_ton)}</td>
          <td>${fmt(e.capacity_ton)}</td>
          <td>${e.utilization_pct}%</td>
        </tr>`
    )
    .join("");
}

function getRouteCoords(p1, p2) {
  const a = p1.port_id;
  const b = p2.port_id;
  if (a && b && state.seaRoutes) {
    if (a < b && state.seaRoutes[`${a}|${b}`]) {
      return state.seaRoutes[`${a}|${b}`];
    }
    if (b < a && state.seaRoutes[`${b}|${a}`]) {
      return state.seaRoutes[`${b}|${a}`].slice().reverse();
    }
  }
  if (window.SeaLaneRouter && typeof window.SeaLaneRouter.getSeaRouteCoords === "function") {
    return window.SeaLaneRouter.getSeaRouteCoords(p1, p2);
  }
  return [
    [p1.lat, p1.lon],
    [p2.lat, p2.lon],
  ];
}

function renderFlowMap(data, disabledPort) {
  state.edgeLayer.clearLayers();
  state.portLayer.clearLayers();

  const activeEdgeMap = {};
  data.edge_flows.forEach((e) => {
    activeEdgeMap[`${e.source_id}->${e.target_id}`] = e;
  });

  // Identify edges belonging to the Best Route
  const bestRouteEdges = new Set();
  const pathChoices = (data.simulation && data.simulation.path_choices) || [];
  const bestPath = pathChoices.find((p) => p.is_best_route);
  if (bestPath && bestPath.ports) {
    for (let i = 0; i < bestPath.ports.length - 1; i++) {
      bestRouteEdges.add(`${bestPath.ports[i]}->${bestPath.ports[i + 1]}`);
    }
  }

  const cutPorts = new Set(
    data.min_cut_items.filter((m) => m.kind === "PORT_BOTTLENECK").map((m) => m.source_id)
  );

  // Draw base inactive corridors first, then active edges on top
  state.legs.forEach((leg) => {
    const p1 = state.portMap[leg.source_id];
    const p2 = state.portMap[leg.target_id];
    if (!p1 || !p2) return;
    const key = `${leg.source_id}->${leg.target_id}`;
    const ef = activeEdgeMap[key];
    if (ef && ef.flow_ton > 0) return;

    L.polyline(
      getRouteCoords(p1, p2),
      {
        color: "#94a3b8",
        weight: 1.4,
        opacity: 0.35,
      }
    ).addTo(state.edgeLayer);
  });

  data.edge_flows.forEach((ef) => {
    if (ef.flow_ton <= 0) return;
    const p1 = state.portMap[ef.source_id];
    const p2 = state.portMap[ef.target_id];
    if (!p1 || !p2) return;

    const key = `${ef.source_id}->${ef.target_id}`;
    const isBest = bestRouteEdges.has(key);
    let color = "#0284c7";
    let dashArray = null;
    if (ef.is_min_cut) {
      color = "#e11d48";
      dashArray = "7 5";
    } else if (isBest) {
      color = "#10b981";
    }

    const weight = Math.max(3, Math.min(7.5, 2.5 + (ef.flow_ton / 2000) * 3));
    const line = L.polyline(
      getRouteCoords(p1, p2),
      {
        color,
        weight,
        opacity: 0.9,
        dashArray,
      }
    ).addTo(state.edgeLayer);

    line.bindTooltip(
      `<strong>${ef.source_id} → ${ef.target_id}</strong><br/>Flow: ${fmt(ef.flow_ton)} / ${fmt(ef.capacity_ton)} t/mo (${ef.utilization_pct}%)<br/>Trayek: ${ef.trayek_codes.join(", ")}`,
      { sticky: true }
    );
  });

  let reopenMarker = null;
  // Draw Ports
  state.ports.forEach((p) => {
    const isSrc = state.sources.has(p.port_id);
    const isDst = state.targets.has(p.port_id);
    const isCut = cutPorts.has(p.port_id);
    const isClosed = disabledPort === p.port_id;

    let fillColor = p.is_hub ? "#059669" : "#d97706";
    let borderColor = "#ffffff";
    let radius = p.is_hub ? 8 : 6;

    if (isSrc) {
      fillColor = "#10b981";
      radius = 9;
    }
    if (isDst) {
      fillColor = "#f59e0b";
      radius = 8.5;
    }
    if (isCut) {
      borderColor = "#e11d48";
      radius = 9.5;
    }
    if (isClosed) {
      fillColor = "#64748b";
      borderColor = "#e11d48";
    }

    const marker = L.circleMarker([p.lat, p.lon], {
      radius,
      fillColor,
      color: borderColor,
      weight: isCut || isClosed ? 3 : 2,
      opacity: 1,
      fillOpacity: 0.92,
    }).addTo(state.portLayer);

    marker.bindTooltip(`${p.port_id} · ${p.city}`, { direction: "top", offset: [0, -6] });

    const popupHtml = `
      <div class="osm-popup">
        <h4>${p.port_id} — ${portName(p)}</h4>
        <p>${p.city}, ${p.province} (${roleLabel(p)})${isClosed ? " · <strong>Closed</strong>" : ""}</p>
        <p><strong>Berth capacity:</strong> ${fmt(p.port_capacity_ton_month)} t/mo</p>
        <p><strong>Market prices:</strong> Rice ${fmtCurrency(p.rice_price_idr)}/kg · Cement ${fmtCurrency(p.cement_price_idr)}/bag</p>
        <p class="popup-state">${isSrc ? "Selected as origin" : isDst ? "Selected as destination" : "Not selected"}</p>
        <div class="osm-popup-actions">
          ${
            p.is_hub
              ? `<button class="osm-popup-btn ${isSrc ? "on" : ""}" onclick="window._setPortRole('src','${p.port_id}')">${isSrc ? "Remove origin" : "Add as origin"}</button>`
              : ""
          }
          <button class="osm-popup-btn ${isDst ? "on" : ""}" onclick="window._setPortRole('dst','${p.port_id}')">${isDst ? "Remove destination" : "Add as destination"}</button>
          ${
            isClosed
              ? `<button class="osm-popup-btn" onclick="window._setPortRole('open','${p.port_id}')">Open port</button>`
              : `<button class="osm-popup-btn" onclick="window._setPortRole('close','${p.port_id}')">Close port</button>`
          }
        </div>
      </div>
    `;
    marker.bindPopup(popupHtml);
    if (state.reopenPid === p.port_id) reopenMarker = marker;
  });
  // Keep the popup of the port the user just acted on open after the redraw.
  if (reopenMarker) reopenMarker.openPopup();
  state.reopenPid = null;
}

function roleLabel(p) {
  if (p.role === "hub_3t") return "Hub in a 3T area";
  return p.is_hub ? "Hub" : "3T";
}

// Map popup buttons use the same rules as the chips on the left.
window._setPortRole = function (role, pid) {
  if (role === "src") toggleSource(pid);
  else if (role === "dst") toggleTarget(pid);
  else if (role === "close") state.closedPort = pid;
  else if (role === "open" && state.closedPort === pid) state.closedPort = "";
  onSelectionChanged(pid);
};

function buildDataTab() {
  const s = state.summary;
  document.getElementById("dataset-meta-list").innerHTML = `
    <li><strong>Ports:</strong> ${s.num_ports} (${s.num_hub_ports} origin hubs, ${s.num_3t_ports} in 3T areas; Biak, Merauke and Timika are both)</li>
    <li><strong>Tol Laut routes (trayek, 2025):</strong> ${s.num_trayek_routes}</li>
    <li><strong>Model connectors (not official routes):</strong> ${s.num_model_connectors || 0}</li>
    <li><strong>Directed route segments:</strong> ${s.num_directed_segments} (${s.num_unique_directed_legs} unique)</li>
    <li><strong>Coordinates:</strong> OpenStreetMap Nominatim</li>
    <li><strong>Prices:</strong> benchmark estimates; many ports share their province's figures, so they show the same gap.</li>
    <li><strong>Saving if shipped in:</strong> cheapest hub by sea distance, with Tol Laut freight plus export and import handling, on a 50/40/10 rice/cement/oil mix.</li>
  `;
  bindExplorerEvents();
}

// ---------------------------------------------------------------- Port explorer
const GAP_STEPS = [
  { max: 0, color: "#e5e7eb", label: "≤ 0%" },
  { max: 15, color: "#fde68a", label: "0–15%" },
  { max: 30, color: "#fbbf24", label: "15–30%" },
  { max: 50, color: "#f97316", label: "30–50%" },
  { max: 75, color: "#dc2626", label: "50–75%" },
  { max: Infinity, color: "#7f1d1d", label: "> 75%" },
];
const COMMODITY_LABEL = { avg: "average", rice: "rice", oil: "cooking oil", cement: "cement" };

function gapColor(g) {
  return (GAP_STEPS.find((s) => g <= s.max) || GAP_STEPS[GAP_STEPS.length - 1]).color;
}

function fmtPct(v) {
  return `${v > 0 ? "+" : ""}${v}%`;
}

async function showExplorer() {
  if (!state.explorer) {
    const res = await fetch("/api/explorer");
    state.explorer = await res.json();
    state.exCommodity = "avg";
    state.exSort = { key: "gap", dir: -1 };
    // Start on the port with the largest average price gap
    state.exSelected = state.explorer.ports.slice().sort((a, b) => b.gap_pct.avg - a.gap_pct.avg)[0].port_id;
  }
  if (state.mode !== "data") return;
  renderExplorerLegend();
  renderExplorerMap();
  renderExplorerTable();
  renderPortDetail();
}

function exRow(pid) {
  return state.explorer.ports.find((p) => p.port_id === pid);
}

function renderExplorerLegend() {
  document.getElementById("ex-legend").innerHTML = GAP_STEPS.map(
    (s) => `<span class="ex-leg-item"><i style="background:${s.color}"></i>${s.label}</span>`
  ).join("");
}

function renderExplorerMap() {
  state.edgeLayer.clearLayers();
  state.portLayer.clearLayers();
  const k = state.exCommodity;
  state.explorer.ports.forEach((p) => {
    const sel = p.port_id === state.exSelected;
    const m = L.circleMarker([p.lat, p.lon], {
      radius: sel ? 11 : p.is_hub ? 8 : 7,
      fillColor: gapColor(p.gap_pct[k]),
      color: sel ? "#0f172a" : p.is_hub ? "#059669" : "#ffffff",
      weight: sel ? 3 : 2,
      fillOpacity: 0.95,
    }).addTo(state.portLayer);
    m.bindTooltip(`${p.port_id} · ${p.city} · ${fmtPct(p.gap_pct[k])}`, { direction: "top", offset: [0, -6] });
    m.on("click", () => selectExplorerPort(p.port_id));
    if (sel) m.bringToFront();
  });
}

function sortValue(p, key) {
  const k = state.exCommodity;
  if (key === "port") return p.city;
  if (key === "gap") return p.gap_pct[k];
  if (key === "saving") return p.best_supply ? p.best_supply.saving_pct : -Infinity;
  if (key === "supply") return p.max_supply_ton_month;
  if (key === "trayek") return p.trayek.length;
  return 0;
}

function renderExplorerTable() {
  const { key, dir } = state.exSort;
  const k = state.exCommodity;
  const rows = state.explorer.ports.slice().sort((a, b) => {
    const va = sortValue(a, key);
    const vb = sortValue(b, key);
    return (typeof va === "string" ? va.localeCompare(vb) : va - vb) * dir;
  });

  document.querySelectorAll("#explorer-table th").forEach((th) => {
    th.classList.toggle("sorted", th.dataset.sort === key);
    th.dataset.dir = th.dataset.sort === key ? (dir > 0 ? "asc" : "desc") : "";
  });
  document.querySelector('#explorer-table th[data-sort="gap"]').textContent = `Price gap (${COMMODITY_LABEL[k]})`;

  document.querySelector("#explorer-table tbody").innerHTML = rows
    .map((p) => {
      const b = p.best_supply;
      const sav = b ? `<span class="${b.saving_pct >= 0 ? "delta-good" : "delta-bad"}">${fmtPct(b.saving_pct)}</span>` : "—";
      const served = p.trayek.length
        ? p.trayek.join(", ")
        : p.connector_only
        ? `<span class="muted">model connector only</span>`
        : `<span class="muted">none</span>`;
      return `<tr data-pid="${p.port_id}" class="${p.port_id === state.exSelected ? "selected" : ""}">
          <td><i class="ex-dot" style="background:${gapColor(p.gap_pct[k])}"></i><strong>${p.port_id}</strong> ${p.city}</td>
          <td class="num">${fmtPct(p.gap_pct[k])}</td>
          <td class="num">${sav}</td>
          <td class="num">${fmt(p.max_supply_ton_month)} t</td>
          <td class="served">${served}</td>
        </tr>`;
    })
    .join("");
}

function renderPortDetail() {
  const p = exRow(state.exSelected);
  const base = exRow(state.explorer.base_port);
  const b = p.best_supply;
  const LABELS = { rice: ["Rice", "/kg"], oil: ["Cooking oil", "/L"], cement: ["Cement", "/bag"] };
  const FIELD = { rice: "rice_price_idr", oil: "oil_price_idr", cement: "cement_price_idr" };

  const priceRows = ["rice", "oil", "cement"]
    .map((c) => {
      const g = p.gap_pct[c];
      return `<tr><td>${LABELS[c][0]} ${LABELS[c][1]}</td><td>${fmtCurrency(p[FIELD[c]])}</td>
        <td>${fmtCurrency(base[FIELD[c]])}</td><td class="${g > 0 ? "delta-bad" : ""}">${fmtPct(g)}</td></tr>`;
    })
    .join("");

  let supplyHtml = `<p class="muted small">No hub can reach this port in the model.</p>`;
  if (b) {
    const hub = state.portMap[b.hub_id];
    const landed = ["rice", "oil", "cement"]
      .map((c) => {
        const it = b.items[c];
        const cls = it.saving_idr_per_unit >= 0 ? "delta-good" : "delta-bad";
        return `<tr><td>${LABELS[c][0]}</td><td>${fmtCurrency(it.landed_price_idr)}</td><td>${fmtCurrency(it.local_price_idr)}</td>
          <td class="${cls}">${fmtPct(-it.saving_pct)}</td></tr>`;
      })
      .join("");
    supplyHtml = `
      <p class="small">Cheapest from <strong>${hub.city}</strong> (${b.hub_id}), ${fmt(b.distance_nm)} nm via ${b.path.join(" → ")}.
        Shipping, export and import cost <strong>${fmtCurrency(b.cost_idr_per_ton)}</strong> per ton.</p>
      <table class="cost-table sav-table">
        <tr class="sav-head"><td></td><td>Shipped in</td><td>Local</td><td>Diff</td></tr>
        ${landed}
        <tr class="cost-sum"><td colspan="3">Saving on the cargo mix</td>
          <td class="${b.saving_pct >= 0 ? "delta-good" : "delta-bad"}">${fmtPct(b.saving_pct)}</td></tr>
      </table>`;
  }

  const served = p.trayek.length
    ? p.trayek.join(", ")
    : p.connector_only
    ? "Only through model connectors (no official 2025 Tol Laut route)"
    : "None";

  document.getElementById("port-detail").innerHTML = `
    <div class="explain-box">
      <h3>${p.port_id} — ${portName(p)}</h3>
      <p class="muted small">${p.city}, ${p.province} · ${roleLabel(p)}</p>
      <div class="sav-grid mt-8">
        <div class="sav-stat"><span class="kpi-label">Avg price gap</span>
          <strong class="${p.gap_pct.avg > 0 ? "delta-bad" : ""}">${fmtPct(p.gap_pct.avg)}</strong></div>
        <div class="sav-stat"><span class="kpi-label">Max supply</span>
          <strong>${fmt(p.max_supply_ton_month)} t/mo</strong></div>
        <div class="sav-stat"><span class="kpi-label">Berth</span>
          <strong>${fmt(p.port_capacity_ton_month)} t/mo</strong></div>
      </div>
    </div>
    <div class="explain-box">
      <h3>Prices vs Surabaya</h3>
      <table class="cost-table sav-table">
        <tr class="sav-head"><td></td><td>Here</td><td>Surabaya</td><td>Gap</td></tr>
        ${priceRows}
      </table>
    </div>
    <div class="explain-box">
      <h3>Shipping it in</h3>
      ${supplyHtml}
    </div>
    <div class="explain-box">
      <h3>Served by</h3>
      <p class="small">${served}</p>
    </div>
    ${
      b && p.port_id !== b.hub_id
        ? `<button id="btn-simulate-port" class="primary-btn full-btn" type="button">Simulate shipping here from ${state.portMap[b.hub_id].city}</button>`
        : ""
    }`;

  const btn = document.getElementById("btn-simulate-port");
  if (btn) btn.addEventListener("click", () => simulatePort(p.port_id, b.hub_id));
}

function selectExplorerPort(pid) {
  state.exSelected = pid;
  renderExplorerMap();
  renderExplorerTable();
  renderPortDetail();
  const row = document.querySelector(`#explorer-table tr[data-pid="${pid}"]`);
  if (row) row.scrollIntoView({ block: "nearest" });
}

// Hand the port over to the Simulation tab: it becomes the destination, its cheapest hub the origin.
function simulatePort(pid, hubId) {
  state.sources = new Set([hubId]);
  state.targets = new Set([pid]);
  state.closedPort = "";
  clearPreset();
  syncChips();
  document.querySelector('.tab-btn[data-mode="flow"]').click();
}

function bindExplorerEvents() {
  document.getElementById("ex-commodity").addEventListener("click", (e) => {
    const k = e.target.dataset.k;
    if (!k) return;
    state.exCommodity = k;
    document.querySelectorAll("#ex-commodity .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.k === k));
    renderExplorerMap();
    renderExplorerTable();
  });
  document.querySelector("#explorer-table thead").addEventListener("click", (e) => {
    const key = e.target.dataset.sort;
    if (!key) return;
    state.exSort = { key, dir: state.exSort.key === key ? -state.exSort.dir : key === "port" ? 1 : -1 };
    renderExplorerTable();
  });
  document.querySelector("#explorer-table tbody").addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-pid]");
    if (tr) selectExplorerPort(tr.dataset.pid);
  });
}

init();
