"""Network Flow (Edmonds-Karp Max-Flow & Min-Cut) with node splitting for port capacities."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .models import RouteSegment, TolLautNetwork

SUPER_SOURCE = "__SUPER_SOURCE__"
SUPER_SINK = "__SUPER_SINK__"
INF_CAP = 10**9


@dataclass
class _Edge:
    to: str
    rev: int
    cap: int
    orig_cap: int
    meta: Optional[dict] = None


@dataclass
class MinCutItem:
    """Represents one saturated edge or port in the minimum s-t cut."""

    kind: str  # "PORT_BOTTLENECK" or "ROUTE_BOTTLENECK"
    label: str
    source_id: str
    target_id: str
    capacity_ton_month: int
    trayek_codes: List[str] = field(default_factory=list)
    marginal_gain_per_500t: int = 0


@dataclass
class AugmentingPathTrace:
    """Human-readable augmenting path found by Edmonds-Karp."""

    ports: List[str]
    flow_ton: int
    trayek_hint: List[str]


@dataclass
class EdgeFlowDetail:
    """Aggregated flow along a directed sea route leg (u -> v)."""

    source_id: str
    target_id: str
    flow_ton: int
    capacity_ton: int
    utilization_pct: float
    trayek_codes: List[str]
    is_min_cut: bool = False


@dataclass
class PortFlowDetail:
    """Throughput utilization of an individual port via node splitting."""

    port_id: str
    port_name: str
    flow_ton: int
    capacity_ton: int
    utilization_pct: float
    is_min_cut: bool = False


@dataclass
class FlowResult:
    """Complete result of a Max-Flow / Min-Cut query."""

    source_ids: List[str]
    target_ids: List[str]
    max_flow_ton_month: int
    min_cut_items: List[MinCutItem]
    reachable_ports: List[str]
    edge_flows: List[EdgeFlowDetail]
    port_flows: List[PortFlowDetail]
    augmenting_paths: List[AugmentingPathTrace]
    algorithm: str = "Edmonds-Karp (BFS Ford-Fulkerson) with Node Splitting"
    vertex_count_split: int = 0
    edge_count_split: int = 0


def _build_split_graph(
    network: TolLautNetwork,
    source_ids: Iterable[str],
    target_ids: Iterable[str],
    disabled_ports: Set[str],
    disabled_legs: Set[Tuple[str, str]],
    port_capacity_overrides: Dict[str, int],
    leg_capacity_multipliers: Dict[Tuple[str, str], float],
) -> Tuple[Dict[str, List[_Edge]], Dict[Tuple[str, str], List[str]]]:
    """Construct residual graph with v_in -> v_out node splitting."""
    adj: Dict[str, List[_Edge]] = {SUPER_SOURCE: [], SUPER_SINK: []}

    def add_edge(u: str, v: str, cap: int, meta: Optional[dict] = None) -> None:
        if u not in adj:
            adj[u] = []
        if v not in adj:
            adj[v] = []
        fwd = _Edge(to=v, rev=len(adj[v]), cap=cap, orig_cap=cap, meta=meta)
        bwd = _Edge(to=u, rev=len(adj[u]), cap=0, orig_cap=0, meta=None)
        adj[u].append(fwd)
        adj[v].append(bwd)

    # 1. Node-splitting edges: port__in -> port__out
    for pid, port in network.ports.items():
        pin = f"{pid}__in"
        pout = f"{pid}__out"
        cap = 0 if pid in disabled_ports else port_capacity_overrides.get(pid, port.port_capacity_ton_month)
        add_edge(
            pin,
            pout,
            max(0, int(cap)),
            meta={"kind": "PORT", "port_id": pid, "label": port.name},
        )

    # 2. Aggregate parallel route segments between (u, v)
    agg_caps: Dict[Tuple[str, str], int] = {}
    leg_trayeks: Dict[Tuple[str, str], List[str]] = {}
    for seg in network.segments:
        if seg.source_id not in network.ports or seg.target_id not in network.ports:
            continue
        key = (seg.source_id, seg.target_id)
        agg_caps[key] = agg_caps.get(key, 0) + seg.capacity_ton_month
        leg_trayeks.setdefault(key, [])
        if seg.trayek_code not in leg_trayeks[key]:
            leg_trayeks[key].append(seg.trayek_code)

    for (u, v), base_cap in agg_caps.items():
        if (u, v) in disabled_legs or u in disabled_ports or v in disabled_ports:
            eff_cap = 0
        else:
            mult = leg_capacity_multipliers.get((u, v), 1.0)
            eff_cap = max(0, int(round(base_cap * mult)))
        add_edge(
            f"{u}__out",
            f"{v}__in",
            eff_cap,
            meta={
                "kind": "ROUTE",
                "source_id": u,
                "target_id": v,
                "trayek_codes": leg_trayeks[(u, v)],
            },
        )

    # 3. Super-source and Super-sink connections
    for s in source_ids:
        if s in network.ports and s not in disabled_ports:
            add_edge(SUPER_SOURCE, f"{s}__in", INF_CAP, meta={"kind": "SUPER_SRC", "port_id": s})

    for t in target_ids:
        if t in network.ports and t not in disabled_ports:
            add_edge(f"{t}__out", SUPER_SINK, INF_CAP, meta={"kind": "SUPER_SNK", "port_id": t})

    return adj, leg_trayeks


def _run_edmonds_karp(
    adj: Dict[str, List[_Edge]],
) -> Tuple[int, List[Tuple[List[str], int]], Set[str]]:
    """Execute Edmonds-Karp (BFS shortest augmenting paths) and return max flow, paths, and reachable S-cut."""
    total_flow = 0
    raw_paths: List[Tuple[List[str], int]] = []

    while True:
        parent: Dict[str, Tuple[str, int]] = {}
        visited: Set[str] = {SUPER_SOURCE}
        queue: deque[str] = deque([SUPER_SOURCE])

        while queue and SUPER_SINK not in parent:
            u = queue.popleft()
            for idx, edge in enumerate(adj.get(u, [])):
                if edge.cap > 0 and edge.to not in visited:
                    visited.add(edge.to)
                    parent[edge.to] = (u, idx)
                    if edge.to == SUPER_SINK:
                        break
                    queue.append(edge.to)

        if SUPER_SINK not in parent:
            break

        # Find bottleneck along augmenting path
        bottleneck = INF_CAP
        curr = SUPER_SINK
        path_nodes: List[str] = [SUPER_SINK]
        while curr != SUPER_SOURCE:
            prev, idx = parent[curr]
            bottleneck = min(bottleneck, adj[prev][idx].cap)
            path_nodes.append(prev)
            curr = prev
        path_nodes.reverse()

        # Augment residual capacities
        curr = SUPER_SINK
        while curr != SUPER_SOURCE:
            prev, idx = parent[curr]
            edge = adj[prev][idx]
            edge.cap -= bottleneck
            adj[curr][edge.rev].cap += bottleneck
            curr = prev

        total_flow += bottleneck
        raw_paths.append((path_nodes, bottleneck))

    # Residual BFS from SUPER_SOURCE to identify S side of the Min-Cut
    s_side: Set[str] = {SUPER_SOURCE}
    q = deque([SUPER_SOURCE])
    while q:
        u = q.popleft()
        for edge in adj.get(u, []):
            if edge.cap > 0 and edge.to not in s_side:
                s_side.add(edge.to)
                q.append(edge.to)

    return total_flow, raw_paths, s_side


def compute_max_flow_min_cut(
    network: TolLautNetwork,
    source_ids: List[str],
    target_ids: List[str],
    disabled_ports: Optional[Set[str]] = None,
    disabled_legs: Optional[Set[Tuple[str, str]]] = None,
    port_capacity_overrides: Optional[Dict[str, int]] = None,
    leg_capacity_multipliers: Optional[Dict[Tuple[str, str], float]] = None,
    compute_sensitivity: bool = True,
) -> FlowResult:
    """Compute Max-Flow and Min-Cut from origin hub(s) to target 3T port(s)."""
    disabled_ports = disabled_ports or set()
    disabled_legs = disabled_legs or set()
    port_capacity_overrides = port_capacity_overrides or {}
    leg_capacity_multipliers = leg_capacity_multipliers or {}

    # Avoid trivial overlap where a port is both source and sink unless intentional
    valid_sources = [s for s in source_ids if s in network.ports]
    valid_targets = [t for t in target_ids if t in network.ports and t not in valid_sources]

    if not valid_sources or not valid_targets:
        return FlowResult(
            source_ids=valid_sources,
            target_ids=valid_targets,
            max_flow_ton_month=0,
            min_cut_items=[],
            reachable_ports=[],
            edge_flows=[],
            port_flows=[],
            augmenting_paths=[],
        )

    adj, leg_trayeks = _build_split_graph(
        network,
        valid_sources,
        valid_targets,
        disabled_ports,
        disabled_legs,
        port_capacity_overrides,
        leg_capacity_multipliers,
    )

    max_flow, raw_paths, s_side = _run_edmonds_karp(adj)

    # Extract Min-Cut edges crossing (S -> V\S)
    min_cut_items: List[MinCutItem] = []
    cut_route_keys: Set[Tuple[str, str]] = set()
    cut_port_ids: Set[str] = set()

    for u in s_side:
        for edge in adj.get(u, []):
            if edge.orig_cap > 0 and edge.to not in s_side and edge.meta is not None:
                kind = edge.meta.get("kind")
                if kind == "PORT":
                    pid = edge.meta["port_id"]
                    cut_port_ids.add(pid)
                    min_cut_items.append(
                        MinCutItem(
                            kind="PORT_BOTTLENECK",
                            label=network.ports[pid].name,
                            source_id=pid,
                            target_id=pid,
                            capacity_ton_month=edge.orig_cap,
                            trayek_codes=[],
                        )
                    )
                elif kind == "ROUTE":
                    src = edge.meta["source_id"]
                    dst = edge.meta["target_id"]
                    cut_route_keys.add((src, dst))
                    min_cut_items.append(
                        MinCutItem(
                            kind="ROUTE_BOTTLENECK",
                            label=f"Route {src} -> {dst}",
                            source_id=src,
                            target_id=dst,
                            capacity_ton_month=edge.orig_cap,
                            trayek_codes=list(edge.meta.get("trayek_codes", [])),
                        )
                    )

    # Sensitivity check: how much does Max Flow rise if we boost each Min-Cut item by +500 ton/month?
    if compute_sensitivity:
        for item in min_cut_items:
            p_ovr = dict(port_capacity_overrides)
            l_mult = dict(leg_capacity_multipliers)
            if item.kind == "PORT_BOTTLENECK":
                base = p_ovr.get(item.source_id, network.ports[item.source_id].port_capacity_ton_month)
                p_ovr[item.source_id] = base + 500
            else:
                key = (item.source_id, item.target_id)
                base_leg = sum(
                    s.capacity_ton_month
                    for s in network.segments
                    if s.source_id == item.source_id and s.target_id == item.target_id
                )
                if base_leg > 0:
                    curr_eff = max(1, item.capacity_ton_month)
                    l_mult[key] = (curr_eff + 500) / base_leg
            adj_test, _ = _build_split_graph(
                network, valid_sources, valid_targets, disabled_ports, disabled_legs, p_ovr, l_mult
            )
            boosted_flow, _, _ = _run_edmonds_karp(adj_test)
            item.marginal_gain_per_500t = max(0, boosted_flow - max_flow)

    # Collect edge flows and port flows
    edge_flows: List[EdgeFlowDetail] = []
    port_flows: List[PortFlowDetail] = []

    for u, edges in adj.items():
        for edge in edges:
            if edge.orig_cap <= 0 or edge.meta is None:
                continue
            kind = edge.meta.get("kind")
            flow_used = edge.orig_cap - edge.cap
            if kind == "ROUTE":
                src = edge.meta["source_id"]
                dst = edge.meta["target_id"]
                pct = round((flow_used / edge.orig_cap) * 100.0, 1) if edge.orig_cap > 0 else 0.0
                edge_flows.append(
                    EdgeFlowDetail(
                        source_id=src,
                        target_id=dst,
                        flow_ton=flow_used,
                        capacity_ton=edge.orig_cap,
                        utilization_pct=pct,
                        trayek_codes=list(edge.meta.get("trayek_codes", [])),
                        is_min_cut=(src, dst) in cut_route_keys,
                    )
                )
            elif kind == "PORT":
                pid = edge.meta["port_id"]
                pct = round((flow_used / edge.orig_cap) * 100.0, 1) if edge.orig_cap > 0 else 0.0
                port_flows.append(
                    PortFlowDetail(
                        port_id=pid,
                        port_name=network.ports[pid].name,
                        flow_ton=flow_used,
                        capacity_ton=edge.orig_cap,
                        utilization_pct=pct,
                        is_min_cut=pid in cut_port_ids,
                    )
                )

    edge_flows.sort(key=lambda e: (-e.flow_ton, -e.utilization_pct, e.source_id, e.target_id))
    port_flows.sort(key=lambda p: (-p.flow_ton, -p.utilization_pct, p.port_id))

    # Format augmenting path traces cleanly into port sequences
    aug_traces: List[AugmentingPathTrace] = []
    for path_nodes, flow_val in raw_paths:
        ports_seq: List[str] = []
        for node in path_nodes:
            if "__" in node and not node.startswith("__"):
                pid = node.split("__")[0]
                if not ports_seq or ports_seq[-1] != pid:
                    ports_seq.append(pid)
        hints: List[str] = []
        for i in range(len(ports_seq) - 1):
            codes = leg_trayeks.get((ports_seq[i], ports_seq[i + 1]), [])
            if codes:
                hints.append("/".join(codes[:2]))
        aug_traces.append(AugmentingPathTrace(ports=ports_seq, flow_ton=flow_val, trayek_hint=hints))

    reachable_ports = sorted(
        {n.split("__")[0] for n in s_side if "__out" in n and not n.startswith("__")}
    )

    split_edge_count = sum(1 for edges in adj.values() for e in edges if e.orig_cap > 0)
    return FlowResult(
        source_ids=valid_sources,
        target_ids=valid_targets,
        max_flow_ton_month=max_flow,
        min_cut_items=min_cut_items,
        reachable_ports=reachable_ports,
        edge_flows=edge_flows,
        port_flows=port_flows,
        augmenting_paths=aug_traces,
        vertex_count_split=len(adj),
        edge_count_split=split_edge_count,
    )
