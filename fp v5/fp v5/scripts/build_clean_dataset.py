"""Clean raw public datasets (OSM ports, Kemenhub Tol Laut routes, BPS capacities, Kemendag prices)
into unified graph CSVs and summary statistics."""

from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"

TONS_PER_TEU = 14.0  # Standard payload for staple goods (rice, cooking oil, cement) per 20ft TEU
COST_PER_NM_MILLION_IDR = 0.42  # Approx fuel + operating cost index per nautical mile


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def build() -> dict:
    PROC_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load OSM ports
    osm_ports: Dict[str, dict] = {}
    with open(RAW_DIR / "pelabuhan_osm.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            osm_ports[row["port_id"].strip()] = row

    # 2. Load BPS/Pelindo port capacities
    cap_ports: Dict[str, dict] = {}
    with open(RAW_DIR / "kapasitas_pelabuhan_bps.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cap_ports[row["port_id"].strip()] = row

    # 3. Load regional commodity prices and map nearest/provincial benchmark to each port
    prices_by_port: Dict[str, dict] = {}
    prices_list: List[dict] = []
    with open(RAW_DIR / "harga_komoditas_regional.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            prices_list.append(row)
            prices_by_port[row["port_id"].strip()] = row

    province_fallback = {
        "DKI Jakarta": "TJP",
        "Jawa Timur": "TPR",
        "Sulawesi Selatan": "MKS",
        "Sulawesi Utara": "BTG",
        "Sulawesi Tengah": "MKS",
        "Sulawesi Tenggara": "MKS",
        "Kalimantan Utara": "NNK",
        "Nusa Tenggara Timur": "KPG",
        "Maluku": "TUL",
        "Maluku Utara": "MRT",
        "Papua Barat Daya": "SRG",
        "Papua Barat": "SRG",
        "Papua": "DPR",
        "Papua Tengah": "AGT",
        "Papua Selatan": "MRK",
    }

    clean_ports: List[dict] = []
    ports_lookup: Dict[str, dict] = {}
    for pid, osm in sorted(osm_ports.items()):
        cap = cap_ports[pid]
        p_ref = prices_by_port.get(pid)
        if p_ref is None:
            fallback_pid = province_fallback.get(osm["province"], "TUL")
            p_ref = prices_by_port.get(fallback_pid, prices_list[0])
        if pid == "AMB":
            p_ref = prices_by_port["AMB"]

        entry = {
            "port_id": pid,
            "name": osm["name"].strip(),
            "city": osm["city"].strip(),
            "province": osm["province"].strip(),
            "role": osm["role"].strip(),
            "lat": float(osm["lat"]),
            "lon": float(osm["lon"]),
            "osm_id": osm["osm_id"].strip(),
            "berth_class": cap["berth_class"].strip(),
            "bps_annual_ton_approx": int(cap["bps_pelindo_annual_ton_approx"]),
            "port_capacity_ton_month": int(cap["tol_laut_berth_cap_ton_month"]),
            "rice_price_idr": int(p_ref["rice_medium_idr_kg"]),
            "oil_price_idr": int(p_ref["minyakita_idr_l"]),
            "cement_price_idr": int(p_ref["cement_50kg_eq_idr_sack"]),
        }
        clean_ports.append(entry)
        ports_lookup[pid] = entry

    with open(PROC_DIR / "ports.csv", "w", newline="", encoding="utf-8") as f:
        fieldnames = list(clean_ports[0].keys())
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(clean_ports)

    # 4. Expand Tol Laut trayek loops into directed route segments
    segments: List[dict] = []
    seg_counter = 1
    trayek_count = 0
    connector_count = 0
    with open(RAW_DIR / "trayek_tol_laut_kemenhub.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["trayek_code"].strip()
            if code.startswith("K-"):
                connector_count += 1  # model-only connector, not an official Tol Laut trayek
            else:
                trayek_count += 1
            vessel = row["vessel_name"].strip()
            teus = int(row["vessel_teus"])
            voyages = float(row["voyages_per_month"])
            seq = [s.strip() for s in row["route_sequence"].split("-") if s.strip()]
            cap_ton_month = int(round(teus * TONS_PER_TEU * voyages))

            for i in range(len(seq) - 1):
                u, v = seq[i], seq[i + 1]
                if u not in ports_lookup or v not in ports_lookup or u == v:
                    continue
                pu, pv = ports_lookup[u], ports_lookup[v]
                d_km = haversine_km(pu["lat"], pu["lon"], pv["lat"], pv["lon"])
                d_nm = d_km / 1.852
                cost_midr = round(d_nm * COST_PER_NM_MILLION_IDR, 2)
                segments.append(
                    {
                        "segment_id": f"SEG-{seg_counter:03d}",
                        "trayek_code": code,
                        "source_id": u,
                        "target_id": v,
                        "vessel_name": vessel,
                        "vessel_teus": teus,
                        "voyages_per_month": voyages,
                        "capacity_ton_month": cap_ton_month,
                        "distance_km": round(d_km, 2),
                        "distance_nm": round(d_nm, 2),
                        "estimated_cost_million_idr": cost_midr,
                    }
                )
                seg_counter += 1

    with open(PROC_DIR / "route_segments.csv", "w", newline="", encoding="utf-8") as f:
        fieldnames = list(segments[0].keys())
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(segments)

    unique_directed = {(s["source_id"], s["target_id"]) for s in segments}
    unique_undirected = {tuple(sorted((s["source_id"], s["target_id"]))) for s in segments}
    hub_count = sum(1 for p in clean_ports if p["role"].startswith("hub"))
    port_3t_count = sum(1 for p in clean_ports if p["role"] in ("3t", "hub_3t"))

    rice_vals = [p["rice_price_idr"] for p in clean_ports]
    cement_vals = [p["cement_price_idr"] for p in clean_ports]

    summary = {
        "num_ports": len(clean_ports),
        "num_hub_ports": hub_count,
        "num_3t_ports": port_3t_count,
        "num_trayek_routes": trayek_count,
        "num_model_connectors": connector_count,
        "num_directed_segments": len(segments),
        "num_unique_directed_legs": len(unique_directed),
        "num_unique_undirected_corridors": len(unique_undirected),
        "avg_segment_distance_km": round(sum(s["distance_km"] for s in segments) / len(segments), 1),
        "avg_segment_capacity_ton_month": round(
            sum(s["capacity_ton_month"] for s in segments) / len(segments), 1
        ),
        "rice_min_idr": min(rice_vals),
        "rice_max_idr": max(rice_vals),
        "cement_min_idr": min(cement_vals),
        "cement_max_idr": max(cement_vals),
        "sources": [
            "Kepdirjen Hubla: Jaringan Trayek PSO Angkutan Barang di Laut (Tol Laut) TA 2025",
            "PT PELNI 2025 ship assignments (Kontan, Beritajatim) and 2025 operator table",
            "BPS Statistik Transportasi Laut 2024 & Pelindo (port context; berth capacities are model estimates)",
            "Bapanas HET (Kepbadan 299/2025) & Kemendag SP2KP (port prices are benchmark estimates)",
            "OpenStreetMap Nominatim API (port coordinates & OSM IDs)",
        ],
    }
    with open(PROC_DIR / "data_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("Built processed dataset:", json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    build()
