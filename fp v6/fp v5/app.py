"""Flask web application for the Indonesia Tol Laut Graph Theory Decision Support Dashboard."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.data_loader import load_data_summary, load_network
from src.graph.mst import compute_kruskal_mst, compute_prim_mst
from src.graph.network_flow import compute_max_flow_min_cut

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
NETWORK = load_network()
DATA_SUMMARY = load_data_summary()

# --- Shipper cost model (per route taken) -------------------------------------------
# Freight: official Tol Laut base tariff, Rp 4,543.88 per nautical mile per TEU
#   (Permenhub PM 7 Tahun 2017, https://peraturan.bpk.go.id/Download/260436/PM_7_Tahun_2017.pdf).
# Export / import: Pelindo domestic container handling, Rp 750,000 per full 20' box (FCL),
#   effective Sep 2022 (Bisnis.com, 21 Sep 2022). Charged once when the cargo is loaded at the
#   origin hub ("export") and once when it is unloaded at the destination ("import").
# Transhipment handling at intermediate ports is not charged in this model.
TONS_PER_TEU = 14.0
FREIGHT_IDR_PER_TEU_NM = 4543.88
HANDLING_IDR_PER_TEU = 750_000


def _route_costs(flow_ton: float, distance_nm: float) -> dict:
    teus = flow_ton / TONS_PER_TEU
    freight = teus * distance_nm * FREIGHT_IDR_PER_TEU_NM
    export = teus * HANDLING_IDR_PER_TEU
    imp = teus * HANDLING_IDR_PER_TEU
    total = freight + export + imp
    return {
        "teus": round(teus, 1),
        "freight_million_idr": round(freight / 1e6, 1),
        "export_million_idr": round(export / 1e6, 1),
        "import_million_idr": round(imp / 1e6, 1),
        "total_million_idr": round(total / 1e6, 1),
        "total_idr_per_ton": round(total / flow_ton) if flow_ton > 0 else 0,
    }


# --- Savings vs buying at the destination -------------------------------------------
# Landed cost = origin-hub market price + (freight + export + import) per unit.
# Saving = destination market price - landed cost.
# Units per ton: rice 1,000 kg; cement 20 bags of 50 kg; cooking oil ~1,111 L (density ~0.9 kg/L).
# Cargo mix by weight is a model assumption used only for the monthly total.
UNITS_PER_TON = {"rice": 1000.0, "oil": 1000.0 / 0.9, "cement": 20.0}
CARGO_MIX = {"rice": 0.5, "cement": 0.4, "oil": 0.1}
PRICE_FIELD = {"rice": "rice_price_idr", "oil": "oil_price_idr", "cement": "cement_price_idr"}


def _route_savings(origin_id: str, dest_id: str, flow_ton: float, cost_idr_per_ton: float) -> dict:
    o, d = NETWORK.ports[origin_id], NETWORK.ports[dest_id]
    items = {}
    saved_total = 0.0
    local_value = 0.0
    for k, upt in UNITS_PER_TON.items():
        origin_p = float(getattr(o, PRICE_FIELD[k]))
        local_p = float(getattr(d, PRICE_FIELD[k]))
        landed = origin_p + cost_idr_per_ton / upt
        saving = local_p - landed
        items[k] = {
            "origin_price_idr": round(origin_p),
            "landed_price_idr": round(landed),
            "local_price_idr": round(local_p),
            "saving_idr_per_unit": round(saving),
            "saving_pct": round(saving / local_p * 100, 1) if local_p else 0.0,
        }
        units = flow_ton * CARGO_MIX[k] * upt
        saved_total += units * saving
        local_value += units * local_p
    return {
        "origin_id": origin_id,
        "dest_id": dest_id,
        "items": items,
        "monthly_saving_million_idr": round(saved_total / 1e6, 1),
        "local_value_million_idr": round(local_value / 1e6, 1),
        "saving_pct": round(saved_total / local_value * 100, 1) if local_value else 0.0,
    }


SEA_ROUTES_PATH = ROOT / "data" / "processed" / "sea_routes.json"
SEA_ROUTES: Dict[str, List[List[float]]] = {}
if SEA_ROUTES_PATH.exists():
    with SEA_ROUTES_PATH.open("r", encoding="utf-8") as _f:
        SEA_ROUTES = json.load(_f)


def _serialize_port(pid: str) -> dict:
    p = NETWORK.ports[pid]
    return {
        "port_id": p.port_id,
        "name": p.name,
        "city": p.city,
        "province": p.province,
        "role": p.role,
        "is_hub": p.is_hub,
        "is_3t": p.is_3t,
        "lat": p.lat,
        "lon": p.lon,
        "port_capacity_ton_month": p.port_capacity_ton_month,
        "bps_annual_ton_approx": p.bps_annual_ton_approx,
        "berth_class": p.berth_class,
        "rice_price_idr": p.rice_price_idr,
        "oil_price_idr": p.oil_price_idr,
        "cement_price_idr": p.cement_price_idr,
        "osm_id": p.osm_id,
    }


@app.route("/")
def index():
    return render_template("index.html")


def _leg_lookup() -> Dict[Tuple[str, str], dict]:
    legs_map: Dict[Tuple[str, str], dict] = {}
    for seg in NETWORK.segments:
        key = (seg.source_id, seg.target_id)
        if key not in legs_map:
            legs_map[key] = {
                "source_id": seg.source_id,
                "target_id": seg.target_id,
                "capacity_ton_month": 0,
                "distance_km": seg.distance_km,
                "distance_nm": seg.distance_nm,
                "estimated_cost_million_idr": seg.estimated_cost_million_idr,
                "trayek_codes": [],
            }
        legs_map[key]["capacity_ton_month"] += seg.capacity_ton_month
        if seg.trayek_code not in legs_map[key]["trayek_codes"]:
            legs_map[key]["trayek_codes"].append(seg.trayek_code)
    return legs_map


def _compute_simulation_insights(
    res,
    baseline_res,
    sources: List[str],
    targets: List[str],
    disabled_ports: Set[str],
    disabled_legs: Set[Tuple[str, str]],
    port_overrides: Dict[str, int],
    leg_multipliers: Dict[Tuple[str, str], float],
) -> dict:
    """Compute fuel (BBM), best-route choice, market price impact, and game outcome score."""
    legs_map = _leg_lookup()

    # 1. Fuel (BBM) & Distance calculation for active edge flows
    total_fuel_liters = 0
    total_distance_nm = 0.0
    for ef in res.edge_flows:
        if ef.flow_ton <= 0:
            continue
        leg = legs_map.get((ef.source_id, ef.target_id))
        if not leg:
            continue
        dist_nm = float(leg["distance_nm"])
        total_distance_nm += dist_nm
        # ~0.025 liter marine fuel (HSD/Biosolar) per ton-nautical-mile
        total_fuel_liters += round(ef.flow_ton * dist_nm * 0.025)

    fuel_cost_million_idr = round(total_fuel_liters * 6800 / 1_000_000, 1)
    fuel_per_ton_liters = round(total_fuel_liters / max(1, res.max_flow_ton_month), 1) if res.max_flow_ton_month > 0 else 0.0

    # 2. Evaluate each Augmenting Path (Route Choice) for Best Route recommendation
    path_choices = []
    for idx, p in enumerate(res.augmenting_paths):
        path_nm = 0.0
        path_km = 0.0
        for i in range(len(p.ports) - 1):
            leg = legs_map.get((p.ports[i], p.ports[i + 1]))
            if leg:
                path_nm += float(leg["distance_nm"])
                path_km += float(leg["distance_km"])
        p_fuel = round(p.flow_ton * path_nm * 0.025)
        p_fuel_cost = round(p_fuel * 6800 / 1_000_000, 1)
        efficiency = round(p.flow_ton / max(1.0, p_fuel / 1000.0), 1) if p_fuel > 0 else 0.0
        costs = _route_costs(p.flow_ton, path_nm)
        savings = _route_savings(p.ports[0], p.ports[-1], p.flow_ton, costs["total_idr_per_ton"])
        path_choices.append(
            {
                "index": idx,
                "ports": p.ports,
                "route_label": " → ".join(p.ports),
                "trayek_hint": p.trayek_hint,
                "capacity_ton": p.flow_ton,
                "distance_nm": round(path_nm, 1),
                "distance_km": round(path_km, 1),
                "fuel_liters": p_fuel,
                "fuel_cost_million_idr": p_fuel_cost,
                "efficiency_ton_per_kl": efficiency,
                "costs": costs,
                "savings": savings,
                "is_best_route": False,
            }
        )

    if path_choices:
        # Best choice balances high delivered capacity and fuel efficiency
        best_idx = max(
            range(len(path_choices)),
            key=lambda i: (path_choices[i]["capacity_ton"] * 0.7 + path_choices[i]["efficiency_ton_per_kl"] * 12.0),
        )
        path_choices[best_idx]["is_best_route"] = True

    # 3. Market Price Impact Simulation (Beras, Minyakita, Semen)
    ref_port = NETWORK.ports.get("TPR") or next(iter(NETWORK.ports.values()))
    valid_targets = [NETWORK.ports[t] for t in targets if t in NETWORK.ports]
    if not valid_targets:
        valid_targets = [ref_port]

    base_rice = sum(p.rice_price_idr for p in valid_targets) / len(valid_targets)
    base_oil = sum(p.oil_price_idr for p in valid_targets) / len(valid_targets)
    base_cement = sum(p.cement_price_idr for p in valid_targets) / len(valid_targets)

    base_flow = max(1, baseline_res.max_flow_ton_month)
    cur_flow = res.max_flow_ton_month
    supply_ratio = cur_flow / base_flow

    if cur_flow == 0:
        gap_factor = 1.28  # Scarcity spike when supply is completely cut off
    elif supply_ratio >= 1.0:
        # Every +10% flow reduces price disparity vs Java by ~8%, capped at 72% gap reduction
        reduction = min(0.72, (supply_ratio - 1.0) * 0.80)
        gap_factor = 1.0 - reduction
    else:
        # Partial disruption increases disparity
        gap_factor = 1.0 + (1.0 - supply_ratio) * 0.35

    sim_rice = round(ref_port.rice_price_idr + (base_rice - ref_port.rice_price_idr) * gap_factor)
    sim_oil = round(ref_port.oil_price_idr + (base_oil - ref_port.oil_price_idr) * gap_factor)
    sim_cement = round(ref_port.cement_price_idr + (base_cement - ref_port.cement_price_idr) * gap_factor)

    price_relief_pct = round((1.0 - gap_factor) * 100.0, 1)

    # 5. Game Outcome Score & Grade
    if cur_flow == 0:
        score = 15
        grade = "D"
        verdict = "Supply crisis: every route to the destination is cut and market prices spike."
    else:
        raw_score = 60.0 + min(28.0, (supply_ratio - 1.0) * 55.0) + min(12.0, max(0.0, 20.0 - fuel_per_ton_liters * 0.25))
        if supply_ratio < 1.0:
            raw_score = max(25.0, 60.0 * supply_ratio)
        score = max(0, min(100, round(raw_score)))
        if score >= 88:
            grade = "S"
            verdict = "Optimal: maximum supply with good fuel efficiency; 3T prices fall significantly."
        elif score >= 75:
            grade = "A"
            verdict = "Very good: distribution capacity is up and the price gap is narrowing."
        elif score >= 58:
            grade = "B"
            verdict = "Stable (baseline). Min-cut bottlenecks can still be upgraded."
        else:
            grade = "C"
            verdict = "Limited: route/port disruption is cutting supply and pushing prices up."

    cost_totals = {
        k: round(sum(pc["costs"][k] for pc in path_choices), 1)
        for k in ("freight_million_idr", "export_million_idr", "import_million_idr", "total_million_idr")
    }
    delivered = sum(pc["capacity_ton"] for pc in path_choices)
    cost_totals["total_idr_per_ton"] = (
        round(cost_totals["total_million_idr"] * 1e6 / delivered) if delivered > 0 else 0
    )
    cost_totals["assumptions"] = {
        "tons_per_teu": TONS_PER_TEU,
        "freight_idr_per_teu_nm": FREIGHT_IDR_PER_TEU_NM,
        "handling_idr_per_teu": HANDLING_IDR_PER_TEU,
    }

    sav_total = round(sum(pc["savings"]["monthly_saving_million_idr"] for pc in path_choices), 1)
    sav_value = sum(pc["savings"]["local_value_million_idr"] for pc in path_choices)
    savings_totals = {
        "monthly_saving_million_idr": sav_total,
        "local_value_million_idr": round(sav_value, 1),
        "saving_pct": round(sav_total / sav_value * 100, 1) if sav_value else 0.0,
        "per_ton_saving_idr": round(sav_total * 1e6 / delivered) if delivered > 0 else 0,
        "cost_million_idr": cost_totals["total_million_idr"],
        "cargo_mix": CARGO_MIX,
    }

    return {
        "route_costs": cost_totals,
        "savings": savings_totals,
        "fuel_liters": total_fuel_liters,
        "fuel_cost_million_idr": fuel_cost_million_idr,
        "fuel_per_ton_liters": fuel_per_ton_liters,
        "total_distance_nm": round(total_distance_nm, 1),
        "path_choices": path_choices,
        "market_prices": {
            "java_rice_idr": round(ref_port.rice_price_idr),
            "java_oil_idr": round(ref_port.oil_price_idr),
            "java_cement_idr": round(ref_port.cement_price_idr),
            "baseline_rice_idr": round(base_rice),
            "sim_rice_idr": sim_rice,
            "rice_delta_idr": sim_rice - round(base_rice),
            "baseline_oil_idr": round(base_oil),
            "sim_oil_idr": sim_oil,
            "oil_delta_idr": sim_oil - round(base_oil),
            "baseline_cement_idr": round(base_cement),
            "sim_cement_idr": sim_cement,
            "cement_delta_idr": sim_cement - round(base_cement),
            "price_relief_pct": price_relief_pct,
        },
        "game_outcome": {
            "score": score,
            "grade": grade,
            "verdict": verdict,
            "supply_ratio_pct": round(supply_ratio * 100, 1),
        },
    }


@app.route("/api/network", methods=["GET"])
def api_network():
    ports = [_serialize_port(pid) for pid in sorted(NETWORK.ports)]
    legs_map = _leg_lookup()

    return jsonify(
        {
            "summary": DATA_SUMMARY,
            "ports": ports,
            "legs": list(legs_map.values()),
            "segments_count": len(NETWORK.segments),
            "sea_routes": SEA_ROUTES,
        }
    )


@app.route("/api/flow", methods=["POST"])
def api_flow():
    payload = request.get_json(silent=True) or {}
    sources: List[str] = payload.get("sources") or ["TPR"]
    targets: List[str] = payload.get("targets") or ["MRK"]
    disabled_ports: Set[str] = set(payload.get("disabled_ports") or [])

    disabled_legs: Set[Tuple[str, str]] = set()
    for item in payload.get("disabled_legs") or []:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            disabled_legs.add((str(item[0]), str(item[1])))

    port_overrides: Dict[str, int] = {}
    for pid, val in (payload.get("port_capacity_overrides") or {}).items():
        if pid in NETWORK.ports:
            port_overrides[pid] = max(0, int(val))

    leg_multipliers: Dict[Tuple[str, str], float] = {}
    for key_str, mult in (payload.get("leg_multipliers") or {}).items():
        if "->" in key_str:
            u, v = key_str.split("->", 1)
            leg_multipliers[(u.strip(), v.strip())] = max(0.0, float(mult))

    res = compute_max_flow_min_cut(
        NETWORK,
        source_ids=sources,
        target_ids=targets,
        disabled_ports=disabled_ports,
        disabled_legs=disabled_legs,
        port_capacity_overrides=port_overrides,
        leg_capacity_multipliers=leg_multipliers,
        compute_sensitivity=True,
    )

    # Also compute baseline (without overrides/disruptions) when simulator changes are active
    has_sim = bool(disabled_ports or disabled_legs or port_overrides or leg_multipliers)
    baseline_res = res
    if has_sim:
        baseline_res = compute_max_flow_min_cut(
            NETWORK, source_ids=sources, target_ids=targets, compute_sensitivity=False
        )
    baseline_flow = baseline_res.max_flow_ton_month

    sim_insights = _compute_simulation_insights(
        res=res,
        baseline_res=baseline_res,
        sources=sources,
        targets=targets,
        disabled_ports=disabled_ports,
        disabled_legs=disabled_legs,
        port_overrides=port_overrides,
        leg_multipliers=leg_multipliers,
    )

    return jsonify(
        {
            "algorithm": res.algorithm,
            "sources": res.source_ids,
            "targets": res.target_ids,
            "max_flow_ton_month": res.max_flow_ton_month,
            "baseline_max_flow_ton_month": baseline_flow,
            "delta_ton_month": res.max_flow_ton_month - baseline_flow,
            "vertex_count_split": res.vertex_count_split,
            "edge_count_split": res.edge_count_split,
            "reachable_ports": res.reachable_ports,
            "simulation": sim_insights,
            "min_cut_items": [
                {
                    "kind": m.kind,
                    "label": m.label,
                    "source_id": m.source_id,
                    "target_id": m.target_id,
                    "capacity_ton_month": m.capacity_ton_month,
                    "trayek_codes": m.trayek_codes,
                    "marginal_gain_per_500t": m.marginal_gain_per_500t,
                }
                for m in res.min_cut_items
            ],
            "augmenting_paths": [
                {
                    "ports": p.ports,
                    "flow_ton": p.flow_ton,
                    "trayek_hint": p.trayek_hint,
                }
                for p in res.augmenting_paths
            ],
            "edge_flows": [
                {
                    "source_id": e.source_id,
                    "target_id": e.target_id,
                    "flow_ton": e.flow_ton,
                    "capacity_ton": e.capacity_ton,
                    "utilization_pct": e.utilization_pct,
                    "trayek_codes": e.trayek_codes,
                    "is_min_cut": e.is_min_cut,
                }
                for e in res.edge_flows
            ],
            "port_flows": [
                {
                    "port_id": p.port_id,
                    "port_name": p.port_name,
                    "flow_ton": p.flow_ton,
                    "capacity_ton": p.capacity_ton,
                    "utilization_pct": p.utilization_pct,
                    "is_min_cut": p.is_min_cut,
                }
                for p in res.port_flows
            ],
        }
    )


# --- Port explorer ----------------------------------------------------------------
def _shortest_nm_from(src: str) -> Dict[str, Tuple[float, List[str]]]:
    """Dijkstra over the directed route legs, weighted by nautical miles."""
    import heapq

    adj: Dict[str, Dict[str, float]] = {}
    for seg in NETWORK.segments:
        d = adj.setdefault(seg.source_id, {})
        d[seg.target_id] = min(d.get(seg.target_id, float("inf")), seg.distance_nm)
    best: Dict[str, Tuple[float, List[str]]] = {src: (0.0, [src])}
    heap = [(0.0, src, [src])]
    while heap:
        dist, u, path = heapq.heappop(heap)
        if dist > best[u][0]:
            continue
        for v, w in adj.get(u, {}).items():
            nd = dist + w
            if v not in best or nd < best[v][0]:
                best[v] = (nd, path + [v])
                heapq.heappush(heap, (nd, v, path + [v]))
    return best


def _build_explorer() -> dict:
    base = NETWORK.ports["TPR"]  # Java reference market (Surabaya)
    hubs = [pid for pid, p in NETWORK.ports.items() if p.is_hub]
    dist_from = {h: _shortest_nm_from(h) for h in hubs}

    serving: Dict[str, Set[str]] = {}
    connector_only: Dict[str, bool] = {}
    for seg in NETWORK.segments:
        for pid in (seg.source_id, seg.target_id):
            serving.setdefault(pid, set()).add(seg.trayek_code)
    for pid, codes in serving.items():
        connector_only[pid] = all(c.startswith("K-") for c in codes)

    rows = []
    for pid, p in NETWORK.ports.items():
        gaps = {
            k: round((getattr(p, PRICE_FIELD[k]) / getattr(base, PRICE_FIELD[k]) - 1) * 100, 1)
            for k in PRICE_FIELD
        }
        gaps["avg"] = round(sum(gaps[k] for k in PRICE_FIELD) / len(PRICE_FIELD), 1)

        # Cheapest way to ship in: for every other hub that can reach this port,
        # landed price = hub price + freight + export + import; keep the best saving.
        best = None
        for h in hubs:
            if h == pid or pid not in dist_from[h]:
                continue
            nm, path = dist_from[h][pid]
            cost_per_ton = _route_costs(TONS_PER_TEU, nm)["total_idr_per_ton"]
            sav = _route_savings(h, pid, 1.0, cost_per_ton)
            if best is None or sav["saving_pct"] > best["saving_pct"]:
                best = {
                    "hub_id": h,
                    "path": path,
                    "distance_nm": round(nm),
                    "cost_idr_per_ton": cost_per_ton,
                    "saving_pct": sav["saving_pct"],
                    "items": sav["items"],
                }

        other_hubs = [h for h in hubs if h != pid]
        supply = compute_max_flow_min_cut(
            NETWORK, source_ids=other_hubs, target_ids=[pid], compute_sensitivity=False
        ).max_flow_ton_month

        codes = sorted(
            (c for c in serving.get(pid, set()) if not c.startswith("K-")),
            key=lambda c: (c.split("-")[0], int("".join(ch for ch in c.split("-")[1] if ch.isdigit()) or 0), c),
        )
        rows.append(
            {
                **_serialize_port(pid),
                "gap_pct": gaps,
                "trayek": codes,
                "connector_only": connector_only.get(pid, False),
                "max_supply_ton_month": supply,
                "best_supply": best,
            }
        )
    return {"base_port": "TPR", "cargo_mix": CARGO_MIX, "ports": rows}


_EXPLORER_CACHE: Optional[dict] = None


@app.route("/api/explorer", methods=["GET"])
def api_explorer():
    global _EXPLORER_CACHE
    if _EXPLORER_CACHE is None:
        _EXPLORER_CACHE = _build_explorer()
    return jsonify(_EXPLORER_CACHE)


@app.route("/api/mst", methods=["GET"])
def api_mst():
    mode = request.args.get("mode", "all_ports")
    algo = request.args.get("algo", "kruskal")
    if mode not in ("all_ports", "existing_corridors"):
        mode = "all_ports"

    if algo == "prim":
        res = compute_prim_mst(NETWORK, start_port_id="TPR", mode=mode)
    else:
        res = compute_kruskal_mst(NETWORK, mode=mode)

    return jsonify(
        {
            "algorithm": res.algorithm,
            "mode": res.mode,
            "total_distance_km": res.total_distance_km,
            "total_distance_nm": res.total_distance_nm,
            "total_cost_million_idr": res.total_cost_million_idr,
            "connected_components": res.connected_components,
            "existing_unique_distance_km": res.existing_unique_distance_km,
            "existing_unique_cost_million_idr": res.existing_unique_cost_million_idr,
            "distance_savings_pct": res.distance_savings_pct,
            "mst_edges": [
                {
                    "u": e.u,
                    "v": e.v,
                    "u_name": NETWORK.ports[e.u].name,
                    "v_name": NETWORK.ports[e.v].name,
                    "distance_km": e.distance_km,
                    "distance_nm": e.distance_nm,
                    "estimated_cost_million_idr": e.estimated_cost_million_idr,
                    "exists_in_tol_laut": e.exists_in_tol_laut,
                    "trayek_codes": list(e.trayek_codes),
                }
                for e in res.mst_edges
            ],
            "proposed_new_edges": [
                {
                    "u": e.u,
                    "v": e.v,
                    "u_name": NETWORK.ports[e.u].name,
                    "v_name": NETWORK.ports[e.v].name,
                    "distance_km": e.distance_km,
                    "distance_nm": e.distance_nm,
                    "estimated_cost_million_idr": e.estimated_cost_million_idr,
                }
                for e in res.proposed_new_edges
            ],
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
