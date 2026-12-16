# Tol Laut Graph Analyzer: Network Flow & MST Modeling for Indonesia's Maritime Staple-Goods Distribution

## 1. Identity
- **Project Title:** Pemodelan Kapasitas Distribusi Barang Pokok & Identifikasi Bottleneck Jaringan Tol Laut Indonesia Menggunakan Network Flow dan Minimum Spanning Tree
- **Course:** Graph Theory (Final Project — Week 13–16, Nov–Dec 2026)
- **Group:** Group 8 (IUP Informatics, ITS)

|    NRP     |           Nama             |
| :--------: |       :------------:       |
| 5025251260 | Aqilah Ibrahim             |
| 5025251161 | Rizqi Arya Kuskhilbyano    |
| 5025251009 | Athar Rozy Rasyidan        |
| 5025251017 | Wafi Fawwaz Sutisna        |

## 2. Problem Statement
Prices of staple commodities (rice, cooking oil, sugar) and construction materials (cement) in Eastern Indonesia (Maluku, East Nusa Tenggara, and Papua) and **3T (Tertinggal, Terdepan, Terluar, dan Perbatasan)** regions are frequently 1.5–2 times higher than in Java. Based on monitoring from Bapanas, BPS, Kemendag SP2KP, and regional Standar Harga Satuan (SHS) (2024–2025):
- **Medium Rice:** Rp 12,934/kg (East Java) vs Rp 16,500/kg (Merauke), Rp 17,500/kg (Tual), up to Rp 18,900/kg (Asmat/Central Papua).
- **Cement (50 kg eq.):** Rp 56,500/sack (Surabaya) vs Rp 78,000/sack (Sorong), Rp 112,500/sack (Merauke), up to Rp 135,000/sack (Asmat).

The **Tol Laut** program (Ministry of Transportation) operates dozens of subsidized cargo routes to reduce this disparity. This project builds a **Graph Theory** analytics web application for maritime logistics planners and policymakers to answer two core questions:
1. **What is the maximum monthly supply capacity (tons/month)** that can be delivered from origin hub ports (Tanjung Perak/Surabaya, Makassar) to 3T destination ports, and **which shipping route or port is the exact bottleneck** (*Max-Flow Min-Cut*)?
2. **What is the lowest-cost feeder network structure** to connect all ports and propose more efficient routes (*Minimum Spanning Tree*)?

### Target Audience & Why It Matters
- **Ministry of Transportation:** Directs public subsidies exclusively to true bottleneck routes rather than wasting budget on routes with surplus capacity.
- **Maritime Fleet Operators (PT Pelni):** Deploys the right ship sizes and schedules efficient feeder rotations without wasting fuel on empty return legs.
- **Local 3T Regency Governments:** Provides hard evidence to request specific port dredging and additional feeder ships from the central government to reduce local food inflation.

Millions of residents in Eastern Indonesia pay 1.5 to 2 times more for basic necessities like rice and cement compared to Java. By pinpointing the exact maritime bottlenecks, this project helps ensure food security, lowers regional living costs, and directs public infrastructure budgets to the routes that actually matter.

### Why Spreadsheet / Sort / Lookup Cannot Answer This
On a single straight chain, a spreadsheet can use `MIN()`. However, the Tol Laut network is **branched and shares transit hubs** (for example, Tanjung Perak and Makassar both supply routes toward Sorong, Ambon, Fakfak, and Merauke in parallel). A spreadsheet cannot compute simultaneous branched flow allocation, cannot distinguish congestion caused by **route vessel capacity** vs **port loading/unloading capacity**, and has no equivalent to the **Max-Flow Min-Cut** theorem to prove which exact points increase delivery when expanded.

## 3. Data Explanation

### Public Data Sources
| Data Component | Source | Access / Reference |
| :--- | :--- | :--- |
| Ports, routes, & Tol Laut trayek | **Keputusan Dirjen Hubla: Jaringan Trayek Tol Laut TA 2025 / PT PELNI** | `https://ppid.kemendagri.go.id/storage/dokumen/9Wi9OZXIJ1mzvL61FGwmtFSVZddnHjhbvDLeIe6A.pdf` (39 official 2025 routes); Pelni 2025 assignment: `https://industri.kontan.co.id/news/pelni-jalankan-penugasan-8-trayek-tol-laut-di-2025`. Verification: `fp v6/fp v5/docs/TolLaut_Jalur_Kapasitas_Harga_Proof.xlsx` |
| Shipping cost per route | **Permenhub PM 7/2017 & Pelindo** | Base Tol Laut tariff Rp 4,543.88/nm/TEU (`https://peraturan.bpk.go.id/Download/260436/PM_7_Tahun_2017.pdf`); domestic 20' FCL handling Rp 750,000/box (Bisnis.com, 21 Sep 2022) |
| Port capacity & cargo throughput | **BPS (*Statistik Transportasi Laut*) & PT Pelindo** | `https://www.bps.go.id`, Tanjung Perak (~22.84M tons imports 2024 + domestic), Makassar (743,321 TEUs 2024), and regional/3T port tiers |
| Commodity price disparity (2024–2025) | **Bapanas, BPS, Kemendag SP2KP, & SHS Daerah** | Retail prices of medium rice, Minyakita, and cement per region |
| Port geographic coordinates | **OpenStreetMap Nominatim API** | Fetched via `scripts/fetch_osm_ports.py` into `data/raw/pelabuhan_osm.csv` (`lat`, `lon`, `osm_id`) |

### Dataset Size, Format, and Fields
Stored in CSV and JSON under `fp v6/fp v5/data/raw/` and `fp v6/fp v5/data/processed/`:
- **`data/processed/ports.csv`** (`39` ports: `7` hub ports + `32` 3T ports):
  - Columns: `port_id, name, city, province, role, lat, lon, osm_id, berth_class, bps_annual_ton_approx, port_capacity_ton_month, rice_price_idr, oil_price_idr, cement_price_idr`
- **`data/processed/route_segments.csv`** (`91` directed route segments from `39` official 2025 Tol Laut routes plus `5` model connectors K-1..K-5; `77` unique directed pairs):
  - Columns: `segment_id, trayek_code, source_id, target_id, vessel_name, vessel_teus, voyages_per_month, capacity_ton_month, distance_km, distance_nm, estimated_cost_million_idr`
- **`data/processed/data_summary.json`**: Automated summary statistics from pre-processing.

### Cleaning & Pre-Processing (`scripts/build_clean_dataset.py`)
1. **Entity Resolution:** Standardized port name variations across agencies (e.g. *Tenau/Kupang* $\to$ `KPG`, *Yos Sudarso/Ambon* $\to$ `AMB`, *Pomako/Timika* $\to$ `PMK`, *Depapre/Jayapura* $\to$ `DPR`) into 3-letter codes with verified OSM Nominatim coordinates.
2. **Loop Expansion into Directed Segments:** Each circular route rotation (e.g. `TPR-FKF-KMN-TUL-TPR`) is expanded into sequential directed edges `(u -> v)`.
3. **Capacity Standardization (tons/month):** Vessel capacity (TEUs) is converted using:
   $$\text{route\_capacity} = \text{TEUs} \times 14\text{ tons/TEU} \times \text{voyages/month}$$
   Parallel routes sharing the same directed pair `(u -> v)` are aggregated during flow graph construction.
4. **Distance & Cost Weights:** Computed via Haversine formula in km and nautical miles ($\text{nm} = \text{km} / 1.852$), plus estimated operating cost per segment.

## 4. How the Graph Is Implemented

### A. Graph Definition
1. **Primary Model — Directed Capacitated Graph + Node Splitting (Network Flow):**
   - **Vertices ($V$):** $39$ ports. To model BPS port loading/unloading capacity alongside Kemenhub vessel capacity, each port $v$ is split (*node splitting*) into $v_{\text{in}} \to v_{\text{out}}$ with capacity `port_capacity_ton_month`.
   - **Edges ($E$):** Directed shipping segments $u_{\text{out}} \to v_{\text{in}}$ weighted by `capacity_ton_month`. Virtual `__SUPER_SOURCE__` ($S$) and `__SUPER_SINK__` ($T$) nodes support multi-origin and multi-destination scenarios.
   - Graph size after node splitting: $80$ vertices (including $S$ and $T$) and $121$ unique directed edges (+ residual back-edges).
2. **Secondary Model — Undirected Weighted Graph (Minimum Spanning Tree):**
   - **Vertices ($V$):** The same $39$ ports.
   - **Edges ($E$):** Undirected sea corridors $\{u, v\}$ weighted by Haversine distance (km / nm) and estimated shipping cost (million IDR). Two modes: all port pairs ($741$ edges) for proposing new feeder routes, and existing Tol Laut corridors ($73$ unique undirected edges).

### B. Data Structures, Algorithms, and Complexity
- **Graph Representation:** Python dictionary adjacency list (`Dict[str, List[_Edge]]`) with reverse edge pointers for the residual graph in Network Flow, and Disjoint Set Union (Union-Find with path compression and union by rank) for MST. Implemented from scratch in `src/graph/`.
- **Algorithm 1 — Edmonds-Karp (BFS Ford-Fulkerson) + Min-Cut Extraction (`src/graph/network_flow.py`):**
  - Finds shortest augmenting paths in the residual graph until saturated, then runs BFS from $S$ on the residual graph to extract the Min-Cut $(S, V \setminus S)$ and classify bottlenecks as **Port (`PORT_BOTTLENECK`)** or **Route (`ROUTE_BOTTLENECK`)**.
  - **Time Complexity:** $O(V \cdot E^2)$ ($< 5\text{ ms}$ in practice for $V=80, E=121$).
  - **Space Complexity:** $O(V + E)$.
- **Algorithm 2 — Kruskal & Prim MST (`src/graph/mst.py`):**
  - Kruskal sorts candidate edges by sea distance and merges components with Union-Find. Prim uses a binary min-heap (`heapq`) for cross-verification.
  - **Time Complexity:** Kruskal $O(E \log E)$, Prim $O((V + E) \log V)$.
  - **Space Complexity:** $O(V + E)$.

## 5. How to Install and Run

### Prerequisites
- Python 3.10+

### Installation & Running the Web App
```bash
git clone https://github.com/OJackO0218/Graph-Theory-Final-Project.git
cd "Graph-Theory-Final-Project/fp v6/fp v5"
pip install -r requirements.txt
python app.py
```
Open a browser and visit **`http://127.0.0.1:5050`**.

### Running Unit Tests & Data Pipeline (Optional)
```bash
# Run all unit tests
python -m unittest discover -s tests -v

# Regenerate processed dataset from data/raw/
python scripts/build_clean_dataset.py

# Re-fetch port coordinates from OpenStreetMap Nominatim
python scripts/fetch_osm_ports.py
```

## 6. Sample Cases (Worked Examples)

All results below are computed directly by `src/graph/` on `data/processed/`.

### Sample Case 1: Surabaya (`TPR`) $\to$ Merauke (`MRK`)
- **Input:** Origin = `["TPR"]`, Target = `["MRK"]`
- **Expected Output:**
  - **Max Flow:** `4,800 ton/bulan`
  - **Augmenting Paths:**
    1. `TPR -> MRK` (Trayek `T-23`, `2,415 ton/bulan`)
    2. `TPR -> SRG -> MRK` (Trayek `H-4` + `T-19`, `2,385 ton/bulan`)
  - **Min-Cut Bottleneck:** `Pelabuhan Merauke` (`PORT_BOTTLENECK`, `4,800 ton/bulan`). Adding `+500 ton/bulan` to Merauke port capacity increases Max Flow by **`+500 ton/bulan`**.

### Sample Case 2: Dual Hub Surabaya + Makassar $\to$ Maluku 3T Cluster
- **Input:** Origin = `["TPR", "MKS"]`, Target = `["TUL", "DBO", "SML", "ELT", "KSR", "MOA"]`
- **Expected Output:**
  - **Max Flow:** `8,000 ton/bulan`
  - **Flow Paths:**
    - `TPR -> KSR` (`1,300 t/bln`)
    - `TPR -> SML` (`2,100 t/bln`)
    - `MKS -> AMB -> TUL` (`3,220 t/bln`)
    - `TPR -> FKF -> KMN -> ELT` (`1,200 t/bln`)
    - `TPR -> FKF -> KMN -> TUL` (`180 t/bln`)
  - **Min-Cut Bottleneck (4 critical points):**
    1. `[ROUTE_BOTTLENECK]` Route `TPR -> SML` (Trayek `T-14`, `2,100 t/bln`; `+500 t/bln` raises Max Flow by **`+400 t/bln`** before hitting Saumlaki port limit `2,500 t/bln`)
    2. `[PORT_BOTTLENECK]` Pelabuhan Tual (`3,400 t/bln`)
    3. `[PORT_BOTTLENECK]` Pelabuhan Wonreli Kisar (`1,300 t/bln`)
    4. `[PORT_BOTTLENECK]` Pelabuhan Elat (`1,200 t/bln`)
- **Visualization:**

![Sample Case 2 Flow Maluku](fp%20v6/fp%20v5/docs/fig3_sample_flow_maluku.png)

### Sample Case 3: Disruption Simulation — Sorong (`SRG`) Closed $\to$ Jayapura (`DPR`)
- **Input:** Origin = `["TPR", "MKS"]`, Target = `["DPR"]`, `disabled_ports = ["SRG"]`
- **Expected Output:**
  - **Baseline (Sorong normal):** `5,200 ton/bulan` (`TPR -> SRG -> DPR` `3,500` + `TPR -> NBR -> BIK -> DPR` `1,700`)
  - **With Sorong closed:** Max Flow drops to **`2,700 ton/bulan`** (`-2,500 ton/bulan`), all supply reroutes via `TPR -> NBR -> BIK -> DPR`, and the bottleneck shifts to **`Pelabuhan Nabire`** (`PORT_BOTTLENECK`, `2,700 ton/bulan`).

### Sample Case 4: Minimum Spanning Tree (`Kruskal` & `Prim`) Across All 39 Ports
- **Input:** Mode = `all_ports`, Algorithm = `Kruskal` (cross-verified with `Prim`)
- **Expected Output:**
  - **Existing Unique Corridor Distance:** `70,890.25 km` (est. cost `16,076.62 million IDR`)
  - **MST Backbone Distance (38 edges, 1 component):** **`9,790.49 km`** (`5,286.46 nm`, est. cost `2,220.32 million IDR`, **`86.2%` distance reduction**)
  - **Top Proposed New Feeder Routes:**
    - `ELT <-> TUL` (Elat Kei Besar $\leftrightarrow$ Tual): `35.93 km` (`19.4 nm`)
    - `TDR <-> WDA` (Tidore $\leftrightarrow$ Weda): `60.72 km` (`32.78 nm`)
    - `NML <-> NMR` (Namlea $\leftrightarrow$ Namrole, P. Buru): `76.07 km` (`41.08 nm`)
    - `GLL <-> JLL` (Galela $\leftrightarrow$ Jailolo, Halmahera): `94.26 km` (`50.89 nm`)
    - `AMB <-> NML` (Ambon $\leftrightarrow$ Namlea): `128.60 km` (`69.44 nm`)
- **Visualization:**

![MST Backbone Comparison](fp%20v6/fp%20v5/docs/fig4_mst_comparison.png)
