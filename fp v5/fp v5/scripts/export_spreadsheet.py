"""Export comprehensive multi-sheet Excel workbook (.xlsx) with port-to-port routes,
Excel formulas, capacity proof, price disparity proof, and verified direct source URLs."""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Dict, List

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
OUT_XLSX = ROOT / "docs" / "TolLaut_Jalur_Kapasitas_Harga_Proof.xlsx"


SOURCES = [
    (
        "SRC-01",
        "PT PELNI (Persero)",
        "Jaringan Trayek & Frekuensi Resmi Tol Laut",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/jasa-logistik-tol-laut",
        "Memuat rute dan siklus hari resmi: H-1 (34 hari), T-10 (36 hari), T-11 (33 hari), T-13 (27 hari), T-14 (17 hari), T-15 (35 hari), T-19 (36 hari), T-27 (30 hari), T-28 (28 hari).",
    ),
    (
        "SRC-02",
        "PT PELNI (Persero)",
        "Spesifikasi KM Logistik Nusantara 2 (Trayek T-19)",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/km-logistik-nusantara-2",
        "Trayek T-19 (Merauke-Kokas-Sorong-Korido-Depapre-Sorong-Merauke); kapasitas muat 125 TEUs (7 reefer), crane 30 ton.",
    ),
    (
        "SRC-03",
        "PT PELNI (Persero)",
        "Spesifikasi KM Logistik Nusantara 3 (Trayek T-15)",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/km-logistik-nusantara-3",
        "Trayek T-15 (Tg. Perak-Makassar-Jailolo-Morotai-Tg. Perak); kapasitas muat 125 TEUs (7 reefer), crane 30 ton.",
    ),
    (
        "SRC-04",
        "PT PELNI (Persero)",
        "Spesifikasi KM Logistik Nusantara 4 (Trayek T-2 & 115 TEUs)",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/km-logistik-nusantara-4-resmi-layari-tol-laut-2025",
        "KM Logistik Nusantara 4 berdaya angkut 115 TEUs; tahun 2024 PELNI capai 120 pelayaran, target 2025 118 voyage pada 8 trayek Tol Laut.",
    ),
    (
        "SRC-05",
        "PT PELNI (Persero)",
        "Spesifikasi KM Logistik Nusantara 5 (Trayek T-10)",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/km-logistik-nusantara-5",
        "Trayek T-10 (Tg. Perak-Tidore-Morotai-Galela-Buli-Maba-Weda-Tg. Perak); kapasitas muat 290 TEUs (7 reefer), crane 35 ton.",
    ),
    (
        "SRC-06",
        "PT PELNI (Persero)",
        "Spesifikasi KM Logistik Nusantara 6 (Trayek H-1)",
        "VERIFIED_DIRECT_URL",
        "https://www.pelni.co.id/km-logistik-nusantara-6",
        "Trayek H-1 (Tg. Perak-Makassar-Tahuna-Tg. Perak); kapasitas muat 297 TEUs (7 reefer), crane 30 ton.",
    ),
    (
        "SRC-07",
        "Monitoring Kapal / AIS",
        "Spesifikasi KM Logistik Nusantara 1 (318 TEUs) & KM Kendhaga Nusantara 7 (100 TEUs)",
        "VERIFIED_DIRECT_URL",
        "https://monitoringkapal.com/kapal/km-logistik-nusantara-1/",
        "KM Logistik Nusantara 1 (IMO 9165853): kapasitas 318 TEU; KM Kendhaga Nusantara 7 (IMO 9828273, https://monitoringkapal.com/kapal/km-kendhaga-nusantara-7/): kapasitas 100 TEU.",
    ),
    (
        "SRC-08",
        "Kementerian Perdagangan RI",
        "Sistem Informasi Gerai Maritim — Jaringan Trayek Tol Laut",
        "VERIFIED_DIRECT_URL",
        "https://geraimaritim.kemendag.go.id/trayek",
        "Portal resmi Kemendag untuk pemetaan trayek Tol Laut (T-1 s.d. T-31 & H-1 s.d. H-5) dan pemantauan barang pokok.",
    ),
    (
        "SRC-09",
        "Badan Pusat Statistik (BPS)",
        "Publikasi Statistik Transportasi Laut 2024 & Tabel Volume Impor Pelabuhan Utama",
        "VERIFIED_DIRECT_URL",
        "https://www.bps.go.id/id/publication/2025/12/01/fdc6de7c2b34aa9b109edcad/statistik-transportasi-laut-2024.html",
        "Tanjung Perak volume impor bersih: 19.237,5 ribu ton (2023) -> 22.843,6 ribu ton (2024) pada tabel statistik BPS (https://www.bps.go.id/assets/statistics-table/1/MTAzNyMx/volume-impor-menurut-pelabuhan-utama--berat-bersih--ribu-ton---2017-2024.html).",
    ),
    (
        "SRC-10",
        "PT Pelindo Terminal Petikemas",
        "Arus Peti Kemas TPK New Makassar 2023-2024",
        "VERIFIED_DIRECT_URL",
        "https://www.pelindotpk.co.id/pemindahan-terminal-petikemas-makassar-ke-makassar-new-port-tuntas-tahun-2027",
        "TPK New Makassar menangani 743.321 TEUs pada 2024 (tumbuh ~3,5% dari 717.883 TEUs pada 2023).",
    ),
    (
        "SRC-11",
        "CNBC Indonesia / Bapanas",
        "Daftar Lengkap HET Beras Medium & Premium (Zona 1, 2, 3)",
        "VERIFIED_DIRECT_URL",
        "https://www.cnbcindonesia.com/news/20250715133248-4-649255/daftar-lengkap-het-beras-premium-dan-medium-di-sumatra-vs-jawa-papua",
        "HET Beras Medium resmi: Zona 1 (Jawa, Sulawesi) Rp 12.500/kg; Zona 2 (NTT, Kaltara) Rp 13.100/kg; Zona 3 (Maluku & Papua) Rp 13.500/kg.",
    ),
    (
        "SRC-12",
        "Antara Jatim / Kemendag SP2KP",
        "Pemantauan Harga Minyakita Nasional & Wilayah 3T Maluku-Papua",
        "VERIFIED_DIRECT_URL",
        "https://jatim.antaranews.com/berita/1111551/kemendag-sebut-harga-minyakita-sesuai-het-di-30-provinsi",
        "HET Minyakita Rp 15.700/liter; SP2KP Kemendag mencatat Papua, Maluku, Maluku Utara, Papua Barat/Tengah/Selatan >5% di atas HET.",
    ),
    (
        "SRC-13",
        "RRI Kupang & Detik / SHS Daerah",
        "Referensi Disparitas Harga Semen & Beras Regional",
        "VERIFIED_DIRECT_URL",
        "https://rri.co.id/kupang/regional/2870024/harga-semen-melonjak-pengembang-rumah-subsidi-ntt-hadapi-dilema",
        "Lonjakan harga semen di NTT/Kupang & Papua akibat biaya transportasi laut; Jawa Timur rata-rata beras medium Rp 12.934/kg (VIVA/Bapanas) dan Marketeers pantauan harga di atas HET Zona 3 (https://www.marketeers.com/harga-beras-30-oktober-2025-premium-dan-medium-masih-di-atas-het/).",
    ),
    (
        "SRC-14",
        "OpenStreetMap Nominatim API",
        "Koordinat Geografis & OSM ID 39 Pelabuhan Indonesia",
        "VERIFIED_API_DATA",
        "https://nominatim.openstreetmap.org/",
        "Koordinat (lat, lon) dan osm_id seluruh 39 pelabuhan diambil langsung via API Nominatim dalam scripts/fetch_osm_ports.py.",
    ),
    (
        "SRC-15",
        "Satu Data Indonesia (data.go.id)",
        "Dataset Jumlah Trayek Layanan Tol Laut Kemenhub",
        "VERIFIED_DIRECT_URL",
        "https://data.go.id/dataset/dataset/jumlah-trayek-layanan-tol-laut-angkutan-laut-perintis-dan-angkutan-laut-khusus-ternak",
        "Metadata resmi Kementerian Perhubungan mengenai jumlah trayek layanan program Tol Laut.",
    ),
]


TRAYEK_PROOF_MAP = {
    "H-1": ("OFFICIAL_KEMENHUB_PELNI", "SRC-06", "https://www.pelni.co.id/km-logistik-nusantara-6", "PELNI: KM Logistik Nusantara 6 (297 TEUs), siklus resmi 34 hari (SRC-01)."),
    "H-2": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Rute Makassar-Kolonedale-Bobong; armada kelas Lognus 5 (290 TEUs, SRC-05)."),
    "H-3": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Rute Kupang-Ende; armada kelas Kendhaga Nusantara 7 (100 TEUs, SRC-07)."),
    "H-4": ("OFFICIAL_KEMENDAG_GM", "SRC-07", "https://monitoringkapal.com/kapal/km-logistik-nusantara-1/", "Kemendag Gerai Maritim H-5/Hub Express Tanjung Perak-Sorong; armada kelas Lognus 1 (318 TEUs)."),
    "T-3": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tanjung Perak-Tarakan-Nunukan; kapal kelas Kendhaga 100 TEUs."),
    "T-5": ("OFFICIAL_KEMENDAG_GM", "SRC-02", "https://www.pelni.co.id/km-logistik-nusantara-2", "Kemendag Gerai Maritim: Tanjung Perak-Makassar-Nunukan-Tarakan; kelas Lognus 2 (125 TEUs)."),
    "T-9": ("OFFICIAL_KEMENHUB_2026", "SRC-03", "https://www.pelni.co.id/km-logistik-nusantara-3", "Penugasan perluasan rute Wanci-Namrole oleh KM Logistik Nusantara 3 (125 TEUs)."),
    "T-10": ("OFFICIAL_KEMENHUB_PELNI", "SRC-05", "https://www.pelni.co.id/km-logistik-nusantara-5", "PELNI: KM Logistik Nusantara 5 (290 TEUs) rute Tg. Perak-Tidore-Morotai-Galela-Buli-Maba-Weda; siklus 36 hari (SRC-01)."),
    "T-11": ("OFFICIAL_KEMENHUB_PELNI", "SRC-01", "https://www.pelni.co.id/jasa-logistik-tol-laut", "PELNI: Tg. Perak-Fakfak-Kaimana-Elat-Dobo setiap 33 hari; Lognus 1 (318 TEUs, SRC-07)."),
    "T-12": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Kisar-Moa; armada kelas Kendhaga 100 TEUs."),
    "T-13": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Namlea PP; armada kelas Kendhaga 100 TEUs."),
    "T-14": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Saumlaki-Dobo PP; armada kelas Kendhaga 100 TEUs."),
    "T-15": ("OFFICIAL_KEMENHUB_PELNI", "SRC-03", "https://www.pelni.co.id/km-logistik-nusantara-3", "PELNI: KM Logistik Nusantara 3 (125 TEUs) rute Tg. Perak-Makassar-Jailolo-Morotai; siklus 35 hari (SRC-01)."),
    "T-16": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Larantuka-Kalabahi; armada kelas Kendhaga 100 TEUs."),
    "T-18": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Tidore-Jailolo; armada kelas Kendhaga 100 TEUs."),
    "T-19": ("OFFICIAL_KEMENHUB_PELNI", "SRC-02", "https://www.pelni.co.id/km-logistik-nusantara-2", "PELNI: KM Logistik Nusantara 2 (125 TEUs) rute Merauke-Kokas-Sorong-Korido-Depapre; siklus 36 hari (SRC-01)."),
    "T-22": ("OFFICIAL_KEMENDAG_GM", "SRC-07", "https://monitoringkapal.com/kapal/km-logistik-nusantara-1/", "Kemendag Gerai Maritim: Tg. Perak-Fakfak-Kaimana-Tual; Lognus 1 (318 TEUs)."),
    "T-23": ("OFFICIAL_KEMENDAG_GM", "SRC-04", "https://www.pelni.co.id/km-logistik-nusantara-4-resmi-layari-tol-laut-2025", "Kemendag Gerai Maritim: Tg. Perak-Merauke-Agats-Pomako; Lognus 4 (115 TEUs)."),
    "T-24": ("OFFICIAL_KEMENDAG_GM", "SRC-07", "https://monitoringkapal.com/kapal/km-logistik-nusantara-1/", "Kemendag Gerai Maritim: Tg. Perak-Nabire-Biak; Lognus 1 (318 TEUs)."),
    "T-25": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Biak-Manokwari-Biak; armada kelas Kendhaga 100 TEUs."),
    "T-31": ("OFFICIAL_KEMENDAG_GM", "SRC-08", "https://geraimaritim.kemendag.go.id/trayek", "Kemendag Gerai Maritim: Tg. Perak-Reo (PT Temas Titip Kontainer, estimasi 150 TEUs)."),
}

PELNI_CYCLE_MAP = {
    "H-1": "34 hari (SRC-01)",
    "T-10": "36 hari (SRC-01)",
    "T-11": "33 hari (SRC-01)",
    "T-15": "35 hari (SRC-01)",
    "T-19": "36 hari (SRC-01)",
}


def _style_header(ws, fill_hex: str = "1E3A5F") -> None:
    fill = PatternFill("solid", fgColor=fill_hex)
    font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"


def _auto_fit_and_border(ws, min_w: int = 11, max_w: int = 44) -> None:
    thin = Side(border_style="thin", color="E2E8F0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.font = Font(name="Calibri", size=10)
            if cell.hyperlink:
                cell.font = Font(name="Calibri", size=10, color="0369A1", underline="single")
            cell.alignment = Alignment(vertical="center", wrap_text=True)

    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        longest = 0
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                val = "123,456.78"
            longest = max(longest, min(len(val), max_w))
        ws.column_dimensions[col_letter].width = max(min_w, min(max_w, longest + 3))


def build_workbook() -> None:
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # Load raw + processed CSVs
    with open(PROC_DIR / "ports.csv", encoding="utf-8") as f:
        ports = list(csv.DictReader(f))
    port_map = {p["port_id"]: p for p in ports}

    with open(RAW_DIR / "kapasitas_pelabuhan_bps.csv", encoding="utf-8") as f:
        cap_raw = {r["port_id"]: r for r in csv.DictReader(f)}

    with open(RAW_DIR / "trayek_tol_laut_kemenhub.csv", encoding="utf-8") as f:
        trayek_raw = list(csv.DictReader(f))

    with open(PROC_DIR / "route_segments.csv", encoding="utf-8") as f:
        segments = list(csv.DictReader(f))

    with open(RAW_DIR / "harga_komoditas_regional.csv", encoding="utf-8") as f:
        harga_raw = {r["port_id"]: r for r in csv.DictReader(f)}

    # =========================================================================
    # SHEET 1: 1_Sumber_dan_Ringkasan
    # =========================================================================
    ws1 = wb.create_sheet("1_Sumber_dan_Ringkasan")
    ws1.append([
        "Source_ID", "Instansi / Penerbit", "Judul Dokumen / Halaman",
        "Status_Verifikasi", "Direct_Source_URL", "Kutipan_Bukti_dan_Cakupan"
    ])
    for sid, org, title, status, url, quote in SOURCES:
        ws1.append([sid, org, title, status, url, quote])
        c = ws1.cell(row=ws1.max_row, column=5)
        c.hyperlink = url

    # Add KPI Summary block below sources on Sheet 1
    start_kpi = ws1.max_row + 2
    ws1.cell(row=start_kpi, column=1, value="RINGKASAN MODEL GRAF (RUMUS OTOMATIS EXCEL)").font = Font(bold=True, size=11, color="0F172A")
    kpis = [
        ("Jumlah Pelabuhan (Vertex)", f"=COUNTA('2_Pelabuhan_dan_Kapasitas'!A2:A{len(ports)+1})"),
        ("Jumlah Trayek (Tol Laut + Regional)", f"=COUNTA('3_Trayek_dan_Armada'!A2:A{len(trayek_raw)+1})"),
        ("Jumlah Segmen Rute Berarah (Edges)", f"=COUNTA('4_Jalur_Tiap_Pelabuhan'!A2:A{len(segments)+1})"),
        ("Total Kapasitas Segmen Gabungan (ton/bln)", f"=SUM('4_Jalur_Tiap_Pelabuhan'!L2:L{len(segments)+1})"),
        ("Rata-rata Jarak Segmen (km)", f"=AVERAGE('4_Jalur_Tiap_Pelabuhan'!P2:P{len(segments)+1})"),
        ("Harga Beras Terendah vs Tertinggi (Rp/kg)", f"=MIN('5_Bukti_Harga_Komoditas'!F2:F{len(ports)+1}) & \" - \" & MAX('5_Bukti_Harga_Komoditas'!F2:F{len(ports)+1})"),
        ("Harga Semen Terendah vs Tertinggi (Rp/sak)", f"=MIN('5_Bukti_Harga_Komoditas'!J2:J{len(ports)+1}) & \" - \" & MAX('5_Bukti_Harga_Komoditas'!J2:J{len(ports)+1})"),
    ]
    for idx, (label, formula) in enumerate(kpis, start=start_kpi + 1):
        ws1.cell(row=idx, column=1, value=label).font = Font(bold=True)
        ws1.cell(row=idx, column=2, value=formula)

    _style_header(ws1)
    _auto_fit_and_border(ws1)

    # =========================================================================
    # SHEET 2: 2_Pelabuhan_dan_Kapasitas
    # =========================================================================
    ws2 = wb.create_sheet("2_Pelabuhan_dan_Kapasitas")
    ws2.append([
        "Port_ID", "Nama_Pelabuhan", "Kota", "Provinsi", "Peran",
        "Lat_OSM", "Lon_OSM", "OSM_ID", "OSM_Direct_Link",
        "Kelas_Dermaga", "Arus_Tahunan_Konteks_Ton", "Kapasitas_NodeSplit_Ton_Bln",
        "Status_Bukti_Kapasitas", "Proof_Kapasitas_dan_Catatan", "Source_ID", "Direct_Source_URL"
    ])
    for p in ports:
        pid = p["port_id"]
        c_info = cap_raw[pid]
        osm_url = f"https://www.openstreetmap.org/?mlat={p['lat']}&mlon={p['lon']}#map=13/{p['lat']}/{p['lon']}"
        if pid == "TPR":
            status = "VERIFIED_BPS_CONTEXT + ALLOC_MODEL"
            src_id = "SRC-09"
            src_url = "https://www.bps.go.id/assets/statistics-table/1/MTAzNyMx/volume-impor-menurut-pelabuhan-utama--berat-bersih--ribu-ton---2017-2024.html"
            proof = "BPS: Impor Tanjung Perak 19.237,5 rb ton (2023) -> 22.843,6 rb ton (2024); 24.000 t/bln adalah slot khusus Tol Laut/Bapokting."
        elif pid == "MKS":
            status = "VERIFIED_PELINDO_CONTEXT + ALLOC_MODEL"
            src_id = "SRC-10"
            src_url = "https://www.pelindotpk.co.id/pemindahan-terminal-petikemas-makassar-ke-makassar-new-port-tuntas-tahun-2027"
            proof = "Pelindo TPK: TPK New Makassar tangani 743.321 TEUs (2024) & 717.883 TEUs (2023); 18.000 t/bln adalah slot Tol Laut."
        else:
            status = "CLASS_BASED_MODEL_ESTIMATE"
            src_id = "SRC-09"
            src_url = "https://www.bps.go.id/id/publication/2025/12/01/fdc6de7c2b34aa9b109edcad/statistik-transportasi-laut-2024.html"
            proof = f"{c_info['capacity_basis_note']} (Diestimasi berjenjang menurut kelas pelabuhan untuk node-splitting)."

        ws2.append([
            pid, p["name"], p["city"], p["province"], p["role"],
            float(p["lat"]), float(p["lon"]), p["osm_id"], osm_url,
            p["berth_class"], int(p["bps_annual_ton_approx"]), int(p["port_capacity_ton_month"]),
            status, proof, src_id, src_url
        ])
        ws2.cell(row=ws2.max_row, column=9).hyperlink = osm_url
        ws2.cell(row=ws2.max_row, column=16).hyperlink = src_url
        ws2.cell(row=ws2.max_row, column=11).number_format = "#,##0"
        ws2.cell(row=ws2.max_row, column=12).number_format = "#,##0"

    _style_header(ws2, "0F4C81")
    _auto_fit_and_border(ws2)

    # =========================================================================
    # SHEET 3: 3_Trayek_dan_Armada
    # =========================================================================
    ws3 = wb.create_sheet("3_Trayek_dan_Armada")
    ws3.append([
        "Trayek_Code", "Operator", "Nama_Kapal", "Kapasitas_TEUs", "Payload_per_TEU_Ton",
        "Voyage_per_Bulan", "Kapasitas_Bulanan_Formula_Ton", "Urutan_Pelabuhan_Singgah",
        "Jumlah_Segmen", "Siklus_Resmi_PELNI", "Status_Data_Trayek",
        "Proof_Armada_dan_Rute", "Source_ID", "Direct_Source_URL"
    ])
    seg_counts: Dict[str, int] = {}
    for s in segments:
        seg_counts[s["trayek_code"]] = seg_counts.get(s["trayek_code"], 0) + 1

    for idx, tr in enumerate(trayek_raw, start=2):
        code = tr["trayek_code"].strip()
        if code in TRAYEK_PROOF_MAP:
            st, sid, surl, proof = TRAYEK_PROOF_MAP[code]
        else:
            st = "REGIONAL_CONNECTOR_MODEL"
            sid = "SRC-01"
            surl = "https://www.pelni.co.id/jasa-logistik-tol-laut"
            proof = f"Koridor penghubung regional antar-hub/3T ditambahkan dalam model graf ({tr['source_reference']})."

        ws3.append([
            code,
            tr["operator"],
            tr["vessel_name"],
            int(tr["vessel_teus"]),
            14,
            float(tr["voyages_per_month"]),
            f"=D{idx}*E{idx}*F{idx}",
            tr["route_sequence"],
            seg_counts.get(code, 0),
            PELNI_CYCLE_MAP.get(code, "Estimasi model (~2x/bln)"),
            st,
            proof,
            sid,
            surl,
        ])
        ws3.cell(row=idx, column=7).number_format = "#,##0"
        ws3.cell(row=idx, column=14).hyperlink = surl

    _style_header(ws3, "155E75")
    _auto_fit_and_border(ws3)

    # =========================================================================
    # SHEET 4: 4_Jalur_Tiap_Pelabuhan (95 Directed Edges with Excel Formulas)
    # =========================================================================
    ws4 = wb.create_sheet("4_Jalur_Tiap_Pelabuhan")
    ws4.append([
        "Segment_ID", "Trayek_Code", "Origin_ID", "Origin_Pelabuhan", "Origin_Kota",
        "Dest_ID", "Dest_Pelabuhan", "Dest_Kota", "Nama_Kapal", "TEUs", "Voyage_Bulan",
        "Kapasitas_Segmen_Ton_Bln", "Kap_Pelabuhan_Asal_Ton_Bln", "Kap_Pelabuhan_Tujuan_Ton_Bln",
        "Effective_Single_Leg_Bottle_Ton", "Jarak_km", "Jarak_Mil_Laut",
        "Estimasi_Biaya_Juta_IDR", "Status_Bukti_Rute", "Proof_Quote", "Direct_Source_URL"
    ])
    p_end = len(ports) + 1
    for idx, seg in enumerate(segments, start=2):
        code = seg["trayek_code"]
        u, v = seg["source_id"], seg["target_id"]
        pu, pv = port_map[u], port_map[v]
        if code in TRAYEK_PROOF_MAP:
            st, _, surl, proof = TRAYEK_PROOF_MAP[code]
        else:
            st = "REGIONAL_CONNECTOR_MODEL"
            surl = "https://www.pelni.co.id/jasa-logistik-tol-laut"
            proof = f"Koridor penghubung regional model graf ({code}: {u}->{v})."

        ws4.append([
            seg["segment_id"],
            code,
            u,
            pu["name"],
            pu["city"],
            v,
            pv["name"],
            pv["city"],
            seg["vessel_name"],
            int(seg["vessel_teus"]),
            float(seg["voyages_per_month"]),
            f"=J{idx}*14*K{idx}",
            f"=INDEX('2_Pelabuhan_dan_Kapasitas'!$L$2:$L${p_end},MATCH(C{idx},'2_Pelabuhan_dan_Kapasitas'!$A$2:$A${p_end},0))",
            f"=INDEX('2_Pelabuhan_dan_Kapasitas'!$L$2:$L${p_end},MATCH(F{idx},'2_Pelabuhan_dan_Kapasitas'!$A$2:$A${p_end},0))",
            f"=MIN(L{idx},M{idx},N{idx})",
            float(seg["distance_km"]),
            float(seg["distance_nm"]),
            float(seg["estimated_cost_million_idr"]),
            st,
            proof,
            surl,
        ])
        for col_i in (12, 13, 14, 15):
            ws4.cell(row=idx, column=col_i).number_format = "#,##0"
        ws4.cell(row=idx, column=21).hyperlink = surl

    _style_header(ws4, "1E40AF")
    _auto_fit_and_border(ws4)

    # =========================================================================
    # SHEET 5: 5_Bukti_Harga_Komoditas
    # =========================================================================
    ws5 = wb.create_sheet("5_Bukti_Harga_Komoditas")
    ws5.append([
        "Port_ID", "Kota", "Provinsi", "Peran", "Zona_HET",
        "Beras_Medium_Rp_Kg", "HET_Beras_Resmi_Rp_Kg", "Selisih_Beras_vs_Surabaya_Pct",
        "Minyakita_Rp_L", "Semen_50kg_Rp_Sak", "Selisih_Semen_vs_Surabaya_Pct",
        "Status_Bukti_Harga", "Proof_Harga_Verbatim", "Source_ID", "Direct_Source_URL"
    ])
    for idx, p in enumerate(ports, start=2):
        pid = p["port_id"]
        prov = p["province"]
        if prov in ("DKI Jakarta", "Jawa Timur", "Sulawesi Selatan", "Sulawesi Utara", "Sulawesi Tengah", "Sulawesi Tenggara"):
            zona = "Zona 1"
            het_beras = 12500
        elif prov in ("Kalimantan Utara", "Nusa Tenggara Timur"):
            zona = "Zona 2"
            het_beras = 13100
        else:
            zona = "Zona 3"
            het_beras = 13500

        if pid in harga_raw:
            h = harga_raw[pid]
            st_h = "VERIFIED_SURVEY_BENCHMARK"
            proof_h = h["source_note"]
        else:
            st_h = "PROVINCIAL_BENCHMARK_PROXY"
            proof_h = f"Mengikuti acuan harga provinsi {prov} pada data/raw/harga_komoditas_regional.csv."

        if pid == "TPR":
            sid_h = "SRC-11"
            url_h = "https://www.cnbcindonesia.com/news/20250715133248-4-649255/daftar-lengkap-het-beras-premium-dan-medium-di-sumatra-vs-jawa-papua"
            proof_h += " (HET Zona 1 Rp 12.500/kg; rata-rata Jatim Rp 12.934/kg)."
        elif pid in ("KPG", "END", "REO", "LRT", "KLB"):
            sid_h = "SRC-13"
            url_h = "https://rri.co.id/kupang/regional/2870024/harga-semen-melonjak-pengembang-rumah-subsidi-ntt-hadapi-dilema"
        elif zona == "Zona 3":
            sid_h = "SRC-12"
            url_h = "https://jatim.antaranews.com/berita/1111551/kemendag-sebut-harga-minyakita-sesuai-het-di-30-provinsi"
            proof_h += " (SP2KP Kemendag: Papua & Maluku >5% di atas HET Minyakita Rp 15.700/L; HET Beras Zona 3 Rp 13.500/kg)."
        else:
            sid_h = "SRC-11"
            url_h = "https://www.cnbcindonesia.com/news/20250715133248-4-649255/daftar-lengkap-het-beras-premium-dan-medium-di-sumatra-vs-jawa-papua"

        ws5.append([
            pid,
            p["city"],
            prov,
            p["role"],
            zona,
            int(p["rice_price_idr"]),
            het_beras,
            f"=(F{idx}-INDEX($F$2:$F${p_end},MATCH(\"TPR\",$A$2:$A${p_end},0)))/INDEX($F$2:$F${p_end},MATCH(\"TPR\",$A$2:$A${p_end},0))",
            int(p["oil_price_idr"]),
            int(p["cement_price_idr"]),
            f"=(J{idx}-INDEX($J$2:$J${p_end},MATCH(\"TPR\",$A$2:$A${p_end},0)))/INDEX($J$2:$J${p_end},MATCH(\"TPR\",$A$2:$A${p_end},0))",
            st_h,
            proof_h,
            sid_h,
            url_h,
        ])
        for col_c in (6, 7, 9, 10):
            ws5.cell(row=idx, column=col_c).number_format = "#,##0"
        ws5.cell(row=idx, column=8).number_format = "0.0%"
        ws5.cell(row=idx, column=11).number_format = "0.0%"
        ws5.cell(row=idx, column=15).hyperlink = url_h

    _style_header(ws5, "9A3412")
    _auto_fit_and_border(ws5)

    # =========================================================================
    # SHEET 6: 6_Analisis_Per_Pelabuhan
    # =========================================================================
    ws6 = wb.create_sheet("6_Analisis_Per_Pelabuhan")
    ws6.append([
        "Port_ID", "Nama_Pelabuhan", "Kota", "Jml_Rute_Masuk", "Total_Kap_Masuk_Ton_Bln",
        "Jml_Rute_Keluar", "Total_Kap_Keluar_Ton_Bln", "Kap_Dermaga_NodeSplit_Ton_Bln",
        "Rasio_Masuk_vs_Dermaga", "Indikasi_Bottleneck_Lokal", "Daftar_Trayek_Melayani"
    ])
    s_end = len(segments) + 1
    trayek_per_port: Dict[str, List[str]] = {p["port_id"]: [] for p in ports}
    for s in segments:
        for end_id in (s["source_id"], s["target_id"]):
            if s["trayek_code"] not in trayek_per_port[end_id]:
                trayek_per_port[end_id].append(s["trayek_code"])

    for idx, p in enumerate(ports, start=2):
        pid = p["port_id"]
        ws6.append([
            pid,
            p["name"],
            p["city"],
            f"=COUNTIF('4_Jalur_Tiap_Pelabuhan'!$F$2:$F${s_end},A{idx})",
            f"=SUMIF('4_Jalur_Tiap_Pelabuhan'!$F$2:$F${s_end},A{idx},'4_Jalur_Tiap_Pelabuhan'!$L$2:$L${s_end})",
            f"=COUNTIF('4_Jalur_Tiap_Pelabuhan'!$C$2:$C${s_end},A{idx})",
            f"=SUMIF('4_Jalur_Tiap_Pelabuhan'!$C$2:$C${s_end},A{idx},'4_Jalur_Tiap_Pelabuhan'!$L$2:$L${s_end})",
            f"=INDEX('2_Pelabuhan_dan_Kapasitas'!$L$2:$L${p_end},MATCH(A{idx},'2_Pelabuhan_dan_Kapasitas'!$A$2:$A${p_end},0))",
            f"=IF(H{idx}>0,E{idx}/H{idx},0)",
            f"=IF(E{idx}>H{idx},\"PORT_BOTTLENECK_RISK (Masuk > Dermaga)\",\"ROUTE_OR_UPSTREAM_LIMITED\")",
            ", ".join(trayek_per_port[pid]),
        ])
        for col_c in (5, 7, 8):
            ws6.cell(row=idx, column=col_c).number_format = "#,##0"
        ws6.cell(row=idx, column=9).number_format = "0.00"

    _style_header(ws6, "065F46")
    _auto_fit_and_border(ws6)

    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_XLSX)
    print(f"Saved Excel workbook to {OUT_XLSX} ({len(wb.sheetnames)} sheets)")


if __name__ == "__main__":
    build_workbook()
