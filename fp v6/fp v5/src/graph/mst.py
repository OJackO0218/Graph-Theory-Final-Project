"""Minimum Spanning Tree (Kruskal & Prim) for maritime backbone cost optimization."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from .models import TolLautNetwork, haversine_km, km_to_nm


@dataclass(frozen=True)
class UndirectedSeaEdge:
    """Undirected maritime corridor connecting two ports."""

    u: str
    v: str
    distance_km: float
    distance_nm: float
    estimated_cost_million_idr: float
    exists_in_tol_laut: bool
    trayek_codes: Tuple[str, ...] = ()


@dataclass
class MSTResult:
    """Result of Kruskal/Prim Minimum Spanning Tree computation."""

    algorithm: str
    mode: str  # "all_ports" or "existing_corridors"
    mst_edges: List[UndirectedSeaEdge]
    total_distance_km: float
    total_distance_nm: float
    total_cost_million_idr: float
    connected_components: int
    proposed_new_edges: List[UndirectedSeaEdge] = field(default_factory=list)
    existing_unique_distance_km: float = 0.0
    existing_unique_cost_million_idr: float = 0.0
    distance_savings_pct: float = 0.0


class DisjointSet:
    """Union-Find data structure with path compression and union by rank."""

    def __init__(self, items: List[str]) -> None:
        self.parent: Dict[str, str] = {x: x for x in items}
        self.rank: Dict[str, int] = {x: 0 for x in items}

    def find(self, x: str) -> str:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def _build_undirected_candidates(
    network: TolLautNetwork,
    mode: str = "all_ports",
    cost_per_nm_million_idr: float = 0.42,
) -> Tuple[List[UndirectedSeaEdge], float, float]:
    """Build candidate undirected sea edges weighted by Haversine maritime distance and fuel cost."""
    existing_map: Dict[Tuple[str, str], Set[str]] = {}
    for seg in network.segments:
        if seg.source_id not in network.ports or seg.target_id not in network.ports:
            continue
        if seg.source_id == seg.target_id:
            continue
        a, b = sorted((seg.source_id, seg.target_id))
        existing_map.setdefault((a, b), set()).add(seg.trayek_code)

    existing_unique_km = 0.0
    existing_unique_cost = 0.0
    for (a, b), _ in existing_map.items():
        pa, pb = network.ports[a], network.ports[b]
        d_km = haversine_km(pa.lat, pa.lon, pb.lat, pb.lon)
        d_nm = km_to_nm(d_km)
        existing_unique_km += d_km
        existing_unique_cost += d_nm * cost_per_nm_million_idr

    edges: List[UndirectedSeaEdge] = []
    port_ids = sorted(network.ports.keys())

    if mode == "existing_corridors":
        for (a, b), codes in sorted(existing_map.items()):
            pa, pb = network.ports[a], network.ports[b]
            d_km = haversine_km(pa.lat, pa.lon, pb.lat, pb.lon)
            d_nm = km_to_nm(d_km)
            edges.append(
                UndirectedSeaEdge(
                    u=a,
                    v=b,
                    distance_km=round(d_km, 2),
                    distance_nm=round(d_nm, 2),
                    estimated_cost_million_idr=round(d_nm * cost_per_nm_million_idr, 2),
                    exists_in_tol_laut=True,
                    trayek_codes=tuple(sorted(codes)),
                )
            )
    else:
        for i in range(len(port_ids)):
            for j in range(i + 1, len(port_ids)):
                a, b = port_ids[i], port_ids[j]
                pa, pb = network.ports[a], network.ports[b]
                d_km = haversine_km(pa.lat, pa.lon, pb.lat, pb.lon)
                d_nm = km_to_nm(d_km)
                codes = tuple(sorted(existing_map.get((a, b), set())))
                edges.append(
                    UndirectedSeaEdge(
                        u=a,
                        v=b,
                        distance_km=round(d_km, 2),
                        distance_nm=round(d_nm, 2),
                        estimated_cost_million_idr=round(d_nm * cost_per_nm_million_idr, 2),
                        exists_in_tol_laut=bool(codes),
                        trayek_codes=codes,
                    )
                )

    return edges, round(existing_unique_km, 2), round(existing_unique_cost, 2)


def compute_kruskal_mst(
    network: TolLautNetwork,
    mode: str = "all_ports",
    cost_per_nm_million_idr: float = 0.42,
) -> MSTResult:
    """Compute Minimum Spanning Tree (or Forest) using Kruskal's algorithm O(E log E)."""
    port_ids = sorted(network.ports.keys())
    candidates, existing_km, existing_cost = _build_undirected_candidates(
        network, mode=mode, cost_per_nm_million_idr=cost_per_nm_million_idr
    )
    candidates.sort(key=lambda e: (e.distance_km, e.u, e.v))

    dsu = DisjointSet(port_ids)
    mst_edges: List[UndirectedSeaEdge] = []
    for edge in candidates:
        if dsu.union(edge.u, edge.v):
            mst_edges.append(edge)
            if len(mst_edges) == max(0, len(port_ids) - 1):
                break

    roots = {dsu.find(pid) for pid in port_ids}
    total_km = round(sum(e.distance_km for e in mst_edges), 2)
    total_nm = round(sum(e.distance_nm for e in mst_edges), 2)
    total_cost = round(sum(e.estimated_cost_million_idr for e in mst_edges), 2)
    proposed = [e for e in mst_edges if not e.exists_in_tol_laut]
    savings = round(((existing_km - total_km) / existing_km) * 100.0, 1) if existing_km > 0 else 0.0

    return MSTResult(
        algorithm="Kruskal (Disjoint Set Union)",
        mode=mode,
        mst_edges=mst_edges,
        total_distance_km=total_km,
        total_distance_nm=total_nm,
        total_cost_million_idr=total_cost,
        connected_components=len(roots),
        proposed_new_edges=proposed,
        existing_unique_distance_km=existing_km,
        existing_unique_cost_million_idr=existing_cost,
        distance_savings_pct=savings,
    )


def compute_prim_mst(
    network: TolLautNetwork,
    start_port_id: Optional[str] = None,
    mode: str = "all_ports",
    cost_per_nm_million_idr: float = 0.42,
) -> MSTResult:
    """Compute Minimum Spanning Tree using Prim's algorithm O((V + E) log V)."""
    port_ids = sorted(network.ports.keys())
    if not port_ids:
        return MSTResult(
            algorithm="Prim (Binary Min-Heap)",
            mode=mode,
            mst_edges=[],
            total_distance_km=0.0,
            total_distance_nm=0.0,
            total_cost_million_idr=0.0,
            connected_components=0,
        )

    candidates, existing_km, existing_cost = _build_undirected_candidates(
        network, mode=mode, cost_per_nm_million_idr=cost_per_nm_million_idr
    )
    adj: Dict[str, List[Tuple[float, str, UndirectedSeaEdge]]] = {pid: [] for pid in port_ids}
    for e in candidates:
        adj[e.u].append((e.distance_km, e.v, e))
        adj[e.v].append((e.distance_km, e.u, e))

    visited: Set[str] = set()
    mst_edges: List[UndirectedSeaEdge] = []
    components = 0

    ordered_starts = list(port_ids)
    if start_port_id and start_port_id in network.ports:
        ordered_starts.remove(start_port_id)
        ordered_starts.insert(0, start_port_id)

    for root in ordered_starts:
        if root in visited:
            continue
        components += 1
        visited.add(root)
        heap: List[Tuple[float, str, str, UndirectedSeaEdge]] = []
        for dist, nbr, edge in adj[root]:
            heapq.heappush(heap, (dist, root, nbr, edge))
        while heap:
            _, _, v, edge = heapq.heappop(heap)
            if v in visited:
                continue
            visited.add(v)
            mst_edges.append(edge)
            for ndist, nnbr, nedge in adj[v]:
                if nnbr not in visited:
                    heapq.heappush(heap, (ndist, v, nnbr, nedge))

    total_km = round(sum(e.distance_km for e in mst_edges), 2)
    total_nm = round(sum(e.distance_nm for e in mst_edges), 2)
    total_cost = round(sum(e.estimated_cost_million_idr for e in mst_edges), 2)
    proposed = [e for e in mst_edges if not e.exists_in_tol_laut]
    savings = round(((existing_km - total_km) / existing_km) * 100.0, 1) if existing_km > 0 else 0.0

    return MSTResult(
        algorithm="Prim (Binary Min-Heap)",
        mode=mode,
        mst_edges=mst_edges,
        total_distance_km=total_km,
        total_distance_nm=total_nm,
        total_cost_million_idr=total_cost,
        connected_components=components,
        proposed_new_edges=proposed,
        existing_unique_distance_km=existing_km,
        existing_unique_cost_million_idr=existing_cost,
        distance_savings_pct=savings,
    )


def compare_network_with_mst(network: TolLautNetwork) -> Dict[str, MSTResult]:
    """Compute both all-port ideal MST and existing-corridor MST for efficiency comparison."""
    return {
        "all_ports_kruskal": compute_kruskal_mst(network, mode="all_ports"),
        "existing_corridors_kruskal": compute_kruskal_mst(network, mode="existing_corridors"),
    }
