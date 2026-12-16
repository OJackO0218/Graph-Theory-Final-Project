"""Data models and geospatial helpers for the Tol Laut port network."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List


EARTH_RADIUS_KM = 6371.0
KM_PER_NAUTICAL_MILE = 1.852


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two coordinates in kilometers."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_KM * c


def km_to_nm(distance_km: float) -> float:
    """Convert kilometers to international nautical miles."""
    return distance_km / KM_PER_NAUTICAL_MILE


@dataclass(frozen=True)
class Port:
    """Graph vertex representing an Indonesian seaport."""

    port_id: str
    name: str
    city: str
    province: str
    role: str  # hub_utama, hub_barat, hub_tengah, hub_utara, hub_regional, hub_3t (base port in a 3T area), 3t
    lat: float
    lon: float
    port_capacity_ton_month: int
    bps_annual_ton_approx: int
    berth_class: str
    rice_price_idr: int = 0
    oil_price_idr: int = 0
    cement_price_idr: int = 0
    osm_id: str = ""

    @property
    def is_hub(self) -> bool:
        return self.role.startswith("hub")

    @property
    def is_3t(self) -> bool:
        return self.role in ("3t", "hub_3t")


@dataclass(frozen=True)
class RouteSegment:
    """Directed weighted edge representing a Tol Laut shipping leg between two ports."""

    segment_id: str
    trayek_code: str
    source_id: str
    target_id: str
    vessel_name: str
    vessel_teus: int
    voyages_per_month: float
    capacity_ton_month: int
    distance_km: float
    distance_nm: float
    estimated_cost_million_idr: float


@dataclass
class TolLautNetwork:
    """Container holding vertices (ports) and directed edges (shipping legs)."""

    ports: Dict[str, Port] = field(default_factory=dict)
    segments: List[RouteSegment] = field(default_factory=list)

    def adjacency_summary(self) -> Dict[str, List[RouteSegment]]:
        """Build outgoing adjacency list keyed by source_id."""
        adj: Dict[str, List[RouteSegment]] = {pid: [] for pid in self.ports}
        for seg in self.segments:
            if seg.source_id in adj:
                adj[seg.source_id].append(seg)
        return adj
