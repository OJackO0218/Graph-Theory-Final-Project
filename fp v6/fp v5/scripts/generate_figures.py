"""Generate clean PNG visualizations for the Proposal PPT (Deliverable 1) and README Sample Cases."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_loader import load_network
from src.graph.mst import compute_kruskal_mst
from src.graph.network_flow import compute_max_flow_min_cut

DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _proj(lat: float, lon: float, x0: int, y0: int, w: int, h: int):
    lon_min, lon_max = 104.5, 142.5
    lat_min, lat_max = -11.8, 5.6
    x = x0 + ((lon - lon_min) / (lon_max - lon_min)) * w
    y = y0 + ((lat_max - lat) / (lat_max - lat_min)) * h
    return int(round(x)), int(round(y))


def generate_price_disparity(net) -> None:
    img = Image.new("RGB", (1280, 680), "#0b1220")
    d = ImageDraw.Draw(img)
    f_title = _font(28, True)
    f_sub = _font(17)
    f_lbl = _font(16, True)
    f_sm = _font(14)

    d.text((48, 30), "Disparitas Harga Barang Pokok: Jawa vs Indonesia Timur (2024–2025)", fill="#e6edf7", font=f_title)
    d.text((48, 68), "Sumber: Bapanas, BPS, Kemendag SP2KP, dan Standar Harga Satuan (SHS) Daerah", fill="#93a6c8", font=f_sub)

    pids = ["TPR", "MKS", "KPG", "AMB", "SRG", "MRK", "TUL", "AGT"]
    ports = [net.ports[p] for p in pids]
    max_rice = max(p.rice_price_idr for p in ports)
    max_cem = max(p.cement_price_idr for p in ports)

    # Left panel: Rice
    d.rounded_rectangle([44, 115, 625, 635], radius=14, fill="#111b2e", outline="#253657", width=2)
    d.text((68, 134), "Beras Medium (Rp / kg)", fill="#38bdf8", font=_font(21, True))
    y = 185
    for p in ports:
        bar_w = int((p.rice_price_idr / max_rice) * 330)
        d.text((68, y), f"{p.city} ({p.port_id})", fill="#e6edf7", font=f_lbl)
        d.rounded_rectangle([240, y + 3, 240 + bar_w, y + 25], radius=6, fill="#38bdf8" if p.is_hub else "#0ea5e9")
        d.text((248 + bar_w, y + 2), f"Rp {p.rice_price_idr:,}".replace(",", "."), fill="#cbd5e1", font=f_sm)
        y += 54

    # Right panel: Cement
    d.rounded_rectangle([655, 115, 1236, 635], radius=14, fill="#111b2e", outline="#253657", width=2)
    d.text((679, 134), "Semen 50kg eq. (Rp / sak)", fill="#f59e0b", font=_font(21, True))
    y = 185
    for p in ports:
        bar_w = int((p.cement_price_idr / max_cem) * 330)
        d.text((679, y), f"{p.city} ({p.port_id})", fill="#e6edf7", font=f_lbl)
        d.rounded_rectangle([850, y + 3, 850 + bar_w, y + 25], radius=6, fill="#f59e0b" if not p.is_hub else "#fbbf24")
        d.text((858 + bar_w, y + 2), f"Rp {p.cement_price_idr:,}".replace(",", "."), fill="#cbd5e1", font=f_sm)
        y += 54

    img.save(DOCS_DIR / "fig1_price_disparity.png")


def _draw_map_base(d: ImageDraw.ImageDraw, title: str, subtitle: str) -> None:
    f_title = _font(26, True)
    f_sub = _font(16)
    f_reg = _font(20, True)
    d.text((40, 24), title, fill="#e6edf7", font=f_title)
    d.text((40, 58), subtitle, fill="#93a6c8", font=f_sub)
    d.rounded_rectangle([36, 95, 1244, 675], radius=14, fill="#0e1729", outline="#253657", width=2)
    for label, lat, lon in [("JAWA", -7.4, 110.0), ("KALIMANTAN", 0.5, 114.5), ("SULAWESI", -1.6, 121.0), ("NTT", -9.3, 121.5), ("MALUKU", -4.7, 129.5), ("PAPUA", -3.9, 137.0)]:
        px, py = _proj(lat, lon, 70, 120, 1140, 520)
        d.text((px, py), label, fill="#1e3154", font=f_reg)


def generate_network_overview(net) -> None:
    img = Image.new("RGB", (1280, 720), "#0b1220")
    d = ImageDraw.Draw(img)
    _draw_map_base(d, "Peta Graf Jaringan Tol Laut Indonesia (39 Pelabuhan, 26 Trayek)", "Koordinat riil OpenStreetMap · Hijau = Pelabuhan Hub, Kuning = Pelabuhan 3T")
    f_sm = _font(12, True)

    seen = set()
    for seg in net.segments:
        k = (seg.source_id, seg.target_id)
        if k in seen:
            continue
        seen.add(k)
        u, v = net.ports[seg.source_id], net.ports[seg.target_id]
        x1, y1 = _proj(u.lat, u.lon, 70, 120, 1140, 520)
        x2, y2 = _proj(v.lat, v.lon, 70, 120, 1140, 520)
        d.line([(x1, y1), (x2, y2)], fill="#2a4770", width=2)

    for p in net.ports.values():
        x, y = _proj(p.lat, p.lon, 70, 120, 1140, 520)
        r = 7 if p.is_hub else 5
        color = "#10b981" if p.is_hub else "#f59e0b"
        d.ellipse([x - r, y - r, x + r, y + r], fill=color, outline="#06101f", width=2)
        d.text((x + 9, y - 7), p.port_id, fill="#cbd5e1", font=f_sm)

    img.save(DOCS_DIR / "fig2_network_overview.png")


def generate_sample_flow_maluku(net) -> None:
    res = compute_max_flow_min_cut(net, ["TPR", "MKS"], ["TUL", "DBO", "SML", "ELT", "KSR", "MOA"])
    img = Image.new("RGB", (1280, 720), "#0b1220")
    d = ImageDraw.Draw(img)
    _draw_map_base(
        d,
        f"Sample Case 3: Hub Surabaya + Makassar -> Maluku 3T (Max Flow = {res.max_flow_ton_month:,} ton/bln)",
        "Garis & cincin merah = Min-Cut Bottleneck (Rute T-14 TPR->SML + Kapasitas Pelabuhan KSR, TUL, ELT)",
    )
    f_sm = _font(12, True)
    f_box = _font(15)

    for ef in res.edge_flows:
        u, v = net.ports[ef.source_id], net.ports[ef.target_id]
        x1, y1 = _proj(u.lat, u.lon, 70, 120, 1140, 520)
        x2, y2 = _proj(v.lat, v.lon, 70, 120, 1140, 520)
        if ef.is_min_cut:
            d.line([(x1, y1), (x2, y2)], fill="#f43f5e", width=4)
        elif ef.flow_ton > 0:
            d.line([(x1, y1), (x2, y2)], fill="#38bdf8", width=3)
        else:
            d.line([(x1, y1), (x2, y2)], fill="#1c2d48", width=1)

    cut_ports = {m.source_id for m in res.min_cut_items if m.kind == "PORT_BOTTLENECK"}
    for p in net.ports.values():
        x, y = _proj(p.lat, p.lon, 70, 120, 1140, 520)
        if p.port_id in cut_ports:
            d.ellipse([x - 12, y - 12, x + 12, y + 12], outline="#f43f5e", width=3)
        r = 8 if p.port_id in res.source_ids or p.port_id in res.target_ids else 5
        color = "#22c55e" if p.port_id in res.source_ids else "#fbbf24" if p.port_id in res.target_ids else "#475569"
        d.ellipse([x - r, y - r, x + r, y + r], fill=color, outline="#06101f", width=2)
        d.text((x + 10, y - 7), p.port_id, fill="#fda4af" if p.port_id in cut_ports else "#cbd5e1", font=f_sm)

    # Legend callout card (top-left empty area above Java/West Kalimantan)
    d.rounded_rectangle([54, 115, 515, 278], radius=10, fill="#111b2e", outline="#f43f5e", width=2)
    d.text((70, 128), f"Max Flow: {res.max_flow_ton_month:,} ton/bln | {len(res.min_cut_items)} Titik Min-Cut", fill="#f43f5e", font=_font(16, True))
    yy = 158
    for item in res.min_cut_items[:4]:
        d.text((70, yy), f"• {item.label} ({item.capacity_ton_month} t/bln, +500t -> +{item.marginal_gain_per_500t}t)", fill="#e6edf7", font=f_box)
        yy += 27

    img.save(DOCS_DIR / "fig3_sample_flow_maluku.png")


def generate_mst_comparison(net) -> None:
    mst = compute_kruskal_mst(net, mode="all_ports")
    img = Image.new("RGB", (1280, 720), "#0b1220")
    d = ImageDraw.Draw(img)
    _draw_map_base(
        d,
        f"Minimum Spanning Tree (Kruskal): {mst.total_distance_km:,.1f} km vs Eksisting {mst.existing_unique_distance_km:,.1f} km",
        f"Biru = Sisi MST pada koridor eksisting · Hijau = {len(mst.proposed_new_edges)} usulan rute feeder baru jarak terdekat",
    )
    f_sm = _font(12, True)
    f_box = _font(15)

    for e in mst.mst_edges:
        u, v = net.ports[e.u], net.ports[e.v]
        x1, y1 = _proj(u.lat, u.lon, 70, 120, 1140, 520)
        x2, y2 = _proj(v.lat, v.lon, 70, 120, 1140, 520)
        color = "#10b981" if not e.exists_in_tol_laut else "#38bdf8"
        d.line([(x1, y1), (x2, y2)], fill=color, width=3)

    for p in net.ports.values():
        x, y = _proj(p.lat, p.lon, 70, 120, 1140, 520)
        r = 6 if p.is_hub else 4
        d.ellipse([x - r, y - r, x + r, y + r], fill="#fbbf24" if not p.is_hub else "#22c55e", outline="#06101f", width=2)
        d.text((x + 8, y - 6), p.port_id, fill="#cbd5e1", font=f_sm)

    d.rounded_rectangle([54, 115, 510, 278], radius=10, fill="#111b2e", outline="#10b981", width=2)
    d.text((70, 128), f"Top 4 Usulan Feeder Baru (Kruskal MST)", fill="#10b981", font=_font(16, True))
    yy = 158
    for e in mst.proposed_new_edges[:4]:
        d.text((70, yy), f"• {e.u} <-> {e.v}: {e.distance_km} km ({e.distance_nm} nm)", fill="#e6edf7", font=f_box)
        yy += 27

    img.save(DOCS_DIR / "fig4_mst_comparison.png")


def generate_ui_mockup(net) -> None:
    img = Image.new("RGB", (1280, 720), "#0b1220")
    d = ImageDraw.Draw(img)
    f_h = _font(18, True)
    f_b = _font(14)
    f_sm = _font(12)

    # Top bar
    d.rectangle([0, 0, 1280, 58], fill="#0e1729")
    d.text((24, 16), "Tol Laut Graph Analyzer — Interactive Web Interface Mock-up", fill="#38bdf8", font=f_h)
    d.rounded_rectangle([760, 12, 930, 44], radius=6, fill="#38bdf8")
    d.text((775, 19), "1. Max Flow & Cut", fill="#051322", font=_font(13, True))
    d.rounded_rectangle([940, 12, 1100, 44], radius=6, fill="#16233b", outline="#253657")
    d.text((955, 19), "2. MST Rute Baru", fill="#93a6c8", font=f_sm)
    d.rounded_rectangle([1110, 12, 1260, 44], radius=6, fill="#16233b", outline="#253657")
    d.text((1128, 19), "3. Data & Harga", fill="#93a6c8", font=f_sm)

    # Left panel (Inputs)
    d.rounded_rectangle([14, 72, 290, 704], radius=10, fill="#111b2e", outline="#253657", width=2)
    d.text((28, 88), "INPUT PENGGUNA", fill="#38bdf8", font=_font(15, True))
    d.text((28, 120), "1. Pelabuhan Asal (Hub):", fill="#e6edf7", font=f_b)
    d.rounded_rectangle([28, 146, 272, 180], radius=6, fill="#16233b", outline="#10b981")
    d.text((38, 155), "[x] TPR Surabaya  [x] MKS Makassar", fill="#d1fae5", font=f_sm)
    d.text((28, 198), "2. Pelabuhan Tujuan (3T):", fill="#e6edf7", font=f_b)
    d.rounded_rectangle([28, 224, 272, 274], radius=6, fill="#16233b", outline="#f59e0b")
    d.text((38, 232), "Tual, Dobo, Saumlaki, Elat,", fill="#fef3c7", font=f_sm)
    d.text((38, 250), "Kisar, Moa (Maluku 3T)", fill="#fef3c7", font=f_sm)
    d.text((28, 294), "3. Simulasi What-If:", fill="#e6edf7", font=f_b)
    d.rounded_rectangle([28, 320, 272, 410], radius=6, fill="#16233b", outline="#253657")
    d.text((38, 330), "• Tutup Pelabuhan: [None / SRG]", fill="#93a6c8", font=f_sm)
    d.text((38, 355), "• Tambah Kap. Pelabuhan (+500 t)", fill="#93a6c8", font=f_sm)
    d.text((38, 380), "• Ganda Armada Rute (1.5x / 2x)", fill="#93a6c8", font=f_sm)
    d.rounded_rectangle([28, 430, 272, 468], radius=8, fill="#38bdf8")
    d.text((58, 441), "Hitung Max Flow & Min Cut", fill="#051322", font=_font(14, True))

    # Center map
    d.rounded_rectangle([304, 72, 920, 704], radius=10, fill="#0e1729", outline="#253657", width=2)
    d.text((322, 88), "PETA GRAF INTERAKTIF (Koordinat OSM)", fill="#e6edf7", font=_font(15, True))
    res = compute_max_flow_min_cut(net, ["TPR", "MKS"], ["TUL", "DBO", "SML", "ELT", "KSR", "MOA"])
    for ef in res.edge_flows:
        u, v = net.ports[ef.source_id], net.ports[ef.target_id]
        x1, y1 = _proj(u.lat, u.lon, 325, 140, 570, 500)
        x2, y2 = _proj(v.lat, v.lon, 325, 140, 570, 500)
        c = "#f43f5e" if ef.is_min_cut else "#38bdf8" if ef.flow_ton > 0 else "#1c2d48"
        d.line([(x1, y1), (x2, y2)], fill=c, width=3 if ef.is_min_cut or ef.flow_ton > 0 else 1)
    for p in net.ports.values():
        x, y = _proj(p.lat, p.lon, 325, 140, 570, 500)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill="#22c55e" if p.is_hub else "#fbbf24")

    # Right panel (Outputs)
    d.rounded_rectangle([934, 72, 1266, 704], radius=10, fill="#111b2e", outline="#253657", width=2)
    d.text((950, 88), "OUTPUT & DIAGNOSIS", fill="#38bdf8", font=_font(15, True))
    d.rounded_rectangle([950, 120, 1250, 190], radius=8, fill="#16233b", outline="#38bdf8")
    d.text((964, 130), "Max Flow Total:", fill="#93a6c8", font=f_sm)
    d.text((964, 150), f"{res.max_flow_ton_month:,} ton / bulan", fill="#e6edf7", font=_font(22, True))
    d.rounded_rectangle([950, 206, 1250, 390], radius=8, fill="#241320", outline="#f43f5e")
    d.text((964, 218), "Min-Cut Bottleneck Terdeteksi:", fill="#fda4af", font=_font(14, True))
    yy = 248
    for m in res.min_cut_items[:4]:
        d.text((964, yy), f"• {m.label[:28]} ({m.capacity_ton_month} t)", fill="#e6edf7", font=f_sm)
        yy += 30
    d.rounded_rectangle([950, 408, 1250, 680], radius=8, fill="#16233b", outline="#253657")
    d.text((964, 420), "Rekomendasi untuk Non-Ahli:", fill="#10b981", font=_font(14, True))
    d.text((964, 450), "1. Tambah 1 kapal/kapasitas pada", fill="#cbd5e1", font=f_sm)
    d.text((964, 470), "   rute T-14 (TPR->SML) menaikkan", fill="#cbd5e1", font=f_sm)
    d.text((964, 490), "   pasokan +400 ton/bln.", fill="#cbd5e1", font=f_sm)
    d.text((964, 520), "2. Bongkar-muat Elat, Kisar, Tual", fill="#cbd5e1", font=f_sm)
    d.text((964, 540), "   sudah jenuh (100%).", fill="#cbd5e1", font=f_sm)

    img.save(DOCS_DIR / "fig5_ui_mockup.png")


def main() -> None:
    net = load_network()
    generate_price_disparity(net)
    generate_network_overview(net)
    generate_sample_flow_maluku(net)
    generate_mst_comparison(net)
    generate_ui_mockup(net)
    print("Generated 5 figures in", DOCS_DIR)


if __name__ == "__main__":
    main()
