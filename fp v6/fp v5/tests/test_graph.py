"""Unit and integration tests for Tol Laut Graph algorithms and real dataset."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_loader import load_network
from src.graph.models import Port, RouteSegment, TolLautNetwork
from src.graph.mst import compute_kruskal_mst, compute_prim_mst
from src.graph.network_flow import compute_max_flow_min_cut


class TestGraphAlgorithms(unittest.TestCase):
    def test_synthetic_node_splitting_port_bottleneck(self) -> None:
        """Verify that node splitting detects a port throughput bottleneck even when routes are wide."""
        net = TolLautNetwork(
            ports={
                "A": Port("A", "Origin", "CityA", "ProvA", "hub_utama", 0.0, 100.0, 10000, 100000, "I"),
                "B": Port("B", "Transit", "CityB", "ProvB", "hub_regional", 0.0, 105.0, 700, 10000, "III"),
                "C": Port("C", "Dest", "CityC", "ProvC", "3t", 0.0, 110.0, 5000, 10000, "III"),
            },
            segments=[
                RouteSegment("S1", "T-1", "A", "B", "Ship1", 100, 2, 2000, 500, 270, 100),
                RouteSegment("S2", "T-2", "B", "C", "Ship2", 100, 2, 2000, 500, 270, 100),
            ],
        )
        res = compute_max_flow_min_cut(net, ["A"], ["C"])
        self.assertEqual(res.max_flow_ton_month, 700)
        self.assertEqual(len(res.min_cut_items), 1)
        self.assertEqual(res.min_cut_items[0].kind, "PORT_BOTTLENECK")
        self.assertEqual(res.min_cut_items[0].source_id, "B")
        self.assertEqual(res.min_cut_items[0].marginal_gain_per_500t, 500)

    def test_synthetic_mst_kruskal_matches_prim(self) -> None:
        """Verify Kruskal and Prim return identical MST weight on a toy diamond graph."""
        net = TolLautNetwork(
            ports={
                "P1": Port("P1", "P1", "C1", "PR1", "hub_utama", -7.2, 112.7, 5000, 10000, "I"),
                "P2": Port("P2", "P2", "C2", "PR2", "3t", -5.1, 119.4, 5000, 10000, "II"),
                "P3": Port("P3", "P3", "C3", "PR3", "3t", -3.7, 128.2, 5000, 10000, "II"),
                "P4": Port("P4", "P4", "C4", "PR4", "3t", -8.5, 140.4, 5000, 10000, "II"),
            },
            segments=[
                RouteSegment("S1", "T-1", "P1", "P2", "V", 100, 1, 1400, 800, 430, 180),
                RouteSegment("S2", "T-1", "P2", "P3", "V", 100, 1, 1400, 990, 535, 224),
            ],
        )
        kr = compute_kruskal_mst(net, mode="all_ports")
        pr = compute_prim_mst(net, start_port_id="P1", mode="all_ports")
        self.assertEqual(kr.connected_components, 1)
        self.assertEqual(pr.connected_components, 1)
        self.assertEqual(len(kr.mst_edges), 3)
        self.assertAlmostEqual(kr.total_distance_km, pr.total_distance_km, places=2)

    def test_real_dataset_max_flow_and_mst(self) -> None:
        """Smoke test against real processed Tol Laut dataset."""
        net = load_network()
        self.assertEqual(len(net.ports), 39)
        self.assertGreater(len(net.segments), 80)

        # Case 1: Surabaya -> Merauke
        res_mrk = compute_max_flow_min_cut(net, ["TPR"], ["MRK"])
        self.assertGreater(res_mrk.max_flow_ton_month, 0)
        self.assertLessEqual(res_mrk.max_flow_ton_month, net.ports["MRK"].port_capacity_ton_month)
        self.assertGreater(len(res_mrk.min_cut_items), 0)

        # Case 2: Dual Hub (Surabaya + Makassar) -> Maluku-Papua 3T Cluster
        res_cluster = compute_max_flow_min_cut(net, ["TPR", "MKS"], ["AMB", "SRG", "TUL", "SML", "MRK"])
        self.assertGreater(res_cluster.max_flow_ton_month, res_mrk.max_flow_ton_month)

        # Case 3: Kruskal vs Prim on all 39 real ports
        kr = compute_kruskal_mst(net, mode="all_ports")
        pr = compute_prim_mst(net, start_port_id="TPR", mode="all_ports")
        self.assertEqual(kr.connected_components, 1)
        self.assertEqual(len(kr.mst_edges), 38)
        self.assertAlmostEqual(kr.total_distance_km, pr.total_distance_km, places=2)


if __name__ == "__main__":
    unittest.main()
