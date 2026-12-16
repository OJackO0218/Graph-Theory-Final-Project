# Tol Laut Graph Analyzer: Network Flow & MST Modeling for Indonesia's Maritime Staple-Goods Distribution

## 1. Identity
- **Project Title:** Pemodelan Kapasitas Distribusi Barang Pokok & Identifikasi Bottleneck Jaringan Tol Laut Indonesia Menggunakan Network Flow dan Minimum Spanning Tree
- **Course:** Graph Theory (Final Project — Week 13–16, Nov–Dec 2026)
- **Group Name / Number:** `[Isi Nama/Nomor Kelompok]`
- **Members:**
  1. `[Nama Lengkap Anggota 1]` — `[NRP]`
  2. `[Nama Lengkap Anggota 2]` — `[NRP]`
  3. `[Nama Lengkap Anggota 3]` — `[NRP]`
- **Class:** `[Isi Kelas]`

---

## 2. Problem Statement
Harga barang kebutuhan pokok dan penting (beras, minyak goreng, semen) di wilayah Indonesia Timur dan daerah **3T (Tertinggal, Terdepan, Terluar, dan Perbatasan)** jauh lebih tinggi dibandingkan di Pulau Jawa. Berdasarkan pemantauan Bapanas, BPS, Kemendag SP2KP, dan Standar Harga Satuan (SHS) daerah (2024–2025):
- **Beras medium:** Rp 12.934/kg (Jawa Timur) vs Rp 16.500/kg (Merauke), Rp 17.500/kg (Tual), hingga Rp 18.900/kg (Asmat/Papua Tengah).
- **Semen (ekuivalen 50 kg/sak):** Rp 56.500/sak (Surabaya) vs Rp 78.000/sak (Sorong), Rp 112.500/sak (Merauke), hingga Rp 135.000/sak (Asmat).

Program **Tol Laut** (Kementerian Perhubungan) mengoperasikan puluhan trayek kapal kargo bersubsidi untuk menekan disparitas ini. Proyek ini membangun aplikasi analitik berbasis **Teori Graf** untuk perencana logistik maritim dan pengambil kebijakan guna menjawab dua pertanyaan utama:
1. **Berapa kapasitas maksimal (ton/bulan) pasokan yang dapat dikirim** dari pelabuhan hub asal (Tanjung Perak/Surabaya, Makassar) menuju pelabuhan 3T, dan **rute kapal atau pelabuhan mana yang menjadi bottleneck** (*Max-Flow Min-Cut*)?
2. **Bagaimana struktur jaringan pengumpan (*feeder*) termurah** untuk menghubungkan seluruh pelabuhan guna mengusulkan rute baru yang lebih efisien (*Minimum Spanning Tree*)?

### Mengapa Spreadsheet / Sort / Lookup Tidak Bisa Menjawab Ini?
Pada rantai lurus tunggal, spreadsheet cukup memakai `MIN()`. Namun jaringan Tol Laut bersifat **bercabang dan saling berbagi hub transit** (misalnya Tanjung Perak dan Makassar sama-sama memasok rute menuju Sorong, Ambon, Fakfak, dan Merauke secara paralel). Spreadsheet tidak dapat menghitung alokasi aliran bercabang secara simultan, tidak dapat membedakan kemacetan akibat **kapasitas armada rute** vs **kapasitas bongkar-muat pelabuhan**, dan tidak memiliki padanan teorema **Max-Flow Min-Cut** untuk menjamin titik mana saja yang jika ditambah kapasitasnya benar-benar meningkatkan pengiriman ke tujuan.

---

## 3. Data Explanation

### Sumber Data Publik
| Komponen Data | Sumber | Akses / Referensi |
| :--- | :--- | :--- |
| Daftar pelabuhan, rute, & trayek Tol Laut | **Keputusan Dirjen Hubla: Jaringan Trayek Tol Laut TA 2025 / PT PELNI** | `https://ppid.kemendagri.go.id/storage/dokumen/9Wi9OZXIJ1mzvL61FGwmtFSVZddnHjhbvDLeIe6A.pdf` (39 trayek resmi 2025); penugasan kapal Pelni 2025: `https://industri.kontan.co.id/news/pelni-jalankan-penugasan-8-trayek-tol-laut-di-2025`. Rincian & status verifikasi tiap baris: `docs/TolLaut_Jalur_Kapasitas_Harga_Proof.xlsx` |
| Biaya pengiriman per rute | **Permenhub PM 7/2017 & Pelindo** | Tarif dasar Tol Laut Rp 4.543,88/mil/TEU (`https://peraturan.bpk.go.id/Download/260436/PM_7_Tahun_2017.pdf`); bongkar muat peti kemas domestik 20' FCL Rp 750.000/box (Bisnis.com, 21 Sep 2022) |
| Kapasitas & arus barang pelabuhan | **BPS (*Statistik Transportasi Laut*) & PT Pelindo** | `https://www.bps.go.id`, data arus barang & peti kemas Pelabuhan Tanjung Perak (~22,84 jt ton impor 2024 + domestik), Makassar (743.321 TEUs 2024), dan kelas pelabuhan regional/3T |
| Disparitas harga barang pokok (2024–2025) | **Bapanas, BPS, Kemendag SP2KP, & SHS Daerah** | Harga eceran beras medium, Minyakita, dan semen per wilayah |
| Koordinat geografis pelabuhan | **OpenStreetMap Nominatim API** | Diambil langsung via `scripts/fetch_osm_ports.py` ke `data/raw/pelabuhan_osm.csv` (menyimpan `lat`, `lon`, `osm_id`) |

### Ukuran, Format, dan Kolom Dataset
Dataset tersimpan dalam format CSV dan JSON pada folder `data/raw/` dan `data/processed/`:
- **`data/processed/ports.csv`** (`39` baris pelabuhan: `7` pelabuhan hub + `32` pelabuhan 3T):
  - Kolom: `port_id, name, city, province, role, lat, lon, osm_id, berth_class, bps_annual_ton_approx, port_capacity_ton_month, rice_price_idr, oil_price_idr, cement_price_idr`
- **`data/processed/route_segments.csv`** (`91` segmen rute berarah dari `39` trayek resmi Tol Laut 2025 — 25 di antaranya menyinggahi ≥2 pelabuhan model — ditambah `5` konektor model K-1..K-5 yang bukan trayek resmi; `77` pasangan berarah unik):
  - Kolom: `segment_id, trayek_code, source_id, target_id, vessel_name, vessel_teus, voyages_per_month, capacity_ton_month, distance_km, distance_nm, estimated_cost_million_idr`
- **`data/processed/data_summary.json`**: Statistik ringkas otomatis hasil *pre-processing*.

### Pembersihan & Pre-Processing (`scripts/build_clean_dataset.py`)
1. **Penyelarasan kode pelabuhan (Entity Resolution):** Menyeragamkan variasi penamaan pelabuhan antar sumber (mis. *Tenau/Kupang*, *Yos Sudarso/Ambon*, *Pomako/Timika*, *Depapre/Jayapura*) menjadi kode 3 huruf (`KPG`, `AMB`, `PMK`, `DPR`) dengan koordinat terverifikasi dari OSM Nominatim (`osm_id`).
2. **Ekspansi rute melingkar (*loop*) menjadi segmen berarah:** Setiap urutan singgah trayek (mis. `TPR-FKF-KMN-TUL-TPR`) dipecah menjadi pasangan sisi berarah berurutan `(u -> v)`.
3. **Standardisasi kapasitas ke ton/bulan:** Kapasitas kapal (TEUs) dikonversi ke ton/bulan dengan rumus:
   $$\text{kapasitas\_rute} = \text{TEUs} \times 14\text{ ton/TEU} \times \text{voyage/bulan}$$
   Bila dua atau lebih trayek melewati pasangan pelabuhan berarah yang sama `(u -> v)`, kapasitasnya dijumlahkan saat konstruksi graf aliran.
4. **Perhitungan bobot jarak & biaya:** Jarak dihitung menggunakan rumus *Haversine* dalam kilometer dan mil laut ($\text{nm} = \text{km} / 1.852$), serta estimasi indeks biaya operasional pelayaran per segmen.

---

## 4. How the Graph Is Implemented

### A. Definisi Graf
1. **Model Utama — Directed Capacitated Graph + Node Splitting (Network Flow):**
   - **Vertex ($V$):** $39$ pelabuhan. Untuk memodelkan kapasitas bongkar-muat pelabuhan dari BPS secara bersamaan dengan kapasitas kapal dari Kemenhub, setiap pelabuhan $v$ dipecah (*node splitting*) menjadi dua simpul internal: $v_{\text{in}} \to v_{\text{out}}$ dengan kapasitas sebesar `port_capacity_ton_month`.
   - **Edge ($E$):** Segmen pelayaran berarah $u_{\text{out}} \to v_{\text{in}}$ berbobot kapasitas (`capacity_ton_month`). Untuk skenario multi-asal / multi-tujuan, digunakan simpul virtual `__SUPER_SOURCE__` ($S$) dan `__SUPER_SINK__` ($T$).
   - Ukuran graf hasil *node splitting*: $80$ simpul (termasuk $S$ dan $T$) dan $121$ sisi berarah unik (+ sisi balik residual).
2. **Model Kedua — Undirected Weighted Graph (Minimum Spanning Tree):**
   - **Vertex ($V$):** $39$ pelabuhan yang sama.
   - **Edge ($E$):** Koridor laut tak berarah $\{u, v\}$ dengan bobot jarak *Haversine* (km / mil laut) dan estimasi biaya pelayaran (juta IDR). Tersedia dua mode: kandidat seluruh pasangan pelabuhan ($741$ sisi) untuk mengusulkan rute *feeder* baru, dan koridor Tol Laut eksisting ($73$ sisi tak berarah unik).

### B. Struktur Data, Algoritma, dan Kompleksitas
- **Representasi Graf:** *Adjacency list* berbasis dictionary Python (`Dict[str, List[_Edge]]`) dengan indeks sisi balik (*reverse edge pointer*) untuk residual graph pada Network Flow, serta *Disjoint Set Union (Union-Find)* dengan *path compression* dan *union by rank* untuk MST. Semua algoritma diimplementasikan langsung di `src/graph/`.
- **Algoritma 1 — Edmonds-Karp (BFS Ford-Fulkerson) + Ekstraksi Min-Cut (`src/graph/network_flow.py`):**
  - Mencari *augmenting path* terpendek pada *residual graph* hingga tidak ada jalur tersisa, lalu melakukan BFS pada *residual graph* dari $S$ untuk memperoleh himpunan sisi *Min-Cut* $(S, V \setminus S)$ dan mengklasifikasikan apakah bottleneck berasal dari **Pelabuhan (`PORT_BOTTLENECK`)** atau **Rute Kapal (`ROUTE_BOTTLENECK`)**.
  - **Kompleksitas Waktu:** $O(V \cdot E^2)$ (dalam praktik sangat cepat, $< 5\text{ ms}$ untuk $V=80, E=121$).
  - **Kompleksitas Ruang:** $O(V + E)$.
- **Algoritma 2 — Kruskal & Prim MST (`src/graph/mst.py`):**
  - Kruskal mengurutkan seluruh kandidat sisi berdasarkan jarak laut, lalu menggabungkan komponen dengan *Union-Find*. Prim menggunakan *binary min-heap* (`heapq`) sebagai verifikasi silang.
  - **Kompleksitas Waktu:** Kruskal $O(E \log E)$, Prim $O((V + E) \log V)$.
  - **Kompleksitas Ruang:** $O(V + E)$.

---

## 5. How to Install and Run

### Prasyarat
- Python 3.10+ (diuji pada Python 3.15.2)

### Langkah Instalasi & Menjalankan Aplikasi Web
```bash
git clone <URL-REPOSITORY-ANDA>
cd tol-laut-graph
pip install -r requirements.txt
python app.py
```
Buka browser dan kunjungi **`http://127.0.0.1:5050`**.

### Menjalankan Unit Test & Pipeline Data (Opsional)
```bash
# Menjalankan seluruh unit test (algoritma & dataset riil)
python -m unittest discover -s tests -v

# Meregenerasi dataset olahan dari data/raw/
python scripts/build_clean_dataset.py

# Mengambil ulang koordinat pelabuhan dari OpenStreetMap Nominatim (opsional, butuh internet)
python scripts/fetch_osm_ports.py
```

---

## 6. Sample Cases (Worked Examples)

Seluruh hasil di bawah ini dihitung langsung oleh mesin graf (`src/graph/`) menggunakan dataset riil pada `data/processed/`.

### Sample Case 1: Surabaya (`TPR`) $\to$ Merauke (`MRK`)
- **Input:** Origin = `["TPR"]`, Target = `["MRK"]`
- **Expected Output:**
  - **Max Flow:** `4,800 ton/bulan`
  - **Jalur Aliran (Augmenting Paths):**
    1. `TPR -> MRK` (Trayek `T-23`, `2,415 ton/bulan`)
    2. `TPR -> SRG -> MRK` (Trayek `H-4` + `T-19`, `2,385 ton/bulan`)
  - **Min-Cut Bottleneck:** `Pelabuhan Merauke` (`PORT_BOTTLENECK`, kapasitas bongkar-muat `4,800 ton/bulan`). Penambahan `+500 ton/bulan` pada kapasitas bongkar-muat Pelabuhan Merauke menaikkan Max Flow sebesar **`+500 ton/bulan`**.

### Sample Case 2: Dual Hub Surabaya + Makassar $\to$ Klaster Maluku 3T
- **Input:** Origin = `["TPR", "MKS"]`, Target = `["TUL", "DBO", "SML", "ELT", "KSR", "MOA"]`
- **Expected Output:**
  - **Max Flow:** `8,000 ton/bulan`
  - **Jalur Aliran:**
    - `TPR -> KSR` (`1,300 t/bln`)
    - `TPR -> SML` (`2,100 t/bln`)
    - `MKS -> AMB -> TUL` (`3,220 t/bln`)
    - `TPR -> FKF -> KMN -> ELT` (`1,200 t/bln`)
    - `TPR -> FKF -> KMN -> TUL` (`180 t/bln`)
  - **Min-Cut Bottleneck (4 titik kritis gabungan rute & pelabuhan):**
    1. `[ROUTE_BOTTLENECK]` Rute `TPR -> SML` (Trayek `T-14`, kap. `2,100 t/bln`; jika ditambah `+500 t/bln` $\to$ Max Flow naik **`+400 t/bln`** sebelum tertahan batas dermaga Saumlaki `2,500 t/bln`)
    2. `[PORT_BOTTLENECK]` Pelabuhan Tual (`3,400 t/bln`)
    3. `[PORT_BOTTLENECK]` Pelabuhan Wonreli Kisar (`1,300 t/bln`)
    4. `[PORT_BOTTLENECK]` Pelabuhan Elat (`1,200 t/bln`)
- **Visualisasi:**

![Sample Case 3 Flow Maluku](docs/fig3_sample_flow_maluku.png)

### Sample Case 3: Simulasi Gangguan (*Disruption*) — Pelabuhan Sorong (`SRG`) Tutup $\to$ Jayapura (`DPR`)
- **Input:** Origin = `["TPR", "MKS"]`, Target = `["DPR"]`, `disabled_ports = ["SRG"]`
- **Expected Output:**
  - **Baseline (Sorong normal):** `5,200 ton/bulan` (via `TPR -> SRG -> DPR` `3,500` + `TPR -> NBR -> BIK -> DPR` `1,700`)
  - **Saat Sorong ditutup (`SRG` disabled):** Max Flow turun drastis menjadi **`2,700 ton/bulan`** (`-2,500 ton/bulan`), seluruh pasokan dialihkan lewat rute selatan-utara `TPR -> NBR -> BIK -> DPR`, dan bottleneck bergeser ke **`Pelabuhan Nabire`** (`PORT_BOTTLENECK`, `2,700 ton/bulan`).

### Sample Case 4: Minimum Spanning Tree (`Kruskal` & `Prim`) Seluruh 39 Pelabuhan
- **Input:** Mode = `all_ports`, Algoritma = `Kruskal` (diverifikasi silang dengan `Prim`)
- **Expected Output:**
  - **Total Jarak Koridor Unik Eksisting:** `70,890.25 km` (estimasi biaya `16,076.62 juta IDR`)
  - **Total Jarak MST Backbone (38 sisi, 1 komponen terhubung):** **`9,790.49 km`** (`5,286.46 mil laut`, estimasi biaya `2,220.32 juta IDR`, **efisiensi jarak `86.2%`** dari total gabungan koridor unik eksisting)
  - **Top Usulan Rute *Feeder* Baru** (sisi MST yang belum terhubung langsung di trayek Tol Laut saat ini):
    - `ELT <-> TUL` (Elat Kei Besar $\leftrightarrow$ Tual): `35.93 km` (`19.4 nm`)
    - `TDR <-> WDA` (Tidore $\leftrightarrow$ Weda): `60.72 km` (`32.78 nm`)
    - `NML <-> NMR` (Namlea $\leftrightarrow$ Namrole, P. Buru): `76.07 km` (`41.08 nm`)
    - `GLL <-> JLL` (Galela $\leftrightarrow$ Jailolo, Halmahera): `94.26 km` (`50.89 nm`)
    - `AMB <-> NML` (Ambon $\leftrightarrow$ Namlea): `128.60 km` (`69.44 nm`)
- **Visualisasi:**

![MST Backbone Comparison](docs/fig4_mst_comparison.png)
