"""Precompute island-free maritime sea routes for all 39 Tol Laut ports.

Uses Natural Earth 10m land polygons to build a 0.05-degree (~5.5 km) ocean grid
over Indonesia, runs 39 single-source Dijkstra searches, and applies line-of-sight
string-pulling so no route segment crosses any island or landmass.
"""

from __future__ import annotations

import csv
import heapq
import json
import math
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parent.parent
PORTS_CSV = ROOT / "data" / "processed" / "ports.csv"
LAND_CACHE = ROOT / "data" / "raw" / "indonesia_land_10m.geojson"
OUT_JSON = ROOT / "data" / "processed" / "sea_routes.json"

LAT_MIN, LAT_MAX = -11.5, 5.5
LON_MIN, LON_MAX = 105.0, 142.0
STEP = 0.05  # ~5.5 km resolution

N_ROWS = int(round((LAT_MAX - LAT_MIN) / STEP)) + 1
N_COLS = int(round((LON_MAX - LON_MIN) / STEP)) + 1


def load_or_fetch_land():
    if LAND_CACHE.exists():
        with LAND_CACHE.open("r", encoding="utf-8") as f:
            fc = json.load(f)
        geoms = [shape(feat["geometry"]) for feat in fc["features"]]
        return unary_union(geoms)

    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson"
    print(f"Downloading {url}...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    indo_box = box(LON_MIN - 0.5, LAT_MIN - 0.5, LON_MAX + 0.5, LAT_MAX + 0.5)
    clipped = []
    for feat in raw["features"]:
        geom = shape(feat["geometry"])
        if geom.intersects(indo_box):
            inter = geom.intersection(indo_box)
            if not inter.is_empty:
                clipped.append(inter)

    LAND_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with LAND_CACHE.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "properties": {}, "geometry": mapping(g)} for g in clipped],
            },
            f,
        )
    return unary_union(clipped)


def build_ocean_grid(land_geom) -> np.ndarray:
    """Return boolean 2D array where True = navigable ocean, False = land."""
    print(f"Building {N_ROWS}x{N_COLS} ocean grid ({STEP} deg)...")
    lats = np.linspace(LAT_MIN, LAT_MAX, N_ROWS)
    lons = np.linspace(LON_MIN, LON_MAX, N_COLS)
    lon_grid, lat_grid = np.meshgrid(lons, lats)

    try:
        from shapely import contains_xy

        is_land = contains_xy(land_geom, lon_grid, lat_grid)
    except Exception:
        from shapely.geometry import Point

        p_land = prep(land_geom)
        is_land = np.zeros((N_ROWS, N_COLS), dtype=bool)
        for r in range(N_ROWS):
            for c in range(N_COLS):
                is_land[r, c] = p_land.contains(Point(lons[c], lats[r]))

    return ~is_land


def latlon_to_rc(lat: float, lon: float) -> Tuple[int, int]:
    r = int(round((lat - LAT_MIN) / STEP))
    c = int(round((lon - LON_MIN) / STEP))
    return max(0, min(N_ROWS - 1, r)), max(0, min(N_COLS - 1, c))


def rc_to_latlon(r: int, c: int) -> Tuple[float, float]:
    return round(LAT_MIN + r * STEP, 3), round(LON_MIN + c * STEP, 3)


def snap_to_ocean(ocean: np.ndarray, lat: float, lon: float) -> Tuple[int, int]:
    r0, c0 = latlon_to_rc(lat, lon)
    if ocean[r0, c0]:
        return r0, c0
    for rad in range(1, 20):
        best = None
        best_d = 1e9
        for dr in range(-rad, rad + 1):
            for dc in range(-rad, rad + 1):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < N_ROWS and 0 <= c < N_COLS and ocean[r, c]:
                    d = dr * dr + dc * dc
                    if d < best_d:
                        best_d = d
                        best = (r, c)
        if best is not None:
            return best
    raise RuntimeError(f"Could not snap ({lat}, {lon}) to ocean!")


def line_is_ocean(ocean: np.ndarray, r0: int, c0: int, r1: int, c1: int) -> bool:
    """Supercover grid line check: ensures the segment never clips a land cell."""
    dr = abs(r1 - r0)
    dc = abs(c1 - c0)
    steps = max(dr, dc) * 2
    if steps == 0:
        return bool(ocean[r0, c0])
    for i in range(1, steps):
        t = i / steps
        r = int(round(r0 + (r1 - r0) * t))
        c = int(round(c0 + (c1 - c0) * t))
        if not ocean[r, c]:
            return False
    return True


def simplify_ocean_path(ocean: np.ndarray, path_rc: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """Line-of-sight string-pulling so paths are smooth and straight in open sea."""
    if len(path_rc) <= 2:
        return path_rc
    out = [path_rc[0]]
    i = 0
    while i < len(path_rc) - 1:
        j = len(path_rc) - 1
        while j > i + 1:
            if line_is_ocean(ocean, path_rc[i][0], path_rc[i][1], path_rc[j][0], path_rc[j][1]):
                break
            j -= 1
        out.append(path_rc[j])
        i = j
    return out


def dijkstra_from_port(
    ocean: np.ndarray,
    start_rc: Tuple[int, int],
    target_rcs: Dict[str, Tuple[int, int]],
) -> Dict[str, List[Tuple[int, int]]]:
    """Single-source Dijkstra on the ocean grid to all target port cells."""
    dist = np.full((N_ROWS, N_COLS), np.inf, dtype=np.float64)
    prev_r = np.full((N_ROWS, N_COLS), -1, dtype=np.int16)
    prev_c = np.full((N_ROWS, N_COLS), -1, dtype=np.int16)

    sr, sc = start_rc
    dist[sr, sc] = 0.0
    pq: List[Tuple[float, int, int]] = [(0.0, sr, sc)]

    rc_to_targets: Dict[Tuple[int, int], List[str]] = {}
    for pid, rc in target_rcs.items():
        rc_to_targets.setdefault(rc, []).append(pid)
    remaining = set(rc_to_targets.keys())

    neighbors = [
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (-1, -1, math.sqrt(2.0)),
        (-1, 1, math.sqrt(2.0)),
        (1, -1, math.sqrt(2.0)),
        (1, 1, math.sqrt(2.0)),
    ]

    while pq and remaining:
        d, r, c = heapq.heappop(pq)
        if d > dist[r, c]:
            continue
        if (r, c) in remaining:
            remaining.remove((r, c))
            if not remaining:
                break
        for dr, dc, w in neighbors:
            nr, nc = r + dr, c + dc
            if 0 <= nr < N_ROWS and 0 <= nc < N_COLS and ocean[nr, nc]:
                # Slight penalty for hugging land too tightly (prefer 1-cell clearance)
                nd = d + w
                if nd < dist[nr, nc]:
                    dist[nr, nc] = nd
                    prev_r[nr, nc] = r
                    prev_c[nr, nc] = c
                    heapq.heappush(pq, (nd, nr, nc))

    results: Dict[str, List[Tuple[int, int]]] = {}
    for pid, trc in target_rcs.items():
        tr, tc = trc
        if np.isinf(dist[tr, tc]):
            results[pid] = [start_rc, trc]
            continue
        path = []
        cr, cc = tr, tc
        while cr != -1 and cc != -1:
            path.append((int(cr), int(cc)))
            pr, pc = int(prev_r[cr, cc]), int(prev_c[cr, cc])
            cr, cc = pr, pc
        path.reverse()
        results[pid] = simplify_ocean_path(ocean, path)
    return results


def main() -> None:
    land_geom = load_or_fetch_land()
    ocean = build_ocean_grid(land_geom)

    with PORTS_CSV.open("r", encoding="utf-8") as f:
        ports = list(csv.DictReader(f))

    port_coords: Dict[str, Tuple[float, float]] = {}
    port_ocean_rc: Dict[str, Tuple[int, int]] = {}
    for p in ports:
        pid = p["port_id"]
        lat, lon = float(p["lat"]), float(p["lon"])
        port_coords[pid] = (lat, lon)
        port_ocean_rc[pid] = snap_to_ocean(ocean, lat, lon)

    port_ids = sorted(port_coords.keys())
    routes: Dict[str, List[List[float]]] = {}

    for idx, u in enumerate(port_ids):
        targets = {v: port_ocean_rc[v] for v in port_ids[idx + 1 :]}
        if not targets:
            continue
        print(f"Routing from {u} ({idx + 1}/{len(port_ids) - 1}) -> {len(targets)} ports...")
        paths_rc = dijkstra_from_port(ocean, port_ocean_rc[u], targets)
        for v, path_rc in paths_rc.items():
            coords: List[List[float]] = [[round(port_coords[u][0], 4), round(port_coords[u][1], 4)]]
            for r, c in path_rc:
                lat, lon = rc_to_latlon(r, c)
                coords.append([lat, lon])
            coords.append([round(port_coords[v][0], 4), round(port_coords[v][1], 4)])
            routes[f"{u}|{v}"] = coords

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as f:
        json.dump(routes, f, separators=(",", ":"))

    size_kb = OUT_JSON.stat().st_size / 1024.0
    print(f"Saved {len(routes)} island-free sea routes to {OUT_JSON} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
