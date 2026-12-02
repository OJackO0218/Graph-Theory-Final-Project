# Graph-Theory-Final-Project

## 1. Identity

|    NRP     |           Nama             |
| :--------: |       :------------:       |
| 5025251260 | Aqilah Ibrahim             |
| 5025251161 | Rizqi Arya Kuskhilbyano    |
| 5025251009 | Athar Rozy Rasyidan                    |
| 5025251017 | Wafi Fawwaz Sutisna                    |


## 2. Problem Statement
Prices of staple commodities (rice, cooking oil, sugar) and construction materials (cement) in Eastern Indonesia (Maluku, East Nusa Tenggara, and Papua) are frequently 1.5 - 2 times higher than in Java. While the Indonesian government established the "Tol Laut" (Sea Tollway) program to subsidize maritime logistics, fleet capacity and route allocation often fail to meet the actual demand of remote 3T regions (underdeveloped, border, and outermost areas).

Target Audience:

Ministry of Transportation: They use this to direct public subsidies exclusively to true bottleneck routes rather than wasting budget on routes that already have surplus capacity.
Maritime Fleet Operators (PT Pelni): They use this to deploy the right ship sizes and schedule efficient feeder rotations without wasting fuel on empty return legs.
Local 3T Regency Governments: They use this as evidence to demand specific port dredging and additional feeder ships from the central government to reduce local food inflation.

Why it Matters:

Millions of residents in Eastern Indonesia pay 1.5 to 2 times more for basic necessities like rice and cement compared to Java. While the government spends trillions of rupiah annually on Tol Laut subsidies, funding is often wasted on routes that do not actually restrict total supply. By pinpointing the exact maritime bottlenecks, this project helps ensure food security, lowers regional living costs, and directs public infrastructure budgets to the routes that actually matter.

## 3. Data Explanation

Public Data Sources:
Ministry of Transportation (Kemenhub): 26 Tol Laut & connector routes (H-1..H-4, T-3..T-31, K-1..K-5); fleet specs (KM Logistik Nusantara 115–318 TEUs; Kendhaga 100 TEUs).
BPS & Pelindo: Port throughput context (Tanjung Perak 22.84M t imports 2024; Makassar 743,321 TEUs 2024) + berth capacity tiers
Bapanas / Kemendag SP2KP / PIHPS: Regional retail rice, Minyakita, and cement prices (2024–2025)
OpenStreetMap / Nominatim Geocoding API: Retrieve real lat, lon, and osm_id for all 39 ports


## 4. How The Graph Is Implemented

Graph Modeling: Vertices, Edges & Weights
Vertices (39 Ports + Node Splitting): Each port v is split into v_in -> v_out with capacity = monthly port berth limit (BPS), plus Super-Source S & Super-Sink T.
Directed Capacitated Edges (Flow): 95 shipping legs u_out -> v_in weighted by monthly ship capacity (ton/month).
Undirected Distance Projection (MST): Port pairs weighted by Haversine sea distance (km / nm) & fuel cost index.


## 5. How to Install/Run

## 6. Sample Cases
