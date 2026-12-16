"""Loader utilities for reading processed Tol Laut ports and route segments into TolLautNetwork."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict

from .graph.models import Port, RouteSegment, TolLautNetwork

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def load_network(data_dir: Path = DEFAULT_DATA_DIR) -> TolLautNetwork:
    """Load ports and directed route segments from processed CSV files."""
    ports: Dict[str, Port] = {}
    with open(data_dir / "ports.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            p = Port(
                port_id=row["port_id"].strip(),
                name=row["name"].strip(),
                city=row["city"].strip(),
                province=row["province"].strip(),
                role=row["role"].strip(),
                lat=float(row["lat"]),
                lon=float(row["lon"]),
                port_capacity_ton_month=int(row["port_capacity_ton_month"]),
                bps_annual_ton_approx=int(row["bps_annual_ton_approx"]),
                berth_class=row["berth_class"].strip(),
                rice_price_idr=int(row["rice_price_idr"]),
                oil_price_idr=int(row["oil_price_idr"]),
                cement_price_idr=int(row["cement_price_idr"]),
                osm_id=row.get("osm_id", "").strip(),
            )
            ports[p.port_id] = p

    segments = []
    with open(data_dir / "route_segments.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            segments.append(
                RouteSegment(
                    segment_id=row["segment_id"].strip(),
                    trayek_code=row["trayek_code"].strip(),
                    source_id=row["source_id"].strip(),
                    target_id=row["target_id"].strip(),
                    vessel_name=row["vessel_name"].strip(),
                    vessel_teus=int(row["vessel_teus"]),
                    voyages_per_month=float(row["voyages_per_month"]),
                    capacity_ton_month=int(row["capacity_ton_month"]),
                    distance_km=float(row["distance_km"]),
                    distance_nm=float(row["distance_nm"]),
                    estimated_cost_million_idr=float(row["estimated_cost_million_idr"]),
                )
            )

    return TolLautNetwork(ports=ports, segments=segments)


def load_data_summary(data_dir: Path = DEFAULT_DATA_DIR) -> dict:
    """Load dataset statistics summary JSON."""
    with open(data_dir / "data_summary.json", encoding="utf-8") as f:
        return json.load(f)
