"""Generate Deliverable 1 (Week 13) 5-slide widescreen PowerPoint presentation (.pptx)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
OUT_PPTX = DOCS_DIR / "TolLaut_Proposal_Deliverable1.pptx"

BG_DARK = RGBColor(0x0B, 0x12, 0x20)
CARD_BG = RGBColor(0x11, 0x1B, 0x2E)
CARD_ALT = RGBColor(0x16, 0x23, 0x3B)
BORDER_CLR = RGBColor(0x25, 0x36, 0x57)
TEXT_MAIN = RGBColor(0xE6, 0xED, 0xF7)
TEXT_MUTED = RGBColor(0x93, 0xA6, 0xC8)
SKY = RGBColor(0x38, 0xBD, 0xF8)
TEAL = RGBColor(0x10, 0xB9, 0x81)
CORAL = RGBColor(0xF4, 0x3F, 0x5E)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
DARK_TXT = RGBColor(0x05, 0x13, 0x22)


def _set_bg(slide, color: RGBColor = BG_DARK) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, title: str, badge: str) -> None:
    # Top thin accent line
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = SKY
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(8.8), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = TEXT_MAIN

    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.55), Inches(0.32), Inches(3.23), Inches(0.45))
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_ALT
    pill.line.color.rgb = SKY
    pill.line.width = Pt(1.2)
    ptf = pill.text_frame
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = badge
    pr.font.name = "Calibri"
    pr.font.size = Pt(12)
    pr.font.bold = True
    pr.font.color.rgb = SKY


def _add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    heading: str,
    bullets: list[tuple[str, str]],
    accent: RGBColor = SKY,
    heading_size: int = 14,
    body_size: int = 11.5,
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = BORDER_CLR
    box.line.width = Pt(1.2)

    # Left accent stripe
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.02), Inches(y + 0.12), Inches(0.06), Inches(h - 0.24))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.1), Inches(w - 0.3), Inches(h - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = heading
    r0.font.name = "Calibri"
    r0.font.size = Pt(heading_size)
    r0.font.bold = True
    r0.font.color.rgb = accent
    p0.space_after = Pt(4)

    for bold_prefix, rest in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(3)
        if bold_prefix:
            rb = p.add_run()
            rb.text = bold_prefix + " "
            rb.font.name = "Calibri"
            rb.font.size = Pt(body_size)
            rb.font.bold = True
            rb.font.color.rgb = TEXT_MAIN
        rr = p.add_run()
        rr.text = rest
        rr.font.name = "Calibri"
        rr.font.size = Pt(body_size)
        rr.font.color.rgb = TEXT_MUTED


def _set_notes(slide, text: str) -> None:
    notes = slide.notes_slide
    notes.notes_text_frame.text = text


def build_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 0: TITLE SLIDE
    # =========================================================================
    s0 = prs.slides.add_slide(blank_layout)
    _set_bg(s0)
    top_bar = s0.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = SKY
    top_bar.line.fill.background()

    pill = s0.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.95), Inches(5.1), Inches(0.45))
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_ALT
    pill.line.color.rgb = TEAL
    ptf = pill.text_frame
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pr = ptf.paragraphs[0].add_run()
    pr.text = "GRAPH THEORY FINAL PROJECT  ·  DELIVERABLE 1 (WEEK 13)"
    pr.font.name = "Calibri"
    pr.font.size = Pt(12)
    pr.font.bold = True
    pr.font.color.rgb = TEAL

    tb0 = s0.shapes.add_textbox(Inches(0.75), Inches(1.65), Inches(11.8), Inches(2.9))
    tf0 = tb0.text_frame
    tf0.word_wrap = True
    p_t = tf0.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = "Modeling Indonesia's Tol Laut Maritime Supply Chain\nto Identify 3T Distribution Bottlenecks"
    r_t.font.name = "Calibri"
    r_t.font.size = Pt(36)
    r_t.font.bold = True
    r_t.font.color.rgb = TEXT_MAIN
    p_t.space_after = Pt(14)

    p_s = tf0.add_paragraph()
    r_s = p_s.add_run()
    r_s.text = "Applying Network Flow (Edmonds-Karp Max-Flow / Min-Cut with Node Splitting) & Minimum Spanning Tree (Kruskal / Prim) on Real Public Maritime Data"
    r_s.font.name = "Calibri"
    r_s.font.size = Pt(18)
    r_s.font.color.rgb = TEXT_MUTED

    _add_card(
        s0,
        x=0.75,
        y=4.85,
        w=11.83,
        h=1.85,
        heading="GROUP IDENTITY",
        bullets=[
            ("Group Name / Number:", "[Fill in Group Name / Number]   |   Class: [Fill in Class]   |   Date: 25 November 2026"),
            ("Members:", "1. [Full Name 1 — NRP]     2. [Full Name 2 — NRP]     3. [Full Name 3 — NRP]"),
            ("Repository:", "Public GitHub Repository (to be finalized by Week 16, 16 December 2026)"),
        ],
        accent=SKY,
        heading_size=14,
        body_size=13,
    )
    _set_notes(
        s0,
        "Hello everyone, today we present our Graph Theory Final Project proposal: modeling Indonesia's Tol Laut maritime logistics network to measure staple-goods supply capacity to remote 3T regions and pinpoint distribution bottlenecks.",
    )

    # =========================================================================
    # SLIDE 1: 1. PROBLEM STATEMENT
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    _set_bg(s1)
    _add_header(s1, "1. Problem Statement", "Proposal Rubric: 20%")

    _add_card(
        s1, 0.55, 1.15, 5.75, 1.45,
        "What Real Problem Are We Solving?",
        [
            ("•", "Staple goods (rice, cooking oil, cement) cost drastically more in Eastern Indonesia / 3T islands than in Java."),
            ("•", "Despite subsidized Tol Laut cargo routes, planners lack network-level visibility into true supply caps & bottlenecks."),
        ],
        accent=SKY,
    )
    _add_card(
        s1, 0.55, 2.75, 5.75, 1.35,
        "For Whom?",
        [
            ("• Kemenhub (Ditjen Hubla) & Kemendag:", "Route planners deciding where to assign extra ships vs. upgrade port cranes."),
            ("• State Logistics Operators (PT PELNI):", "Evaluating resilience when a transit hub closes or gets congested."),
        ],
        accent=TEAL,
    )
    _add_card(
        s1, 0.55, 4.25, 5.75, 1.35,
        "Why It Matters (Verified 2024–2025 Disparity)",
        [
            ("• Medium Rice:", "Rp 12,934/kg (East Java) vs Rp 16,500–18,900/kg (Merauke, Tual, Asmat) — up to +46% higher."),
            ("• Cement (50 kg eq.):", "Rp 56,500/sack (Surabaya) vs Rp 112,500–135,000/sack (Merauke, Asmat) — up to +139% higher."),
        ],
        accent=AMBER,
    )
    _add_card(
        s1, 0.55, 5.75, 5.75, 1.30,
        "Core Questions Our Graph Answers",
        [
            ("1.", "What is the maximum monthly tonnage deliverable from hubs (Surabaya, Makassar) to 3T ports?"),
            ("2.", "Which exact shipping leg or port berth is the bottleneck, and what feeder link lowers total distance?"),
        ],
        accent=CORAL,
    )

    s1.shapes.add_picture(str(DOCS_DIR / "fig1_price_disparity.png"), Inches(6.50), Inches(1.20), width=Inches(6.28))
    _add_card(
        s1, 6.50, 4.75, 6.28, 2.30,
        "Key Takeaway from Price Data",
        [
            ("• Structural Transport Gap:", "Ports like Sorong (with packing plants) stay moderate, while end-of-line 3T ports (Merauke, Tual, Asmat) suffer severe markups."),
            ("• Actionable Need:", "Before spending subsidies blindly, decision makers need to know whether a region is constrained by ship frequency or port unloading capacity."),
        ],
        accent=AMBER,
    )
    _set_notes(
        s1,
        "Slide 1 covers the Problem Statement (20% weight). Staple goods like rice and cement are 46% to 139% more expensive in Eastern 3T ports than in Surabaya. Our target users are Kemenhub/Kemendag route planners and PELNI operators who need to know the maximum deliverable tonnage to 3T areas and whether bottlenecks lie in shipping routes or port berths.",
    )

    # =========================================================================
    # SLIDE 2: 2. DATA & ITS ANALYSIS
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    _set_bg(s2)
    _add_header(s2, "2. Data & Initial Analysis", "Rubric: 10% Source + 20% Analysis")

    _add_card(
        s2, 0.55, 1.15, 5.85, 2.55,
        "Public Data Sources, Size & Format",
        [
            ("• Kemenhub / Kemendag / PT PELNI:", "26 Tol Laut & connector routes (H-1..H-4, T-3..T-31, K-1..K-5); fleet specs (KM Logistik Nusantara 115–318 TEUs; Kendhaga 100 TEUs)."),
            ("• BPS & Pelindo:", "Port throughput context (Tanjung Perak 22.84M t imports 2024; Makassar 743,321 TEUs 2024) + berth capacity tiers."),
            ("• Bapanas / Kemendag SP2KP:", "Regional retail rice, Minyakita, and cement prices (2024–2025)."),
            ("• OpenStreetMap Nominatim API:", "Exact lat/lon & osm_id fetched for 39 ports (CSV/JSON format)."),
        ],
        accent=SKY,
        body_size=11,
    )
    _add_card(
        s2, 0.55, 3.85, 5.85, 1.70,
        "Data Cleaning & Pre-Processing",
        [
            ("• Entity Resolution:", "Unified port naming across agencies (e.g., Tenau/Kupang -> KPG, Pomako/Timika -> PMK, Depapre/Jayapura -> DPR)."),
            ("• Loop Expansion & Units:", "Split round-trip sequences into 95 directed legs (82 unique); standardized capacity = TEUs x 14 t/TEU x voyages/mo."),
        ],
        accent=TEAL,
        body_size=11,
    )
    _add_card(
        s2, 0.55, 5.70, 5.85, 1.35,
        "Initial Statistics",
        [
            ("• Network Size:", "39 vertices (7 hubs + 32 3T ports) · 95 directed edges (73 unique corridors)."),
            ("• Edge Averages:", "Avg segment distance = 961.3 km · Avg leg capacity = 4,428.6 ton/month."),
        ],
        accent=AMBER,
        body_size=11.5,
    )

    # Right: First Visualization + Sample Rows Table
    s2.shapes.add_picture(str(DOCS_DIR / "fig2_network_overview.png"), Inches(6.60), Inches(1.15), width=Inches(6.18))

    # Mini Sample Table directly on Slide 2
    tbl_shape = s2.shapes.add_table(5, 5, Inches(6.60), Inches(4.78), Inches(6.18), Inches(2.25))
    tbl = tbl_shape.table
    headers = ["Leg / Port", "Route", "Vessel / Class", "Cap (t/mo)", "Dist (km)"]
    rows_sample = [
        ["TPR -> MRK", "T-23", "KM Lognus 4 (115 TEU)", "2,415", "3,090.0"],
        ["TPR -> SML", "T-14", "KM Kendhaga 15 (100 TEU)", "2,100", "2,053.4"],
        ["MKS -> AMB", "K-2/K-3", "Lognus 4 + Lognus 3", "6,720", "983.8"],
        ["ELT (Port)", "Node Split", "Kelas IV (3T Terpencil)", "1,200", "OSM -5.64, 133.03"],
    ]
    for c_i, h_txt in enumerate(headers):
        cell = tbl.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = CARD_ALT
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h_txt
        r.font.name = "Calibri"
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.color.rgb = SKY
    for r_i, row_vals in enumerate(rows_sample, start=1):
        for c_i, val in enumerate(row_vals):
            cell = tbl.cell(r_i, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = "Calibri"
            r.font.size = Pt(10)
            r.font.color.rgb = TEXT_MAIN

    _set_notes(
        s2,
        "Slide 2 covers Data & Initial Analysis (30% total weight). We combine 4 public datasets: Kemenhub/PELNI routes and vessel TEU specs, BPS/Pelindo port throughput, Bapanas/Kemendag price surveys, and real OpenStreetMap coordinates for 39 ports. After cleaning port name mismatches and converting round-trip loops into 95 directed legs in ton/month, we get an average leg distance of 961.3 km and average leg capacity of 4,428.6 ton/month.",
    )

    # =========================================================================
    # SLIDE 3: 3. GRAPH THEORY CONCEPTS & WHY IT HELPS
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    _set_bg(s3)
    _add_header(s3, "3. Graph Theory Concept & Why It Helps", "Rubric: 20% V/E + 20% Concept")

    _add_card(
        s3, 0.55, 1.12, 6.75, 1.85,
        "Graph Modeling: Vertices, Edges & Weights",
        [
            ("• Vertices (39 Ports + Node Splitting):", "Each port v is split into v_in -> v_out with capacity = monthly port berth limit (BPS), plus Super-Source S & Super-Sink T."),
            ("• Directed Capacitated Edges (Flow):", "95 shipping legs u_out -> v_in weighted by monthly ship capacity (ton/month)."),
            ("• Undirected Distance Projection (MST):", "Port pairs weighted by Haversine sea distance (km / nm) & fuel cost index."),
        ],
        accent=SKY,
        body_size=11,
    )
    _add_card(
        s3, 0.55, 3.08, 6.75, 1.45,
        "Concept 1: Network Flow — Edmonds-Karp O(VE²) + Min-Cut",
        [
            ("• Answers Capacity & Bottleneck:", "Surabaya + Makassar -> Maluku 3T yields Max Flow = 8,000 ton/mo."),
            ("• Dual Bottleneck Detection:", "Min-Cut separates route bottlenecks (T-14 TPR->SML) from port bottlenecks (Elat, Tual, Kisar) and measures +500 t marginal gain."),
        ],
        accent=TEAL,
        body_size=11,
    )
    _add_card(
        s3, 0.55, 4.64, 6.75, 1.25,
        "Concept 2: Minimum Spanning Tree — Kruskal O(E log E) & Prim",
        [
            ("• Route Efficiency Baseline:", "Connects all 39 ports in 9,790.5 km (38 edges) vs 70,890.2 km combined corridor length."),
            ("• Proposes New Feeders:", "Highlights short unserved links like Elat <-> Tual (35.9 km) & Ambon <-> Namlea (128.6 km)."),
        ],
        accent=AMBER,
        body_size=11,
    )
    _add_card(
        s3, 0.55, 6.00, 6.75, 1.15,
        "Why a Spreadsheet / Lookup Cannot Answer This",
        [
            ("•", "Excel MIN() only works on a single unbranched chain. With shared transit hubs (Sorong, Ambon, Fakfak) and parallel hubs (Surabaya + Makassar), only Max-Flow computes simultaneous allocation and Min-Cut proves where upgrades actually increase delivery."),
        ],
        accent=CORAL,
        body_size=11,
    )

    s3.shapes.add_picture(str(DOCS_DIR / "fig3_sample_flow_maluku.png"), Inches(7.55), Inches(1.15), width=Inches(5.22))
    s3.shapes.add_picture(str(DOCS_DIR / "fig4_mst_comparison.png"), Inches(7.55), Inches(4.22), width=Inches(5.22))

    _set_notes(
        s3,
        "Slide 3 covers Graph Theory Concepts (40% total weight). Notice two key modeling choices: first, we use node splitting (v_in to v_out) so Min-Cut can distinguish whether a bottleneck is caused by limited ships or limited port berth capacity. Second, Flow runs on the directed capacity graph while MST runs on an undirected Haversine sea-distance projection to propose new short-sea feeder links like Elat-to-Tual (35.9 km). A spreadsheet fails here because Surabaya and Makassar share branching transit hubs.",
    )

    # =========================================================================
    # SLIDE 4: 4. SIMPLE MOCK-UP
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    _set_bg(s4)
    _add_header(s4, "4. Simple Interface Mock-up", "Proposal Rubric: 10%")

    s4.shapes.add_picture(str(DOCS_DIR / "fig5_ui_mockup.png"), Inches(0.55), Inches(1.18), width=Inches(8.45))

    _add_card(
        s4, 9.20, 1.18, 3.58, 1.58,
        "1. What User Inputs",
        [
            ("• Origins & 3T Targets:", "Pick single/multiple hubs & target 3T ports or regional clusters."),
            ("• What-If Controls:", "Simulate closing a port (weather), boosting berth cap, or doubling ships."),
        ],
        accent=TEAL,
        body_size=11,
    )
    _add_card(
        s4, 9.20, 2.88, 3.58, 1.58,
        "2. What User Sees",
        [
            ("• Interactive Map:", "Active cargo flow in blue; Min-Cut bottlenecks pulsing in red; MST feeders in green."),
            ("• Clear Numbers:", "Max Flow (ton/mo), path breakdown, and port/edge utilization table."),
        ],
        accent=SKY,
        body_size=11,
    )
    _add_card(
        s4, 9.20, 4.58, 3.58, 1.40,
        "3. Non-Expert Insights",
        [
            ("•", "Plain-language diagnosis showing whether to add ships or expand port berths, plus +500 t impact."),
        ],
        accent=CORAL,
        body_size=11,
    )
    _add_card(
        s4, 0.55, 6.12, 12.23, 0.98,
        "Implementation Stack & Timeline to Week 16 Demo",
        [
            ("• Stack:", "Python (Edmonds-Karp + Kruskal/Prim) + Flask Web Dashboard + Interactive SVG OSM Map (runs locally via python app.py on port 5050)."),
            ("• Schedule:", "Week 14 (2 Dec): Verify raw BPS micro-tables & What-If tests  |  Week 15: Edge-case QA  |  Week 16 (16 Dec): Live Demo & Public GitHub Repo."),
        ],
        accent=AMBER,
        body_size=11,
    )

    _set_notes(
        s4,
        "Slide 4 shows our interactive web dashboard mock-up (10% weight). On the left, the audience picks origin hubs, 3T destination ports, and optional What-If disruptions or capacity boosts. In the center, the OSM-based map highlights active cargo flows in blue and Min-Cut bottlenecks in red. On the right, non-experts immediately see total deliverable tonnage and exact upgrade recommendations. Thank you—we are ready for your feedback and questions.",
    )

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PPTX)
    print(f"Saved PowerPoint presentation to {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_pptx()
