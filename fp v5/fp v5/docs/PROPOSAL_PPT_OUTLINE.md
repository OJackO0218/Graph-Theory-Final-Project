# Deliverable 1 — Project Proposal PPT Outline & Speaker Script (Maks. 10 Menit)

Dokumen ini disusun mengikuti **Section 5 (Deliverable 1)** dan **Section 9 (Assessment — Proposal Score)** pada spesifikasi proyek agar seluruh komponen penilaian terpenuhi maksimal.

---

## Struktur 9 Slide (Total Durasi: ~9,5 Menit)

### Slide 1 — Judul & Identitas Kelompok (0:30)
- **Judul:** *Pemodelan Kapasitas Distribusi Bahan Pokok & Identifikasi Bottleneck Jaringan Tol Laut Indonesia Menggunakan Network Flow dan MST*
- **Subjudul:** Aplikasi Berbasis Teori Graf untuk Mengatasi Disparitas Harga di Wilayah 3T
- **Identitas:** Nama Kelompok, Nama Lengkap & NRP seluruh anggota, Mata Kuliah & Kelas.

### Slide 2 — Problem Statement & Why It Matters (1:30) — *[Bobot Rubrik: 20%]*
- **Masalah Nyata:** Harga bahan pokok (beras, minyak goreng, semen) di Indonesia Timur/3T jauh lebih mahal dibanding Pulau Jawa meski sudah ada program Tol Laut.
- **Bukti Angka (2024–2025):**
  - Beras Medium: Jawa Timur **Rp 12.934/kg** vs Merauke **Rp 16.500/kg**, Tual **Rp 17.500/kg**, Asmat **Rp 18.900/kg**.
  - Semen (50 kg eq.): Surabaya **Rp 56.500/sak** vs Sorong **Rp 78.000/sak**, Merauke **Rp 112.500/sak**, Asmat **Rp 135.000/sak**.
- **Untuk Siapa (*For Whom*):** Perencana jaringan trayek Kemenhub (Ditjen Hubla), Kemendag (Gerai Maritim), dan operator logistik (PT PELNI) untuk menentukan prioritas penambahan armada atau perbaikan dermaga pelabuhan.
- **Visual yang Disertakan:** `docs/fig1_price_disparity.png`

### Slide 3 — Data Sources & Pre-Processing (1:15) — *[Bobot Rubrik: 10%]*
- **Empat Sumber Data Publik:**
  1. **Kemenhub / Kemendag Gerai Maritim / PT PELNI:** 26 trayek Tol Laut & penghubung (`H-1`..`H-4`, `T-3`..`T-31`, `K-1`..`K-5`) beserta spesifikasi armada (`KM Logistik Nusantara 1–6` 115–318 TEUs; `KM Kendhaga Nusantara` 100 TEUs).
  2. **BPS *Statistik Transportasi Laut* & Pelindo:** Kapasitas & arus barang pelabuhan (Tanjung Perak ~22,84 jt ton impor 2024 + domestik; Makassar 743.321 TEUs/tahun 2024; kelas dermaga pelabuhan 3T).
  3. **Bapanas / Kemendag SP2KP / SHS Daerah:** Data harga beras, Minyakita, dan semen per wilayah.
  4. **OpenStreetMap Nominatim API:** Koordinat riil (`lat, lon, osm_id`) untuk **39 pelabuhan**.
- **Pembersihan Data (*Cleaning*):**
  - Penyeragaman nama pelabuhan lintas instansi (*Tenau/Kupang* $\to$ `KPG`, *Pomako/Timika* $\to$ `PMK`, *Depapre/Jayapura* $\to$ `DPR`).
  - Konversi loop trayek menjadi segmen berarah `(u -> v)` dan standardisasi kapasitas ke **ton/bulan** ($\text{TEUs} \times 14\text{ ton} \times \text{voyage/bln}$).

### Slide 4 — Initial Data Analysis & First Visualization (1:15) — *[Bobot Rubrik: 20%]*
- **Statistik Dasar Dataset Olahan:**
  - **39 Pelabuhan (Vertex):** 7 Pelabuhan Hub + 32 Pelabuhan 3T (dari Jakarta/Surabaya hingga Merauke/Depapre).
  - **95 Segmen Rute Berarah** (82 pasangan berarah unik, 73 koridor tak berarah unik).
  - **Rata-rata jarak segmen:** `961,3 km` | **Rata-rata kapasitas segmen:** `4.428,6 ton/bulan`.
  - **Rentang harga:** Beras Rp 12.934–18.900/kg (+46%); Semen Rp 56.500–135.000/sak (+139%).
- **Visual yang Disertakan:** `docs/fig2_network_overview.png`

### Slide 5 — Graph Definition: Vertices & Edges (1:15) — *[Bobot Rubrik: 20%]*
- **Model 1 — Directed Capacitated Graph + *Node Splitting* (untuk Network Flow):**
  - **Vertex:** Setiap pelabuhan $v$ dipecah menjadi $v_{\text{in}} \to v_{\text{out}}$ dengan bobot kapasitas bongkar-muat pelabuhan (BPS/Pelindo).
  - **Edge:** Segmen rute kapal berarah $u_{\text{out}} \to v_{\text{in}}$ berbobot kapasitas angkut kapal (ton/bulan dari Kemenhub/PELNI).
  - Menggunakan **Super-Source ($S$)** untuk skenario multi-hub (Surabaya + Makassar) dan **Super-Sink ($T$)** untuk klaster pelabuhan 3T.
- **Model 2 — Undirected Weighted Graph (untuk MST):**
  - **Vertex:** 39 pelabuhan yang sama.
  - **Edge:** Koridor maritim tak berarah $\{u, v\}$ berbobot jarak laut *Haversine* (km / mil laut) dan estimasi biaya operasional.

### Slide 6 — Graph Concept 1: Network Flow & Min-Cut (1:30) — *[Bobot Rubrik: 20%]*
- **Algoritma:** **Edmonds-Karp** ($O(VE^2)$) + BFS pada residual graph untuk ekstraksi **Minimum $s$-$t$ Cut**.
- **Kenapa Spreadsheet/Lookup Gagal?**
  - Jaringan Tol Laut bercabang dan berbagi hub transit (Surabaya & Makassar sama-sama memasok Sorong, Ambon, Fakfak).
  - Teorema **Max-Flow Min-Cut** secara matematis menemukan himpunan titik jenuh (*bottleneck*), baik di **rute kapal** maupun di **pelabuhan** (*node splitting*).
- **Contoh Temuan Awal (`docs/fig3_sample_flow_maluku.png`):**
  - Hub Surabaya+Makassar $\to$ Klaster Maluku 3T menghasilkan **Max Flow = 8.000 ton/bulan** dengan 4 titik Min-Cut: rute `T-14 (TPR->SML)` + kapasitas pelabuhan `Tual`, `Wonreli Kisar`, dan `Elat`.
  - Penambahan +500 ton/bln pada `T-14` menaikkan pasokan +400 ton/bln sebelum tertahan kapasitas dermaga Saumlaki.

### Slide 7 — Graph Concept 2: Minimum Spanning Tree (1:00)
- **Algoritma:** **Kruskal** dengan *Disjoint Set Union* ($O(E \log E)$), diverifikasi silang dengan **Prim** ($O((V+E)\log V)$).
- **Tujuan:** Menghitung struktur tulang punggung (*backbone*) jarak/biaya minimum yang menghubungkan 39 pelabuhan untuk mengevaluasi efisiensi trayek & mengusulkan **rute feeder baru**.
- **Temuan Awal (`docs/fig4_mst_comparison.png`):**
  - Total panjang MST seluruh pelabuhan: **9.790,5 km** (38 sisi), jauh lebih ringkas dibanding akumulasi koridor unik eksisting **70.890,2 km**.
  - Mengusulkan rute *feeder* jarak dekat yang belum terhubung langsung, seperti **Elat $\leftrightarrow$ Tual (35,9 km)** dan **Ambon $\leftrightarrow$ Namlea (128,6 km)**.
- **Keterbatasan yang Diakui (Honest Scope):** MST mengabaikan *draft* kapal dan kapasitas angkut, sehingga dipakai sebagai *baseline* usulan *feeder* baru, bukan pengganti langsung trayek eksisting.

### Slide 8 — Simple UI Mock-up (1:00) — *[Bobot Rubrik: 10%]*
- **Tampilan Aplikasi Web Interaktif (Flask + SVG Peta Nusantara):**
  - **Input (Panel Kiri):** Pilih pelabuhan asal (*single/multi-hub*), pilih pelabuhan tujuan 3T, pilih skenario *What-If* (tutup pelabuhan / tambah kapasitas bongkar-muat / gandakan armada rute).
  - **Output (Tengah & Kanan):** Peta interaktif aliran barang, sorotan **garis & cincin merah untuk Min-Cut Bottleneck**, angka Max Flow & dampak marginal (+500 t/bln), serta mode perbandingan **MST & usulan rute baru**.
- **Visual yang Disertakan:** `docs/fig5_ui_mockup.png`

### Slide 9 — Pembagian Kerja & Timeline Week 13–16 (0:30)
- **Week 13 (25 Nov):** Proposal presentation & revisi bila ada masukan dosen/TA.
- **Week 14 (2 Des):** Progress report (verifikasi penuh data BPS per pelabuhan, penyempurnaan modul What-If, unit test).
- **Week 15 (9 Des):** Pengujian kasus acak & integrasi penuh UI + dokumentasi GitHub.
- **Week 16 (16 Des):** Final demo live aplikasi & penyelesaian repositori publik (`README.md`, `AI_DISCLOSURE.md`).

---

## Panduan Antisipasi Tanya Jawab (Q&A Defense)

1. **Tanya:** *"MST kan untuk graf tak berarah, sementara Network Flow graf berarah. Graf kalian sebenarnya berarah atau tak berarah?"*
   - **Jawab:** Model utama kami adalah **graf berarah berbobot kapasitas** (karena arah pelayaran dan kapasitas kapal mengikuti urutan trayek Kemenhub). Untuk **MST**, kami mengambil proyeksi **graf tak berarah berbobot jarak laut Haversine** antar pelabuhan guna menganalisis efisiensi infrastruktur konektivitas fisik dan mengusulkan rute *feeder* dua arah baru.
2. **Tanya:** *"Kenapa tidak pakai formula Excel saja untuk mencari kapasitas minimum tiap rute?"*
   - **Jawab:** Excel `MIN()` hanya bekerja pada satu jalur lurus tanpa persimpangan. Ketika Surabaya dan Makassar mengirim secara paralel lewat hub bersama seperti Sorong, Ambon, dan Fakfak, kapasitas jalur saling berebut slot bongkar-muat pelabuhan. Hanya **Max-Flow** yang bisa menghitung aliran gabungan optimalnya, dan hanya **Min-Cut** yang membuktikan rute/pelabuhan mana yang menjadi bottleneck.
3. **Tanya:** *"Bagaimana membedakan bottleneck dari kapal kurang vs pelabuhan yang penuh?"*
   - **Jawab:** Dengan teknik **node splitting** ($v_{\text{in}} \to v_{\text{out}}$). Sisi internal membawa kapasitas bongkar-muat pelabuhan (BPS/Pelindo), sedangkan sisi antar-pelabuhan membawa kapasitas armada kapal (Kemenhub). Hasil **Min-Cut** otomatis menunjukkan jenis mana yang jenuh.
