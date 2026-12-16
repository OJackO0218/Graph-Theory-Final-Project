"""Save reusable OSM Nominatim port fetcher script into scripts/fetch_osm_ports.py."""
from __future__ import annotations
import csv, json, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PORTS = [
    ("TJP", "Pelabuhan Tanjung Priok", "Jakarta Utara", "DKI Jakarta", "hub_barat", ["Pelabuhan Tanjung Priok, Jakarta"]),
    ("TPR", "Pelabuhan Tanjung Perak", "Surabaya", "Jawa Timur", "hub_utama", ["Pelabuhan Tanjung Perak, Surabaya"]),
    ("MKS", "Pelabuhan Makassar", "Makassar", "Sulawesi Selatan", "hub_tengah", ["Pelabuhan Soekarno-Hatta Makassar", "Makassar, Sulawesi Selatan"]),
    ("BTG", "Pelabuhan Bitung", "Bitung", "Sulawesi Utara", "hub_utara", ["Pelabuhan Bitung, Sulawesi Utara"]),
    ("KPG", "Pelabuhan Tenau Kupang", "Kupang", "Nusa Tenggara Timur", "hub_regional", ["Pelabuhan Tenau, Kupang"]),
    ("END", "Pelabuhan Ende", "Ende", "Nusa Tenggara Timur", "3t", ["Ende, Nusa Tenggara Timur"]),
    ("REO", "Pelabuhan Reo", "Manggarai", "Nusa Tenggara Timur", "3t", ["Reo, Manggarai, Nusa Tenggara Timur"]),
    ("LRT", "Pelabuhan Larantuka", "Flores Timur", "Nusa Tenggara Timur", "3t", ["Larantuka, Nusa Tenggara Timur"]),
    ("KLB", "Pelabuhan Kalabahi", "Alor", "Nusa Tenggara Timur", "3t", ["Kalabahi, Alor, Nusa Tenggara Timur"]),
    ("TRK", "Pelabuhan Malundung Tarakan", "Tarakan", "Kalimantan Utara", "3t", ["Tarakan, Kalimantan Utara"]),
    ("NNK", "Pelabuhan Tunon Taka Nunukan", "Nunukan", "Kalimantan Utara", "3t", ["Nunukan, Kalimantan Utara"]),
    ("THN", "Pelabuhan Tahuna", "Kepulauan Sangihe", "Sulawesi Utara", "3t", ["Tahuna, Kepulauan Sangihe"]),
    ("WNC", "Pelabuhan Wanci", "Wakatobi", "Sulawesi Tenggara", "3t", ["Wanci, Wakatobi"]),
    ("KLD", "Pelabuhan Kolonedale", "Morowali Utara", "Sulawesi Tengah", "3t", ["Kolonedale"]),
    ("BBG", "Pelabuhan Bobong", "Pulau Taliabu", "Maluku Utara", "3t", ["Bobong, Taliabu"]),
    ("AMB", "Pelabuhan Yos Sudarso Ambon", "Ambon", "Maluku", "3t", ["Pelabuhan Yos Sudarso Ambon"]),
    ("NML", "Pelabuhan Namlea", "Buru", "Maluku", "3t", ["Namlea, Buru, Maluku"]),
    ("NMR", "Pelabuhan Namrole", "Buru Selatan", "Maluku", "3t", ["Namrole, Buru Selatan, Maluku"]),
    ("TUL", "Pelabuhan Tual", "Tual", "Maluku", "3t", ["Tual, Maluku"]),
    ("DBO", "Pelabuhan Dobo", "Kepulauan Aru", "Maluku", "3t", ["Dobo, Kepulauan Aru, Maluku"]),
    ("SML", "Pelabuhan Saumlaki", "Kepulauan Tanimbar", "Maluku", "3t", ["Saumlaki, Maluku"]),
    ("ELT", "Pelabuhan Elat", "Maluku Tenggara", "Maluku", "3t", ["Kei Besar"]),
    ("KSR", "Pelabuhan Wonreli Kisar", "Maluku Barat Daya", "Maluku", "3t", ["Kisar, Maluku Barat Daya"]),
    ("MOA", "Pelabuhan Tiakur Moa", "Maluku Barat Daya", "Maluku", "3t", ["Tiakur, Moa, Maluku"]),
    ("TDR", "Pelabuhan Goto Tidore", "Tidore Kepulauan", "Maluku Utara", "3t", ["Tidore, Maluku Utara"]),
    ("MRT", "Pelabuhan Daruba Morotai", "Pulau Morotai", "Maluku Utara", "3t", ["Daruba, Morotai, Maluku Utara"]),
    ("GLL", "Pelabuhan Galela", "Halmahera Utara", "Maluku Utara", "3t", ["Galela, Halmahera Utara"]),
    ("WDA", "Pelabuhan Weda", "Halmahera Tengah", "Maluku Utara", "3t", ["Weda, Halmahera Tengah"]),
    ("JLL", "Pelabuhan Jailolo", "Halmahera Barat", "Maluku Utara", "3t", ["Jailolo, Halmahera Barat"]),
    ("SRG", "Pelabuhan Sorong", "Sorong", "Papua Barat Daya", "hub_regional", ["Pelabuhan Sorong, Papua"]),
    ("FKF", "Pelabuhan Fakfak", "Fakfak", "Papua Barat", "3t", ["Fakfak, Papua Barat"]),
    ("KMN", "Pelabuhan Kaimana", "Kaimana", "Papua Barat", "3t", ["Kaimana, Papua Barat"]),
    ("MKW", "Pelabuhan Manokwari", "Manokwari", "Papua Barat", "3t", ["Manokwari, Papua Barat"]),
    ("BIK", "Pelabuhan Biak", "Biak Numfor", "Papua", "hub_3t", ["Biak, Papua"]),
    ("NBR", "Pelabuhan Nabire", "Nabire", "Papua Tengah", "3t", ["Nabire, Papua"]),
    ("PMK", "Pelabuhan Pomako Timika", "Mimika", "Papua Tengah", "hub_3t", ["Pomako, Mimika"]),
    ("AGT", "Pelabuhan Agats", "Asmat", "Papua Selatan", "3t", ["Agats, Asmat, Papua"]),
    ("MRK", "Pelabuhan Merauke", "Merauke", "Papua Selatan", "hub_3t", ["Merauke, Papua"]),
    ("DPR", "Pelabuhan Depapre Jayapura", "Jayapura", "Papua", "3t", ["Depapre, Jayapura"]),
]

def main() -> None:
    rows = []
    for code, name, city, prov, role, queries in PORTS:
        found = None
        for q in queries:
            url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
                {"q": q, "format": "json", "limit": 1, "countrycodes": "id"}
            )
            req = urllib.request.Request(url, headers={"User-Agent": "TolLautGraphAcademicProject/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                if res:
                    found = res[0]
                    break
            time.sleep(1.1)
        time.sleep(1.1)
        if found:
            rows.append({
                "port_id": code, "name": name, "city": city, "province": prov, "role": role,
                "lat": round(float(found["lat"]), 6), "lon": round(float(found["lon"]), 6),
                "osm_id": found.get("osm_id", ""), "osm_display_name": found.get("display_name", ""),
            })
    out = ROOT / "data" / "raw" / "pelabuhan_osm.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["port_id", "name", "city", "province", "role", "lat", "lon", "osm_id", "osm_display_name"])
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} ports to {out}")

if __name__ == "__main__":
    main()
